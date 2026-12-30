from hashlib import sha256
import json
from pathlib import Path
from random import Random
import unittest
from .adaptive_reconcile import simulate,fixed,schedule
from .lambda_reconcile import pack,parse,prefix_packet,P

CERT=Path(__file__).with_name("ADAPTIVE_RECONCILE_CERTIFICATE.json")


def need(condition,msg):
    if not condition:
        raise ValueError(msg)


def conventional_nested(target,k):
    # Independently compute the conventional Laurent syndrome row values.
    exps=[0]+[e for j in range(1,k) for e in (j,-j)]+[k]
    return tuple(sum(v*pow(i,e,P) for i,v in enumerate(target,1))%P for e in exps)


def packet():
    rng=Random(20261230)
    rows=[]
    targets={"seeded":bytes(rng.randrange(256) for _ in range(2048)),
             "actual-rta-codec":Path(__file__).with_name("lambda_reconcile_fixture.txt").read_bytes()}
    for name,target in targets.items():
        digest=sha256(target).digest()
        k=16
        full=pack(target,k)
        need(parse(full)[3]==conventional_nested(target,k),"conventional syndrome mismatch")
        for d in schedule(k):
            need(parse(prefix_packet(full,d))[3]==conventional_nested(target,d),"prefix mismatch")
        for count in (0,1,2,3,4,5,8,10,16,17,40):
            cache=bytearray(target)
            for i in rng.sample(range(len(cache)),count):
                cache[i]=(cache[i]+rng.randrange(1,256))%256
            cache=bytes(cache)
            out,a=simulate(target,cache,k,digest)
            other,b=fixed(target,cache,k,digest)
            need(out==other==target,"incorrect repair or fallback")
            need(a["fallback"]==(count>k),"fallback control")
            need(a["total_bytes"]==a["sender_bytes"]+a["receiver_bytes"],"byte accounting")
            rows.append({"fixture":name,"count":count,"staged":a,"fixed":b})
        short=target[:-1]
        out,a=simulate(target,short,k,digest)
        need(out==target and a["fallback"] and a["attempts"]==0,"length mismatch fallback")
    return {"schema":"rta-adaptive-reconcile/1","source_sha256":{n:sha256(t).hexdigest() for n,t in targets.items()},
            "cases":len(rows),"records":rows,
            "totals":{"staged":sum(r["staged"]["total_bytes"] for r in rows),
                      "fixed":sum(r["fixed"]["total_bytes"] for r in rows),
                      "staged_fewer":sum(r["staged"]["total_bytes"]<r["fixed"]["total_bytes"] for r in rows),
                      "staged_more":sum(r["staged"]["total_bytes"]>r["fixed"]["total_bytes"] for r in rows)}}


class AdaptiveReconcileTests(unittest.TestCase):
    def test_certificate(self):
        self.assertEqual(packet(),json.loads(CERT.read_text()))

    def test_trust_and_budget(self):
        target=b"01234567"; digest=sha256(target).digest()
        for bad in (None,b"x"*32):
            with self.assertRaises(ValueError):
                simulate(target,target,2,bad)
        for s in ([2,1],[1],[0,2],[2,2]):
            with self.assertRaises(ValueError):
                simulate(target,target,2,digest,s)
        self.assertEqual(simulate(target,target,2,digest)[1]["depth"],0)


if __name__=="__main__":
    print(json.dumps(packet(),sort_keys=True,indent=2))
