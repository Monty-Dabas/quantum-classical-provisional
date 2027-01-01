"""Minimum stable retained Pauli-correlation bank for actual ideal Bell H/S source."""
import argparse
import sys
from itertools import combinations, product
from pathlib import Path
import json
import hashlib

from .bell_memory import PROBES, conventional, signatures, prepare, read, require

CERTIFICATE = Path(__file__).with_name("adaptive_bell_memory_certificate.json")


def pullback(gate, probe):
    """Find exact signed-coordinate pullback from the existing source transport."""
    i = PROBES.index(probe)
    result = []
    for j, p in enumerate(PROBES):
        e = tuple(int(k == j) for k in range(len(PROBES)))
        value = conventional(e, gate)[i]
        if value:
            result.append((p, value))
    require(len(result) == 1 and result[0][1] in (-1,1), "non-permutation gate")
    return result[0]


def closure(seed, gates="hs"):
    require(seed and len(set(seed)) == len(seed) and all(p in PROBES for p in seed),
            "nonempty distinct Pauli bank required")
    require(gates and set(gates) <= {"h", "s"}, "unsupported gate list")
    active = set(seed)
    layers = [sorted(active)]
    while True:
        remaining = {pullback(g,p)[0] for g in gates for p in active} - active
        if not remaining:
            return layers
        active |= remaining
        layers.append(sorted(active))


def word_pullback(probe, word):
    sign = 1
    for g in reversed(word):
        probe, s = pullback(g, probe)
        sign *= s
    return probe, sign


def packet():
    # All 24 native stabilizer source states already admitted by the frozen test.
    rows = signatures()
    words = [""] + ["".join(w) for k in range(1,4) for w in product("hs", repeat=k)]
    # Independent conventional word expansion: evolve every coordinate vector,
    # then identify all possibly nonzero entries in the observation rows.
    columns = []
    for j in range(9):
        base = tuple(int(i==j) for i in range(9))
        traces = {}
        for w in words:
            v = base
            for g in w:
                v = conventional(v,g)
            traces[w] = v
        columns.append(traces)
    # Cross-check signed prediction against actual native state preparations.
    native_checks = 0
    for name, initial in rows.items():
        prefix = "" if name == "id" else name
        for w in words:
            c = prepare(prefix+w)
            for p in PROBES:
                q, sign = word_pullback(p,w)
                require(read(c,p) == sign*initial[PROBES.index(q)], "native future differs")
                native_checks += 1
    records = []
    for k in range(1,10):
        for seed in combinations(PROBES,k):
            layers = closure(seed)
            active = layers[-1]
            baseline = sorted(PROBES[j] for j in range(9) if any(
                columns[j][w][PROBES.index(p)] for w in words for p in seed))
            require(active == baseline, "conventional word closure mismatch")
            # Closed bank uniquely determines all future seeded readings, but
            # may not distinguish entire Bell states (depending on the bank).
            groups = {tuple(r[PROBES.index(p)] for p in active) for r in rows.values()}
            records.append({"seed":list(seed),"ranks":[len(v) for v in layers],
                            "retained":active,"extra":len(active)-len(seed),
                            "distinguished_orbit_classes":len(groups)})
    one = next(r for r in records if r["seed"]==["ZZ"])
    two = next(r for r in records if r["seed"]==["XX","ZZ"])
    require(one["retained"]==["XZ","YZ","ZZ"] and one["distinguished_orbit_classes"]==6,
            "one-column positive control")
    require(two["distinguished_orbit_classes"]==24, "two-column positive control")
    # Actual H return compression on the one-axis ZZ port: H² is identity
    # whereas its compressed first moment is zero. This is a P10 false match.
    p1, s1 = word_pullback("ZZ","h")
    p2, s2 = word_pullback("ZZ","hh")
    require((p1,s1,p2,s2)==("XZ",1,"ZZ",1),"H complementary return")
    # Same false model predicts zero first return and zero second return.
    return {"schema":"nrqc-adaptive-bell-memory/1","hardware_job_id":None,
            "evidence_class":"LOCAL_IDEAL_CALCULATION","catalog_cases":len(records),
            "native_future_checks":native_checks,"one_column":one,"two_column":two,
            "h_return":{"first_compression":0,"second_compression":1,"second_defect":1},
            "records_sha256":hashlib.sha256(json.dumps(records,sort_keys=True,separators=(",",":")).encode()).hexdigest()}

def _engine(root):
    """Load the operator-selected, source-pinned canonical recognition code."""
    manifest = json.loads(Path(__file__).with_name("rkf_bell_sources.json").read_text())
    root = Path(root).resolve(strict=True)
    require(root.is_dir(), "RKF checkout must be a directory")
    for file, digest_expected in manifest["files"].items():
        p = root / file
        require(p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() == digest_expected,
                "pinned RKF source missing or changed: " + file)
        module = file.removesuffix(".py").replace("/", ".").removesuffix(".__init__")
        if module in sys.modules:
            origin = getattr(sys.modules[module], "__file__", None)
            require(origin is not None and Path(origin).resolve() == p.resolve(),
                    "another RKF checkout is already loaded")
    sys.path.insert(0, str(root))
    try:
        from applications.recognition_unified import purpose_network, representation, engine, fast
    finally:
        sys.path.pop(0)
    return manifest["revision"], purpose_network, representation, engine, fast


def recognize(seed, prepared, future, gates="hs", *, rkf_checkout):
    """Recognize selected future ideal Bell responses through canonical PDRC.

    Get only the kernel-selected actual initial stabilizer expectations;
    transport their retained state for the declared future word.
    """
    require(seed and len(set(seed)) == len(seed) and all(p in PROBES for p in seed),
            "nonempty distinct Pauli bank required")
    require(gates and set(gates) <= {"h","s"}, "unsupported gate list")
    require(isinstance(prepared,str) and len(prepared)<=64 and set(prepared)<= {"h","s"},
            "invalid ideal preparation")
    require(isinstance(future,str) and len(future)<=64 and set(future)<=set(gates),
            "undeclared future word")
    revision, pn, rep, _, fast = _engine(rkf_checkout)
    unit = "correlation"
    carrier = rep.Schema("ideal-bell-hs", tuple(rep.Axis(p,unit) for p in PROBES))
    identity = tuple(tuple(int(i==j) for j in range(9)) for i in range(9))
    views = {p:rep.make_view(carrier,p,(rep.Axis(p,unit),),(identity[j],))
             for j,p in enumerate(PROBES)}
    target = rep.make_view(carrier,"target",tuple(rep.Axis(p,unit) for p in seed),
                           tuple(identity[PROBES.index(p)] for p in seed))
    world = {g:rep.View(carrier,carrier,tuple(zip(*(conventional(e,g) for e in identity))))
             for g in sorted(set(gates))}
    purpose = pn.compile_purpose(target,world)
    network = pn.Network(views,tuple(pn.Recipe(p,(),(p,),1,"read") for p in PROBES))
    circuit = prepare(prepared)
    record = "ideal-bell/" + prepared
    def acquire(name, gives, key):
        require(gives==(name,) and key==record,"unexpected acquisition")
        return {name:rep.Encoded(views[name],key,fast.Vector.from_values((read(circuit,name),)))}
    status, records, order, unavailable, cost, _ = network.resolve(purpose,{},record,acquire)
    require(status=="PASS" and not unavailable, "ideal source incomplete")
    z = network.recognize_purpose(purpose,records,record)
    for g in future:
        z = purpose.world[g].apply(z)
    result = purpose.read.apply(z).fractions()
    require(all(v in (-1,0,1) for v in result),"unexpected ideal expectation")
    return {"engine":"PDRC","engine_revision":revision,"prepared":prepared,"future":future,
            "observations":{p:int(records[p].value.fractions()[0]) for p in order},
            "expectations":{p:int(v) for p,v in zip(seed,result,strict=True)},
            "retained_rank":purpose.rank,"exact_expectation_requests":cost,
            "evidence_class":"LOCAL_IDEAL_CALCULATION","hardware_job_id":None}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--rkf-checkout")
    cli.add_argument("--seed",nargs="+",default=["ZZ"])
    cli.add_argument("--prepared",default="")
    cli.add_argument("--future",default="")
    cli.add_argument("--gates",default="hs")
    args = cli.parse_args()
    if args.rkf_checkout is None and (args.seed!=["ZZ"] or args.prepared or args.future or args.gates!="hs"):
        cli.error("a requested Bell response requires --rkf-checkout")
    output = (recognize(args.seed,args.prepared,args.future,args.gates,rkf_checkout=args.rkf_checkout)
              if args.rkf_checkout is not None else packet())
    print(json.dumps(output,sort_keys=True,indent=2))


if __name__=="__main__":
    main()

