"""Exact reference against existing LTR1 pack and actual sparse repair."""
from hashlib import sha256
from pathlib import Path
import json
from .incremental_moments import MomentState
from . import lambda_reconcile as ltr

def build():
    cases=0;repairs=0;negative=0
    for n in (16,64,256):
        for k in (1,4,8):
            base=bytes((i*13+7)%256 for i in range(n));expected=bytearray(base)
            s=MomentState(base,k)
            for j in range(32):
                i=(j*17+5)%n; old=expected[i];new=(old+j+1)%256
                previous=bytes(expected)
                s.replace(i,old,new);expected[i]=new
                for d in (1,k):
                    ltr.require(s.packet(d)==ltr.pack(bytes(expected),d),"packet mismatch")
                    cases+=1
                r,positions=ltr.repair(s.packet(1),previous,sha256(expected).digest())
                ltr.require(r==bytes(expected) and positions==(i,),"repair mismatch")
                repairs+=1
            before=s.packet()
            try:s.replace(0,(expected[0]+1)%256,0)
            except ValueError:negative+=1
            else:raise ValueError("stale edit admitted")
            ltr.require(s.packet()==before,"stale edit changed state")
    return {"schema":"ltr-incremental/1","packet_matches":cases,"repair_matches":repairs,
            "negative_controls":negative,"source_sha256":sha256(Path(__file__).with_name("lambda_reconcile.py").read_bytes()).hexdigest(),
            "new_wire_bytes_saved":0,"live_network_tested":False,"physical_joules_measured":False}
if __name__=="__main__":print(json.dumps(build(),sort_keys=True,indent=2))
