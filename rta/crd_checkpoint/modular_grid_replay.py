"""Offline exact modular telemetry of frozen repair comparison records."""
from hashlib import sha256
from pathlib import Path
import json
from recognition_spectral.grid import compile_pair, select_pair

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[1]/"rta/ADAPTIVE_RECONCILE_CERTIFICATE.json"
PIN="5dd560a7e92fdc740171dc10e68770b4453f2b320d93a0ab553ba91fb950b1fc"


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def build():
    raw=SOURCE.read_bytes()
    require(sha256(raw).hexdigest()==PIN,"source mismatch")
    records=json.loads(raw)["records"]
    for r in records:
        s=r["staged"]
        require(s["total_bytes"]==s["sender_bytes"]+s["receiver_bytes"],"invalid summary")
    v=tuple(r["staged"]["total_bytes"]-r["fixed"]["total_bytes"] for r in records)
    require(len(v)==22,"frozen record count")
    p=compile_pair(range(len(v)),11,12)
    b=p.observe(v)
    direct={(side,r):sum(v[i] for i in range(r,len(v),m))
            for side,m in enumerate(p.moduli) for r in range(m)}
    require(b==direct,"matched conventional residue sums")
    require(p.recover(p.decode(p.encode(b)))==v,"exact original indexed metric")
    c=p.certify(b)
    require(sum(x*x for x in v)<=c["coefficient_energy_upper"],"absolute bound")
    # Separate synthetic experiment with declared changed positions, not an
    # algorithm for finding unknown changes or a proposed wire format.
    positions=(0,5,17,30)
    deltas=(1,-2,3,-4)
    s=select_pair(positions,(2,3,4,5,7,11))
    require(s.injective and s.recover(s.observe(deltas))==deltas,"declared sparse repair values")
    # A different record with identical metrics has identical telemetry.
    q=[dict(r) for r in records]
    q[0]["fixture"]="different-fixture"
    require(q!=records and tuple(r["staged"]["total_bytes"]-r["fixed"]["total_bytes"] for r in q)==v,
            "identity negative control")
    return {"status":"PASS","source_sha256":PIN,"cases":len(records),"grid":p.moduli,
            "rank":p.rank,"minimum_channels":p.rank,"raw_grid_bins":len(p.vertices),
            "matched_direct_values":len(v),"signed_total_bytes_from_frozen_records":str(c["dc"]),
            "metric_energy_upper":str(c["coefficient_energy_upper"]),
            "synthetic_known_positions":{"positions":positions,"grid":s.moduli,"rank":s.rank},
            "identity_invisible":True,"new_wire_bytes_saved":0,"live_network_tested":False,
            "limits":"Numerical replay only; no change to wire protocol, repair authentication, real transport or physical joules."}


if __name__=="__main__":
    import sys
    out=json.dumps(build(),indent=2,sort_keys=True)+"\n"
    if "--verify" in sys.argv:
        require(out==(HERE/"MODULAR_GRID_CERTIFICATE.json").read_text(),"receipt mismatch")
    print(out,end="")
