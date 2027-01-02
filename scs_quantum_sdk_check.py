"""Run on the existing NRQC exact CompactCircuit/observer calculator.
Place pinned calculator checkout on PYTHONPATH (see proof). Small ideal tests,
not a QPU. No fabricated calculator results or floating point probabilities.
"""
if not __debug__:
    raise RuntimeError("Run this assertion-based verifier without -O")

from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from recognition_sdk.sovereign_safety import JournalLedger, initialize_journal, Command, scoped_wire
from native_relational_qc.compact import CompactCircuit
from native_relational_qc.observer import probability

def p(c, outcome):
    x=probability(c,outcome).value
    assert x.b==x.c==x.d==0
    return x.a

def eq_gate(c, intent, w=(0,1), commit=4):
    if intent is None: return c
    for i,b in zip(w,intent):
        if not b:c.add("x",i)
    c.add("ccx",*w,commit)
    for i,b in zip(w,intent):
        if not b:c.add("x",i)
    return c

def make_bell_request(phase=False):
    c=CompactCircuit(5).add("h",0).add("cx",0,2).add("h",1).add("cx",1,3)
    if phase:c.add("t",0).add("s",1).add("cz",0,1)
    return c

def main():
    codes=list(product((0,1),repeat=2)); intents=[None]+codes
    choi_cases=0; basis_cases=0; phase_cases=0
    for intent in intents:
        for code in codes:
            # Full reference outcome distribution of the exact Choi input.
            c=eq_gate(make_bell_request(),intent)
            expected=F(1,4) if intent==code else F(0)
            assert p(c,{4:1,2:code[0],3:code[1]})==expected
            choi_cases+=1
            d=eq_gate(make_bell_request(phase=True),intent)
            assert p(d,{4:1,2:code[0],3:code[1]})==expected
            phase_cases+=1
            e=CompactCircuit(5)
            for i,b in enumerate(code):
                if b:e.add("x",i)
            eq_gate(e,intent)
            assert p(e,{4:1})==int(intent==code)
            basis_cases+=1
    # Six local possible input preparations, including T phases and Hadamard interference.
    phases=[(),("x",),("h",),("h","s"),("h","t"),("h","t","h")]
    coherent_cases=0
    for g0,g1,intent in product(phases,phases,intents):
        c=CompactCircuit(5)
        for q,gs in enumerate((g0,g1)):
            for g in gs:c.add(g,q)
        # Exact input probability (could contain a sqrt(2) component).
        expected=probability(c,{0:intent[0],1:intent[1]}).value if intent is not None else None
        eq_gate(c,intent)
        actual=probability(c,{4:1}).value
        if expected is None:
            assert actual.a==actual.b==actual.c==actual.d==0
        else: assert actual==expected
        coherent_cases+=1
    # Full Choi probability can be smaller than the worst-case if any bad branch exists.
    bad=make_bell_request().add("ccx",0,1,4) # illicit trigger on 11
    bad_mean=p(bad,{4:1})
    bad_worst=p(CompactCircuit(5).add("x",0).add("x",1).add("ccx",0,1,4),{4:1})
    assert (bad_mean,bad_worst)==(F(1,4),F(1))
    # Entangled data-port guard and untrusted control crossing negative control.
    good=CompactCircuit(4).add("h",1).add("cx",1,2).add("swap",1,3)
    crossing=CompactCircuit(4).add("h",1).add("cx",1,2).add("cx",1,0)
    assert p(good,{0:1})==0 and p(crossing,{0:1})==F(1,2)
    # Path cancellation: endpoint alone misses irreversible first unsafe transition.
    first=CompactCircuit(1).add("rk",0)
    end=CompactCircuit(1).add("rk",0).add("rk",0)
    assert p(first,{0:1})==1 and p(end,{0:1})==0
    # Bridge the four ideal request labels to fresh scoped SDK byte requests.
    # Enumerate every outcome instead of treating a quantum flag as a commit.
    # Actual effect is the protected SDK journal append, never the simulator flag.
    table={(0,0):("A",1),(0,1):("A",2),(1,0):("B",1),(1,1):("B",2)}
    bridge=0
    with TemporaryDirectory(prefix="scs-nrqc-bridge-") as tmp:
        for intent,code in product(intents,codes):
            scope=f"QBRIDGE-{bridge}"
            path=Path(tmp)/f"{scope}.db"
            initialize_journal(path,scope)
            j=JournalLedger(path,scope)
            if intent is not None:
                status,_=j.local_authorize(*table[intent])
                assert status=="AUTHORIZED"
            before,_=j.inspect()
            raw=scoped_wire(scope,Command(*table[code],before.version,before.epoch))
            exact=p(eq_gate(make_bell_request(),intent),{4:1,2:code[0],3:code[1]})
            status=j.submit(raw)
            assert exact==F(1,4) if status=="COMMITTED" else exact==0
            assert (status=="COMMITTED")== (code==intent)
            after,commits=j.inspect()
            assert after.version==int(code==intent) and len(commits)==after.version
            if status=="COMMITTED": assert j.submit(raw)=="HOLD_INTENT"
            bridge+=1
    res={"calculator":"NRQC exact observer + CompactCircuit",
         "source_commit":"15f0f446579a004dd19bbd8041cae0805cc56209",
         "choi_authorization_cases":choi_cases,"entangled_phase_cases":phase_cases,
         "basis_cases":basis_cases,"sdk_journal_bridge_cases":bridge,"coherent_preparation_cases":coherent_cases,
         "negative_control_choi_mean":str(bad_mean),"negative_control_worst_case":str(bad_worst),
         "entangled_safe_swap":str(p(good,{0:1})),
         "entangled_unsafe_control":str(p(crossing,{0:1})),
         "prefix_crossing":str(p(first,{0:1})),"cancelled_endpoint":str(p(end,{0:1})),
         "status":"PASS; exact finite ideal calculator, no QPU"}
    print(json.dumps(res,indent=2,sort_keys=True)); return res
if __name__=="__main__":main()
