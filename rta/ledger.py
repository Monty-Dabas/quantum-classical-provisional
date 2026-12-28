"""One local IEL-1 journal per run. Recompute typed records on replay."""
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
import re
import subprocess
import sys

from . import bootstrap as deps
from .codec import canonical, caches, decode, digest, loads, prepare, require, table

ROOT = deps.HOME/"runs"
SID = re.compile(r"[a-f0-9]{32}")
HEAD = re.compile(r"[a-f0-9]{64}")


def iel():
    deps.verify()
    path = str(deps.DEPS/"iel")
    if path not in sys.path:
        sys.path.insert(0,path)
    import iel1_core as core
    import iel1_storage_v2 as storage
    for module in (core,storage):
        require(Path(module.__file__).resolve().parent == Path(path), "Unexpected IEL import")
    return core, storage


def bridge(job):
    reply = subprocess.run(["node","--import","tsx",str(deps.HERE/"setu.mjs"),sys.executable],
                           cwd=deps.DEPS/"mobile",input=canonical(job).encode(),
                           stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
    require(reply.returncode == 0,"SETU verification failed. Check the pinned Node setup and record.")
    return loads(reply.stdout)


def derive(req, sid, created, evidence, verify_mobile):
    """Recompute packet and outcomes independently of recorded decisions."""
    require(type(sid) is str and SID.fullmatch(sid) and type(created) is str, "Bad run ID")
    require(datetime.fromisoformat(created).tzinfo is not None, "Time zone missing")
    if req.get("mode") == "lambda":
        from .lambda_transport import derive as derive_lambda
        return derive_lambda(req,sid,created,evidence,verify_mobile)
    plan, raw, sizes = prepare(req,sid)
    side = caches(req)
    text, base = plan["packet"],raw["packet"]
    require(type(evidence) is list and len(side)==len(evidence),"Delivery coverage mismatch")
    target = req["after"] if req["mode"] == "note" else req["phases"]
    calc = [meta for _,meta in table()] if req["mode"] == "phase" else []
    events = [{"type":"rta-request-v1","id":sid,"created":created,"input":req},
              {"type":"rta-encode-v1","packet":text,"baseline":base,
               "sizes":sizes,"calculator":calc}]
    deliveries, identities = [], set()
    for cache, row in zip(side,evidence,strict=True):
        require(type(row) is dict and set(row)=={"primary","reply","baseline","ack","decoded"},
                "Unexpected receipt fields")
        recovered = decode(text,sid,cache)
        require(recovered == target == row["decoded"] == decode(base,sid,cache),
                "Reconstruction mismatch")
        require(row["ack"] == "ACK1:"+sid+":"+digest(recovered.encode()),
                "Receiver acknowledgement mismatch")
        for key in ("primary","reply","baseline"):
            proof = row[key]
            require(set(proof)=={"steps","receipt","submission_bytes"}
                    and type(proof["submission_bytes"]) is int and proof["submission_bytes"]>0,
                    "Invalid delivery evidence")
            tag = proof["receipt"]["messageIdentity"]
            require(tag not in identities, "Repeated SETU record")
            identities.add(tag)
        deliveries.append({"name":cache["name"], "match":True,
                           "receipt":row["primary"]["receipt"]["currentCertHash"]})
        events.append({"type":"rta-receive-v1","cache":cache,"proof":row})
    if verify_mobile:
        require(bridge({"action":"verify","rows":evidence,"packet":text,"baseline":base}) is True,
                "Invalid mobile evidence")
    report = {"id":sid,"mode":req["mode"],"created":created,"receivers":len(side),
              "codec":plan["codec"],"bits":plan["bits"],"baseline_bits":raw["bits"],
              "packet_bytes":len(text.encode()),"baseline_packet_bytes":len(base.encode()),
              "submission_bytes":sum(row["primary"]["submission_bytes"] for row in evidence),
              "baseline_submission_bytes":sum(row["baseline"]["submission_bytes"] for row in evidence),
              "ack_submission_bytes":sum(row["reply"]["submission_bytes"] for row in evidence),
              "events":len(events)+1,"decoded":target,"deliveries":deliveries,"candidates":sizes}
    events.append({"type":"rta-result-v1","report":report})
    return events,report


def replay_proof(proof, expected_head=None):
    core, storage = iel()
    require(type(proof) is dict and set(proof)=={"schema","records","state","head"}
            and proof["schema"]=="rta-iel-1" and type(proof["head"]) is str
            and HEAD.fullmatch(proof["head"]), "Unknown evidence format")
    if expected_head is not None:
        require(proof["head"]==expected_head, "External checkpoint mismatch")
    rows = proof["records"]
    require(type(rows) is list and 4 <= len(rows) <= 7, "Incomplete history")
    with TemporaryDirectory() as tmp:
        temp = Path(tmp)
        (temp/storage.LEDGER_FILE).write_text("".join(canonical(r)+"\n" for r in rows),encoding="utf8")
        (temp/storage.STATE_FILE).write_text(canonical(proof["state"]),encoding="utf8")
        verified = storage.verify_ledger(tmp)
    require(verified["ok"] and verified["last_commit_hash"]==proof["head"],"IEL replay failed")
    first = rows[0]["tau"]["payload"]
    evidence = [r["tau"]["payload"]["proof"] for r in rows[2:-1]]
    events,report = derive(first["input"],first["id"],first["created"],evidence,True)
    state,prev = core.State(42,0,0),"0"*64
    for i,(event,actual) in enumerate(zip(events,rows,strict=True),1):
        tau = core.Transition(event,1)
        state = core.apply(state,tau)
        entry = core.commit_entry(i,prev,state,tau)
        expected = {"entry":entry.to_dict(),"tau":tau.to_dict(),"state_after":state.to_dict()}
        require(canonical(actual)==canonical(expected), f"Typed replay failed at event {i}")
        prev = entry.commit_hash
    require(canonical(proof["state"])==canonical(state.to_dict()), "Snapshot mismatch")
    return report|{"head":prev}


def export(folder):
    return {"schema":"rta-iel-1","records":[loads(s) for s in
            (folder/"ledger.jsonl").read_bytes().splitlines()],
            "state":loads((folder/"state.json").read_bytes()),
            "head":(folder/"head.txt").read_text().strip()}


def run(req, root=ROOT):
    core, storage = iel()
    sid = uuid4().hex
    created = datetime.now(timezone.utc).isoformat()
    if type(req) is dict and req.get("mode") == "lambda":
        from .lambda_transport import prepare as prepare_lambda
        packets, _, fallback = prepare_lambda(req,sid)
        evidence = bridge({"action":"lambda-send","id":sid,"packets":packets,
                           "fallback":fallback,"caches":req["caches"]})
    else:
        plan, raw, _ = prepare(req,sid)
        evidence = bridge({"action":"send","id":sid,"packet":plan["packet"],
                           "baseline":raw["packet"],"caches":caches(req)})
    events,_ = derive(req,sid,created,evidence,False)
    root.mkdir(parents=True,mode=0o700,exist_ok=True)
    with TemporaryDirectory(dir=root) as tmp:
        path = Path(tmp)/sid
        storage.init_ledger(str(path),42,0)
        for event in events:
            entry = storage.append_transition(str(path),core.Transition(event,1))
        (path/"head.txt").write_text(entry.commit_hash+"\n")
        report = replay_proof(export(path),entry.commit_hash)
        path.rename(root/sid)
    return report


def get(sid, root=ROOT):
    require(SID.fullmatch(sid), "Bad run ID")
    data = export(root/sid)
    report = replay_proof(data)
    require(report["id"]==sid, "Wrong session folder")
    return data,report


def history(root=ROOT):
    runs = []
    if root.exists():
        for path in root.iterdir():
            if SID.fullmatch(path.name):
                try:
                    last = loads((path/"ledger.jsonl").read_bytes().splitlines()[-1])
                    row = last["tau"]["payload"]["report"]
                    info = {k:row[k] for k in ("mode","created","receivers","codec")}
                    info.update(id=path.name,head=(path/"head.txt").read_text().strip())
                    require(type(info["created"]) is str,"Bad date")
                    runs.append(info)
                except (OSError, ValueError, KeyError, TypeError, IndexError):
                    continue
    return sorted(runs,key=lambda r:r["created"],reverse=True)
