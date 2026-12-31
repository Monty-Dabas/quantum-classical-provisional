"""Offline checkpoint replay of pinned existing evidence; no authority to change records."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from fractions import Fraction as F
import json,struct,sys
from codec import encode,decode,histogram,g3_recover,require
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCE=ROOT/"rta/ADAPTIVE_RECONCILE_CERTIFICATE.json"
def build():
    data_bytes=SOURCE.read_bytes()
    source_hash=sha256(data_bytes).hexdigest()
    data=json.loads(data_bytes)
    categories=["repair","fallback"]
    values=['fallback' if v['staged']['fallback'] else 'repair' for v in data['records']]
    require(values and all(v in categories for v in values),"unknown category")
    counts=histogram(tuple(categories.index(v) for v in values),len(categories))
    oracle=tuple(Counter(values)[v] for v in categories)
    require(counts==oracle,"Counter disagreement")
    payload=encode(counts,len(values))
    require(decode(payload,len(values),len(categories))==oracle,"reconstruction")
    matched=struct.pack(">"+"Q"*(len(categories)-1),*oracle[:-1])
    require(payload==matched,"matched conventional disagreement")
    require(histogram((0,1),len(categories))==histogram((1,0),len(categories)),"order negative control")
    require(histogram((0,0),len(categories))!=histogram((1,1),len(categories)),"total negative control")
    try:decode(struct.pack(">"+"Q"*(len(categories)-1),*([len(values)+1]*(len(categories)-1))),len(values),len(categories))
    except ValueError:pass
    else:raise ValueError("invalid bucket accepted")
    require(g3_recover(0,F(4,5))==(2,4),"phase return hides sheet")
    return {"schema":"crd-domain-checkpoint/1","source_sha256":source_hash,"category_order":categories,"counts":list(counts),"total":len(values),"relative_rank":len(categories)-1,"raw_payload_bytes":8*len(categories),"relative_payload_bytes":len(payload),"matched_conventional_bytes":len(matched),"shared_metadata_excluded":True,"chronology_reconstructible":False,"release_authorized":False,"physical_joules_measured":False}
if __name__=="__main__":
    p=HERE/"CERTIFICATE.json";s=json.dumps(build(),sort_keys=True,indent=2)+"\n"
    if "--write" in sys.argv:p.write_text(s)
    else:
        require(p.read_text()==s,"checkpoint certificate mismatch")
        print(s,end="")
