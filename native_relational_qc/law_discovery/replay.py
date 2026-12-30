"""Learn the observable gate calculus of the existing ideal Bell calculator."""
from .discover import discover, require, digest, no_cap_control, run_cli, ROOT
from ..bell_memory import read
from ..compact import CompactCircuit
from itertools import product

ALPHABET=tuple("ab")

def source(word, changed=False, local=False, phase=False):
    circuit=CompactCircuit(2).add("h",0).add("cx",0,1)
    for token in word:
        if token not in ALPHABET: raise ValueError("unknown port")
        circuit.add({"a":"h","b":"id" if changed else "s"}[token],0)
        if phase:
            for g in "xzxz": circuit.add(g,0)  # -I: invisible in all density reports
    return read(circuit,"ZI" if local else "ZZ")

def build():
    # For one fixed second-site Pauli index, first-site X,Y,Z is a
    # 3D invariant correlation carrier under arbitrary single-qubit unitary gates.
    # No gate matrices, Clifford group size, identity, or candidate relations
    # passed to learn_linear.
    book,bank,p=discover(ALPHABET,source,3,7)
    p["relations"]=[book.relation(u,v,bank) for u,v in
                    (("aa",""),("bbbb",""),("ababab",""),("ab","ba"),("b",""))]
    p["raw_queries_total"]=len(bank.data)
    require(p["rank"]==3 and p["operator_monoid_size"]==24,"Clifford closure differs")
    require(all(r["global"] for r in p["relations"][:3]) and
            not p["relations"][3]["global"] and not p["relations"][4]["global"],"gate relations differ")
    # Alter one opaque port. The recovery must now produce a different law book.
    altered,abank,ap=discover(ALPHABET,lambda w:source(w,changed=True),3,5)
    w=tuple("ababab")
    require(bank(w)!=abank(w),"changed source did not break discovered law")
    # Local means are blind on a maximally entangled input; zero rank.
    blind,bb,bp=discover(ALPHABET,lambda w:source(w,local=True),3,5)
    require(bp["rank"]==0 and bp["operator_monoid_size"]==1,"local blindness missed")
    # A global phase insertion cannot be identified by these exact reports.
    phase_checks=0
    for n in range(6):
        for w2 in product(ALPHABET,repeat=n):
            require(source(w2,phase=True)==bank(w2),"phase blindness failed")
            phase_checks+=1
    return {"schema":"roml-quantum-law-discovery/1","scope":"existing ideal Bell simulator, fixed exact ZZ report; no QPU or shot claim",
            "upstream":"a88238ad2dff0abfbedfa9d4c5d52d7bc26a2e02",
            "source_sha256":{n:digest(ROOT.parent/n) for n in ("bell_memory.py","stabilizer.py","compact.py","pauli_engine.py","exact.py","large_register.py")},
            "implementation_sha256":{n:digest(ROOT/n) for n in ("discover.py","replay.py")},
            "baseline":p,"changed_port":{"rank":ap["rank"],"operator_monoid_size":ap["operator_monoid_size"],
                      "witness":"".join(w),"baseline":bank(w),"changed":abank(w)},
            "local_blind_control":{"rank":bp["rank"],"operator_monoid_size":bp["operator_monoid_size"],
                                   "tested_words":bp["test"]["horizon_checks"]},
            "global_phase_control":{"same_report_checks":phase_checks,"phase_identifiable":False},
            "no_rank_cap":no_cap_control()}

if __name__=="__main__":
    run_cli(build)
