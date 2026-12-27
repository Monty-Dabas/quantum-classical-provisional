"""Finite, target-relative transport. Receivers see a packet and one local cut."""
from base64 import b64encode, b64decode
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
import json
import re
from struct import pack, unpack
import zlib

from native_relational_qc import relational_quantum_calculator as observer
from native_relational_qc.calculator import real_sign
from native_relational_qc.exact import Exact

LIMIT = 32000
TURN = (0, 2, 3, 1)
ROOT_HALF = Exact(0, F(1, 2))


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def canonical(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True,
                      ensure_ascii=False, allow_nan=False)


def loads(text):
    def unique(items):
        out = dict(items)
        require(len(out) == len(items), "Duplicate JSON key")
        return out

    def reject(value):
        raise ValueError("Only integer JSON numbers are supported")
    return json.loads(text, object_pairs_hook=unique, parse_float=reject, parse_constant=reject)


def digest(data):
    return sha256(data).hexdigest()


def validate(req):
    require(type(req) is dict, "Expected an object")
    if req.get("mode") == "note":
        require(set(req) == {"mode","before","after"}, "Unexpected note fields")
        for k in ("before", "after"):
            require(type(req[k]) is str and len(req[k].encode()) <= LIMIT,
                    "Each note must fit 32,000 UTF-8 bytes")
        require(req["after"], "Empty target note")
    else:
        require(set(req) == {"mode","phases","tolerance"} and req["mode"] == "phase",
                "Unknown request type")
        require(type(req["phases"]) is str and re.fullmatch(r"(?:[0-7]{2}){1,64}", req["phases"]),
                "Enter 2 to 128 phase digits (0–7) in pairs")
        require(type(req["tolerance"]) is int and 0 <= req["tolerance"] <= 100,
                "Tolerance must be 0 to 100")


@lru_cache(maxsize=1)
def table():
    # Eight *actual* NRQC runs, checked against the independent analytic signature.
    return tuple(observer.native_signature(3, k) for k in range(8))


@lru_cache(maxsize=32)
def cut(axis, phase):
    a, b = table()[(phase-axis) % 8][0]["X_all"]
    return Exact(F(a), F(b))


def distance(x, y):
    d = x-y
    return -d if real_sign(d) < 0 else d


def width(e):
    if real_sign(2*e+ROOT_HALF-1) < 0:
        return 2
    return 4 if real_sign(2*e-1) < 0 else 6


def color(j, k, bits):
    if bits == 6:
        return 8*j+k
    p, q = j % 2, k % 2
    low = (j//2) ^ (TURN[k//2] if p == q else k//2)
    return low if bits == 2 else (p << 3) | (q << 2) | low


def pack_pairs(phases, bits):
    value = 0
    for i in range(0, len(phases), 2):
        value = (value << bits) | color(int(phases[i]), int(phases[i+1]), bits)
    return value.to_bytes((len(phases)//2*bits+7)//8, "big")


def caches(req):
    """Synthetic preinstalled observations. These are never included in the packet."""
    if req["mode"] == "note":
        return [{"name":"Receiver", "note":req["before"]}]
    eps = F(req["tolerance"],100)
    result = []
    for r in range(4):
        samples = []
        for i,s in enumerate(req["phases"]):
            measured = cut(r,int(s)) + (-1)**(i+r)*eps
            samples.append([str(measured.a),str(measured.b)])
        result.append({"name":f"Axis {45*r}°", "axis":r, "samples":samples})
    return result


def candidates(axis, x, eps):
    return [j for j in range(8) if real_sign(distance(cut(axis,j),x)-eps) <= 0]


def reconstruct(cache, raw, n, tol, bits):
    require(type(n) is int and 2 <= n <= 128 and n%2 == 0 and
            type(tol) is int and 0 <= tol <= 100, "Invalid phase header")
    axis, samples = cache["axis"], cache["samples"]
    require(type(axis) is int and axis in range(4) and len(samples) == n, "Wrong local cut")
    total = n//2 * bits
    num = int.from_bytes(raw,"big")
    require(len(raw) == (total+7)//8 and num < (1 << total), "Invalid phase padding")
    output = []
    for i in range(0,n,2):
        v = (num >> (total-bits*(1+i//2))) & ((1 << bits)-1)
        if bits == 6:
            output.extend((str(v//8),str(v%8)))
            continue
        left,right = [candidates(axis,Exact(F(a),F(b)),F(tol,100)) for a,b in samples[i:i+2]]
        pairs = [(j,k) for j in left for k in right if color(j,k,bits) == v]
        require(len(pairs) == 1,"Conflicting or insufficient receiver evidence")
        output.extend(map(str,pairs[0]))
    return "".join(output)


def note_choices(before, after):
    """Charge the base reference only to the two cache-dependent formats."""
    prefix = 0
    while prefix < min(len(before),len(after)) and before[prefix] == after[prefix]:
        prefix += 1
    suffix = 0
    while suffix < min(len(before),len(after))-prefix and before[-1-suffix] == after[-1-suffix]:
        suffix += 1
    yield "raw", "", after
    yield "zip", "", zlib.compress(after,9)
    if before:
        base = digest(before)
        yield "cut", base, pack(">HH",prefix,suffix)+after[prefix:len(after)-suffix]
        co = zlib.compressobj(9, zdict=before)
        yield "dict", base, co.compress(after)+co.flush()


def prepare(req, sid):
    validate(req)
    require(type(sid) is str and re.fullmatch("[0-9a-f]{32}",sid), "Invalid session")
    if req["mode"] == "phase":
        phases, tol = req["phases"],req["tolerance"]
        size = len(phases)
        step = width(Exact(F(tol,100)))
        choices = [(f"P{b}",tol,pack_pairs(phases,b),b*size//2)
                   for b in sorted({6,step},reverse=True)]
    else:
        before,after = req["before"].encode(),req["after"].encode()
        size = len(after)
        choices = [(c,base,body,len(body)*8) for c,base,body in note_choices(before,after)]
    entries = []
    for codec,context,body,bits in choices:
        packet = canonical(["RTA1",sid,codec,size,context,b64encode(body).decode()])
        entries.append({"codec":codec,"bits":bits,"packet":packet})
    # Phase labels optimize fixed logical width. Notes include real header and padding.
    selected = (entries[-1] if req["mode"] == "phase" else
                min(entries,key=lambda e:len(e["packet"])))
    return selected,entries[0],{e["codec"]:len(e["packet"]) for e in entries}


def decode(packet, sid, cache):
    obj = loads(packet)
    require(type(obj) is list and len(obj)==6 and obj[:2]==["RTA1",sid]
            and canonical(obj)==packet, "Wrong session or noncanonical packet")
    _,_,codec,n,context,text = obj
    require(type(text) is str and len(text) <= 44000,"Payload too large")
    raw = b64decode(text,validate=True)
    require(b64encode(raw).decode()==text,"Noncanonical bytes")
    if codec in ("P2","P4","P6"):
        require("axis" in cache, "Wrong receiver type")
        return reconstruct(cache,raw,n,context,int(codec[1]))
    require(codec in ("raw","zip","cut","dict") and "note" in cache and
            type(n) is int and 1 <= n <= LIMIT, "Invalid note header")
    before = cache["note"].encode()
    require(context == (digest(before) if codec in ("cut","dict") else ""),
            "Wrong prior note")
    if codec == "raw":
        data = raw
    elif codec == "cut":
        require(len(raw)>=4, "Truncated patch")
        l,r = unpack(">HH",raw[:4])
        require(l+r<=len(before), "Overlapping copy ranges")
        data = before[:l]+raw[4:]+before[len(before)-r:]
    else:
        decoder = zlib.decompressobj(zdict=before) if codec=="dict" else zlib.decompressobj()
        data = decoder.decompress(raw,LIMIT+1)
        require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,
                "Invalid or excessive compressed note")
    require(len(data)==n,"Wrong note size")
    return data.decode()
