"""Opt-in fixed-word batch over the existing ideal Bell observation catalog.

No new simulator, acquisition settings, physical shots or certificate.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from .adaptive_bell_memory import _engine, recognize
from .bell_memory import PROBES, conventional, prepare, read, require

SDK_REVISION = "dfcad07a65ca6045b7a597bc0ed83cd7b76f12c7"
SDK_SOURCES = {
    "recognition_sdk/__init__.py": "05670c1014f744672a1fe64d07483c12f88ab5bce2cf3ff222a9480999e92388",
    "recognition_sdk/engine_sources.json": "bc9574f6284f9c2cea15566461cb46cd68bf6e239ba283f932d369f393a99195",
}


def load_sdk(root):
    root = Path(root).resolve(strict=True)
    for relative, digest in SDK_SOURCES.items():
        path = root / relative
        require(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest,
                "pinned RKF SDK source missing or changed: " + relative)
    if "recognition_sdk" in sys.modules:
        origin = getattr(sys.modules["recognition_sdk"], "__file__", None)
        require(origin and Path(origin).resolve() == (root/"recognition_sdk/__init__.py").resolve(),
                "another SDK checkout is already loaded")
    sys.path.insert(0,str(root))
    try:
        import recognition_sdk as sdk
    finally:
        sys.path.pop(0)
    require(sdk.__version__ == "1.0.0rc1" and
            sdk.verify_engine_sources() == "cf0b368ff476c187e0c45db598b3f78c9ce4ad05",
            "SDK engine pin mismatch")
    return sdk


class BellBatch:
    """One fixed source bank and action word; re-acquire every actual record.

    Internal forward comparator uses the same retained acquisition and
    precompiled transfer, but evolves the all-future state gate by gate.
    """
    def __init__(self, seed, future, gates, *, rkf_checkout, sdk_mode):
        require(bool(seed) and len(set(seed)) == len(seed) and all(p in PROBES for p in seed),
                "nonempty distinct Pauli bank required")
        require(isinstance(gates,str) and gates and set(gates) <= {"h","s"},
                "unsupported gate list")
        require(isinstance(future,str) and len(future)<=64 and set(future)<=set(gates),
                "undeclared future word")
        self.seed, self.future = tuple(seed), future
        revision, pn, rep, _, fast = _engine(rkf_checkout)
        self.revision,self.rep,self.fast = revision,rep,fast
        sdk = load_sdk(rkf_checkout) if sdk_mode else None
        api = sdk if sdk is not None else rep
        planner = sdk if sdk is not None else pn
        unit = "correlation"
        carrier = api.Schema("ideal-bell-hs", tuple(api.Axis(p,unit) for p in PROBES))
        identity = tuple(tuple(int(i==j) for j in range(9)) for i in range(9))
        self.views = {p:api.make_view(carrier,p,(api.Axis(p,unit),),(identity[j],))
                      for j,p in enumerate(PROBES)}
        target = api.make_view(carrier,"target",tuple(api.Axis(p,unit) for p in seed),
                               tuple(identity[PROBES.index(p)] for p in seed))
        world = {g:api.View(carrier,carrier,tuple(zip(*(conventional(e,g) for e in identity))))
                 for g in sorted(set(gates))}
        self.purpose = planner.compile_purpose(target,world)
        self.network = planner.Network(self.views,tuple(planner.Recipe(p,(),(p,),1,"read") for p in PROBES))
        plan = self.network.plan(self.purpose,())
        require(plan.status=="PASS" and plan.cost==len(plan.order)
                and len(set(plan.order))==len(plan.order),"ideal source incomplete")
        self.order = plan.order
        self.cost = plan.cost
        self.bank = api.make_view(carrier,"selected-bank",tuple(api.Axis(p,unit) for p in self.order),
                                  tuple(identity[PROBES.index(p)] for p in self.order))
        self.units = (unit,)*len(self.order)
        self.sdk_mode = sdk_mode
        if sdk_mode:
            self.program = sdk.compile_word_readout(self.bank,target,world,tuple(future))
        else:
            retained = api.make_view(carrier,"retained-purpose",
                tuple(api.Axis(f"basis-{i}",unit) for i in range(self.purpose.rank)),
                self.purpose.required)
            self.program = rep.transfer(self.bank,retained)

    def read(self, prepared):
        require(isinstance(prepared,str) and len(prepared)<=64 and set(prepared)<={"h","s"},
                "invalid ideal preparation")
        circuit = prepare(prepared)
        record = "ideal-bell/" + prepared
        def acquire(name,gives,key):
            require(gives==(name,) and key==record,"unexpected acquisition")
            return {name:self.rep.Encoded(self.views[name],key,
                    self.fast.Vector.from_values((read(circuit,name),)))}
        # Execute the same structural minimum plan against this fresh circuit.
        records = self.network.execute_order(self.order,{},record,acquire)
        self.network.validate(records,record)
        require(set(records)==set(self.order),"unexpected actual observation bank")
        values = tuple(records[p].value.fractions()[0] for p in self.order)
        if self.sdk_mode:
            result = self.program.read(record,values,units=self.units).value.fractions()
        else:
            z = self.program.apply(self.rep.Encoded(
                self.bank,record,self.fast.Vector.from_values(values))).value
            for g in self.future:
                z = self.purpose.world[g].apply(z)
            result = self.purpose.read.apply(z).fractions()
        require(all(v in (-1,0,1) for v in result),"unexpected ideal expectation")
        # Exact legacy record shape, legacy engine revision and probe costs;
        # wrapper separately identifies the SDK version/revision.
        return {"engine":"PDRC","engine_revision":self.revision,"prepared":prepared,
                "future":self.future,"observations":{p:int(v) for p,v in zip(self.order,values,strict=True)},
                "expectations":{p:int(v) for p,v in zip(self.seed,result,strict=True)},
                "retained_rank":self.purpose.rank,"exact_expectation_requests":self.cost,
                "evidence_class":"LOCAL_IDEAL_CALCULATION","hardware_job_id":None}


def _admit_sdk(seed, preparations, future, gates):
    # Conservative workload admission based on the audited two-column bank.
    # This is an opt-in performance policy, not a validity/accuracy condition.
    return tuple(seed)==("XX","ZZ") and set(gates)=={"h","s"} and (
        len(preparations)>=24 and len(future)>=32)


def recognize_batch(seed, preparations, future, gates="hs", *, rkf_checkout):
    """Explicit fixed-word batch; route only the audited long two-column class."""
    require(not isinstance(preparations,(str,bytes)), "explicit preparation sequence required")
    preparations = tuple(preparations)
    require(1<=len(preparations)<=256, "batch must contain 1..256 records")
    require(bool(seed) and len(set(seed))==len(seed) and all(p in PROBES for p in seed),
            "nonempty distinct Pauli bank required")
    require(isinstance(gates,str) and gates and set(gates)<={"h","s"},
            "unsupported gate list")
    require(isinstance(future,str) and len(future)<=64 and set(future)<=set(gates),
            "undeclared future word")
    require(all(isinstance(p,str) and len(p)<=64 and set(p)<={"h","s"} for p in preparations),
            "invalid ideal preparation")
    if not _admit_sdk(seed,preparations,future,gates):
        return {"backend":"PDRC","sdk_revision":None,
                "records":[recognize(seed,p,future,gates,rkf_checkout=rkf_checkout)
                           for p in preparations]}
    session = BellBatch(seed,future,gates,rkf_checkout=rkf_checkout,sdk_mode=True)
    return {"backend":"RKF-SDK/1.0.0rc1","sdk_revision":SDK_REVISION,
            "records":[session.read(word) for word in preparations]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rkf-checkout",required=True)
    parser.add_argument("--seed",nargs="+",default=["ZZ"])
    parser.add_argument("--prepared",action="append",required=True)
    parser.add_argument("--future",required=True)
    parser.add_argument("--gates",default="hs")
    args=parser.parse_args()
    print(json.dumps(recognize_batch(args.seed,args.prepared,args.future,args.gates,
                                    rkf_checkout=args.rkf_checkout),sort_keys=True,indent=2))

if __name__=="__main__":
    main()
