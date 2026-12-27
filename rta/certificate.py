"""Exhaust all conflicts at every algebraic transition in the phase model."""
from itertools import combinations, product
from pathlib import Path
from .codec import (Exact, ROOT_HALF, canonical, color, cut, distance, loads,
                    real_sign, require, table, width)

CERT = Path(__file__).with_name("certificate.json")
LABELS = tuple(product(range(8), repeat=2))


def lower_bound(bits):
    if bits == 2:
        return set(product((1,7),repeat=2))
    if bits == 4:
        return set(product((0,1,7),repeat=2))
    universal = {(j,k) for j,k in LABELS if (j-k)%4 == 0}
    return universal | set(product((0,1,2,6,7),repeat=2))


def levels():
    s = ROOT_HALF
    return [Exact(), (1-s)/2, s/2, Exact(1)/2, s, (1+s)/2, Exact(1)]


def generate():
    # Distinct distances between any two projected readings, divided by two.
    distances = {(r,j,k):distance(cut(r,j),cut(r,k))/2
                 for r in range(4) for j,k in LABELS}
    require(set(distances.values()) == set(levels()), "Unexpected boundary set")
    reports = []
    for eps in levels():
        bits = width(eps)
        overlap = {key: real_sign(d-eps) <= 0 for key,d in distances.items()}
        conflicts = set()
        for u,v in combinations(LABELS,2):
            if any(overlap[r,u[0],v[0]] and overlap[r,u[1],v[1]] for r in range(4)):
                conflicts.add((u,v))
                require(color(*u,bits) != color(*v,bits), "Two ambiguous states share a code")
        clique = sorted(lower_bound(bits))
        require(all(edge in conflicts for edge in combinations(clique,2)), "False clique")
        require(2**(bits-1) < len(clique) <= 2**bits, "No matching fixed-bit bound")
        words = [color(*u,bits) for u in LABELS]
        require(set(words)==set(range(2**bits)), "Unused or invalid word")
        reports.append({"epsilon_a_b":[str(eps.a),str(eps.b)], "bits":bits,
                        "conflicts":len(conflicts), "clique_size":len(clique),
                        "color_table":words})
    return {"schema":"rta-exact-1","native_runs":[meta for _,meta in table()],
            "phase_pairs":len(LABELS),"receivers":4,"levels":reports}


def check():
    actual = generate()
    require(canonical(actual)==canonical(loads(CERT.read_bytes())), "Frozen certificate mismatch")
    return {"status":"PASS","phase_pairs":64,"receivers":4,"exact_levels":len(actual["levels"]),
            "unordered_pair_comparisons":len(actual["levels"])*2016,
            "minimum_bits":[d["bits"] for d in actual["levels"]]}
