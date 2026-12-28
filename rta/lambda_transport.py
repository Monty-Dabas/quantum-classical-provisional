"""Cache-blind sparse repair over SETU; all recorded traffic is HTTP body bytes."""
from base64 import b64encode, b64decode
from hashlib import sha256
import zlib
from .codec import canonical, loads, require
from . import lambda_reconcile as lr

METHODS = ("lambda", "raw", "zip")
LIMIT = 32000


def data(text):
    require(type(text) is str, "Expected UTF-8 text")
    try:
        value = text.encode()
    except UnicodeError as exc:
        raise ValueError("Invalid UTF-8 text") from exc
    require(len(value) <= LIMIT, "Text exceeds 32,000 bytes")
    return value


def prepare(req, sid):
    require(type(req) is dict and set(req) == {"mode", "after", "caches", "budget"}
            and req["mode"] == "lambda", "Invalid Lambda request")
    target = data(req["after"])
    k = req["budget"]
    lr.validate(len(target), k)
    require(type(req["caches"]) is list and 1 <= len(req["caches"]) <= 4,
            "Supply one to four independent caches")
    for cache in req["caches"]:
        data(cache)
    # No receiver cache information enters the sender encodings.
    bodies = {"lambda": lr.pack(target, k), "raw": target, "zip": zlib.compress(target, 9)}
    h = sha256(target).hexdigest()
    packets = {m: canonical(["RTA-L1", sid, m, len(target), h,
                             b64encode(body).decode("ascii")]) for m, body in bodies.items()}
    fallback = min(("raw", "zip"), key=lambda m: (len(packets[m].encode()), m))
    return packets, bodies, fallback


def receive(packet, sid, cache):
    obj = loads(packet)
    require(type(obj) is list and len(obj) == 6 and canonical(obj) == packet,
            "Malformed Lambda envelope")
    version, ident, method, n, h, payload = obj
    require(version == "RTA-L1" and ident == sid and method in METHODS and
            type(n) is int and 2 <= n <= LIMIT and type(h) is str and
            len(h) == 64 and all(c in "0123456789abcdef" for c in h),
            "Invalid Lambda envelope")
    body = b64decode(payload, validate=True)
    if method == "lambda":
        nn, _, inner, _ = lr.parse(body)
        require(nn == n and inner.hex() == h, "Inconsistent repair header")
        try:
            result, _ = lr.repair(body, data(cache), expected_digest=bytes.fromhex(h))
        except ValueError:
            return {"ack": "NACK1:" + sid + ":NEED_FULL", "digest": None}
    elif method == "raw":
        result = body
    else:
        decoder = zlib.decompressobj()
        result = decoder.decompress(body, n + 1)
        require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,
                "Invalid compressed fallback")
    require(len(result) == n and sha256(result).hexdigest() == h,
            "Full message digest mismatch")
    result.decode("utf-8")
    return {"ack": "ACK1:" + sid + ":" + h, "digest": h}


def http_totals(rows, setup=False, submission=None):
    require(type(rows) is list and len(rows) > 0, "Missing HTTP observations")
    for row in rows:
        require(type(row) is dict and set(row) == {"route", "method", "request", "response", "status"}
                and row["route"] in ("session", "send", "poll")
                and row["method"] in ("GET", "POST")
                and all(type(row[k]) is int and row[k] >= 0 for k in ("request", "response", "status"))
                and 200 <= row["status"] < 300, "Invalid HTTP observation")
    if setup:
        require(all(r["route"] == "session" for r in rows), "Unexpected setup traffic")
    else:
        require([(r["route"], r["method"]) for r in rows] == [("send", "POST"), ("poll", "GET")]
                and rows[0]["request"] == submission and rows[1]["request"] == 0,
                "Submission/HTTP counter mismatch")
    return sum(r["request"] + r["response"] for r in rows)


def derive(req, sid, created, rows, verify_mobile):
    from .ledger import bridge
    packets, bodies, fallback = prepare(req, sid)
    require(type(rows) is list and len(rows) == len(req["caches"]), "Missing receivers")
    events = [{"type": "rta-request-v1", "id": sid, "created": created, "input": req},
              {"type": "rta-lambda-encode-v1", "packets": packets, "fallback": fallback}]
    totals = {m: dict(setup=0, exchange=0, submission=0, replies=0, total=0, fallbacks=0)
              for m in METHODS}
    deliveries, per_receiver, expected, identities, pairings = [], [], [], set(), set()
    for i, (cache, row) in enumerate(zip(req["caches"], rows, strict=True)):
        require(type(row) is dict and set(row) == set(METHODS), "Missing comparison")
        sequence, numbers = {}, {}
        for method in METHODS:
            record = row[method]
            require(type(record) is dict and set(record) == {"setup", "messages"}, "Invalid exchange")
            first = receive(packets[method], sid, cache)
            retry = first["digest"] is None
            require(not retry or method == "lambda", "Full message failed")
            texts = [packets[method], first["ack"]]
            kinds = ["data", "nack" if retry else "ack"]
            if retry:
                full = receive(packets[fallback], sid, cache)
                require(full["digest"] is not None, "Fallback failed")
                texts += [packets[fallback], full["ack"]]
                kinds += ["fallback", "ack"]
            messages = record["messages"]
            require(type(messages) is list and len(messages) == len(texts), "Incomplete exchange")
            n = dict(setup=http_totals(record["setup"], setup=True), exchange=0,
                     submission=0, replies=0, fallbacks=int(retry))
            pairing = messages[0]["evidence"]["steps"][0]
            require(pairing not in pairings, "Reused comparison session")
            pairings.add(pairing)
            for msg, kind in zip(messages, kinds, strict=True):
                require(set(msg) == {"kind", "evidence", "http"} and msg["kind"] == kind, "Wrong exchange order")
                proof = msg["evidence"]
                require(set(proof) == {"steps", "receipt", "submission_bytes"} and
                        type(proof["submission_bytes"]) is int and proof["submission_bytes"] > 0 and
                        proof["steps"][0] == pairing, "Invalid SETU evidence")
                identity = proof["receipt"]["messageIdentity"]
                require(identity not in identities, "Repeated SETU receipt")
                identities.add(identity)
                n["exchange"] += http_totals(msg["http"], submission=proof["submission_bytes"])
                n["submission" if kind in ("data", "fallback") else "replies"] += proof["submission_bytes"]
            n["total"] = n["setup"] + n["exchange"]
            for key in n:
                totals[method][key] += n[key]
            numbers[method] = n
            sequence[method] = texts
        deliveries.append({"name": f"Receiver {i+1}" + (" (full fallback)" if numbers["lambda"]["fallbacks"] else " (Lambda repair)"),
                           "match": True, "receipt": row["lambda"]["messages"][-1]["evidence"]["receipt"]["currentCertHash"]})
        per_receiver.append(numbers)
        expected.append(sequence)
        events.append({"type": "rta-lambda-receive-v1", "proof": row})
    if verify_mobile:
        require(bridge({"action": "lambda-verify", "rows": rows, "texts": expected}) is True,
                "SETU replay failed")
    report = {"id": sid, "mode": "lambda", "created": created, "receivers": len(rows),
              "codec": "lambda", "bits": 8*len(bodies["lambda"]), "baseline_bits": 8*len(bodies["raw"]),
              "packet_bytes": len(packets["lambda"].encode()), "baseline_packet_bytes": len(packets["raw"].encode()),
              "submission_bytes": totals["lambda"]["submission"], "baseline_submission_bytes": totals["raw"]["submission"],
              "ack_submission_bytes": totals["lambda"]["replies"], "events": len(events)+1,
              "decoded": req["after"], "deliveries": deliveries,
              "candidates": {m: len(packets[m].encode()) for m in METHODS},
              "network": {"scope": "loopback HTTP request and response bodies; excludes headers/TCP/TLS",
                          "methods": totals, "receivers": per_receiver, "fallback_codec": fallback}}
    events.append({"type": "rta-result-v1", "report": report})
    return events, report
