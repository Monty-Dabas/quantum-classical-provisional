"""Three-processor experiment: two simultaneous Bell resources, one shared phase."""
from fractions import Fraction as F

from .dynamic import DynamicCircuit, expectation
from . import relational_quantum_calculator as observer
from .rqi import encode, node, count, prob, require, read


def distributed(phase, faults):
    """Remote CNOT fanout on 0 -> 1,2. Bell pairs (3,4), (5,6)."""
    count(phase, 0, 7)
    require(faults in ("00","01","10","11"), "invalid phase errors")
    c = DynamicCircuit(7, 4).add("h",0)
    for _ in range(phase):
        c.add("t",0)
    for i, bit in enumerate(faults):
        a, b, k = 3+2*i, 4+2*i, 2*i
        c.add("h",a).add("cx",a,b)
        if bit == "1":
            c.add("z",b)
        c.add("cx",0,a).measure(a,k).add("x",b,condition={k:1})
        c.add("cx",b,i+1).add("h",b).measure(b,k+1).add("z",0,condition={k+1:1})
    out = {}
    for key, word in zip(observer.QUERY_ORDER, ("XXX","YXX","XYX","ZII","ZIZ"), strict=True):
        v = expectation(c,{i:p for i,p in enumerate(word) if p != "I"}).value
        require(not v.c and not v.d, "unexpected imaginary expectation")
        out[key] = observer.exact(v.a,v.b)
    return out


def session(req):
    """Offline request with disposable endpoint aliases and one shared epoch."""
    require(type(req) is dict and set(req) == {"schema","session","epoch","participants",
            "links","phase","joint_z","min_fidelity"} and req["schema"] == "rqi-star-1",
            "unexpected request")
    sid, epoch = node(req["session"]), count(req["epoch"],0,10**9)
    phase = count(req["phase"],0,7)
    names = req["participants"]
    require(type(names) is list and len(names) == 3 and len(set(map(node,names))) == 3,
            "three distinct session aliases required")
    links = req["links"]
    require(type(links) is list and len(links) == 2, "two link records required")
    delivery = F(1)
    for target, row in zip(names[1:],links):
        require(type(row) is dict and set(row) == {"session","epoch","from","to","success"}
                and row["session"] == sid and count(row["epoch"],0,10**9) == epoch
                and row["from"] == names[0] and row["to"] == target, "link context mismatch")
        delivery *= prob(row["success"])
    threshold = prob(req["min_fidelity"])
    require(threshold > F(1,2), "threshold must exceed one half")
    law = req["joint_z"]
    require(type(law) is dict and set(law) == {"00","01","10","11"}, "joint evidence required")
    p = {w:prob(v) for w,v in law.items()}
    require(sum(p.values()) == 1, "distribution must sum to one")
    parity = sum((-1)**w.count("1") * v for w,v in p.items())
    fidelity = (1+parity)/2
    conventional = p["00"]+p["11"]
    require(fidelity == conventional, "joint comparison")
    a, b = p["10"]+p["11"], p["01"]+p["11"]
    return {"request":req, "evidence":"declared synthetic model only",
            "resource_fidelities":[1-a,1-b], "paired_herald_probability":delivery,
            "recognition_fidelity":fidelity if delivery else None,
            "conventional_joint_fidelity":conventional if delivery else None,
            "independence_prediction":(1-a)*(1-b)+a*b if delivery else None,
            "marginals_only_bounds":[abs(1-a-b),1-abs(a-b)] if delivery else None,
            "decision":"MODEL_ELIGIBLE" if delivery and fidelity >= threshold else "ABSTAIN"}


def star_check():
    from pathlib import Path
    ref = {k: observer.predicted_signature(k) for k in observer.PHASES}
    outcomes = {}
    for k in observer.PHASES:
        for w in ("00","01","10","11"):
            actual = distributed(k,w)
            found = observer.compatible(ref, actual.items())
            require(found == ((k+4*w.count("1")) % 8,), "GHZ dynamic check failed")
            outcomes[f"{k}:{w}"] = found[0]
    return {"session":session(read(Path(__file__).with_name("rqi_star.json"))),
            "minimum_settings":observer.minimum_separators(ref)["minimum"],
            "identified_phase":outcomes}


if __name__ == "__main__":
    import sys
    from pathlib import Path
    try:
        if len(sys.argv)>2:
            raise ValueError("supply at most one request")
        print(encode(session(read(sys.argv[1] if len(sys.argv)==2 else
                                  Path(__file__).with_name("rqi_star.json")))))
    except (ValueError, OSError, ArithmeticError, TypeError) as e:
        sys.exit(f"FAIL: {e}")
