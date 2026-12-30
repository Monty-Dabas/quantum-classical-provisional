"""Minimum stable retained Pauli-correlation bank for actual ideal Bell H/S source."""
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


if __name__=="__main__":
    print(json.dumps(packet(),sort_keys=True,indent=2))
