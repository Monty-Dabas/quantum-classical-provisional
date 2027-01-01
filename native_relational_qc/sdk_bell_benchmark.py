"""Measured full actual ideal Bell acquisition + exact readout, five repeats."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import statistics
import time

from .adaptive_bell_memory import recognize
from .bell_memory import signatures,prepare,read
from .sdk_bell_readout import BellBatch,recognize_batch,SDK_REVISION,_admit_sdk


def check(arms, expected, repeats):
    names=tuple(arms)
    times={name:[] for name in names}
    for name in names:
        if arms[name]() != expected:
            raise RuntimeError("exact report mismatch: "+name)
    for i in range(repeats):
        order=names[i%len(names):]+names[:i%len(names)]
        if i%2: order=order[::-1]
        for name in order:
            start=time.perf_counter_ns()
            got=arms[name]()
            times[name].append(time.perf_counter_ns()-start)
            if got != expected:
                raise RuntimeError("exact report mismatch: "+name)
    return {k:{"samples_ns":v,"median_ns":int(statistics.median(v))} for k,v in times.items()}


def run(root,repeats=5,quick=False):
    orbit=tuple("" if name=="id" else name for name in signatures())
    cases=[(["ZZ"],"h",orbit[:1]),(["ZZ"],"shh",orbit),
           (["XX","ZZ"],"hs"*16,orbit),(["XX","ZZ"],"hs"*32,orbit*2)]
    if quick: cases=[(["ZZ"],"shh",orbit[:3]),(["XX","ZZ"],"hs"*16,orbit)]
    records=[]
    for seed,word,preps in cases:
        def old():
            return [recognize(seed,p,word,rkf_checkout=root) for p in preps]
        def forward():
            session=BellBatch(seed,word,"hs",rkf_checkout=root,sdk_mode=False)
            return [session.read(p) for p in preps]
        def sdk():
            # Time even the rejected short candidate, but do not route real
            # requests to it. For admitted workload time the actual API.
            if _admit_sdk(seed,preps,word,"hs"):
                return recognize_batch(seed,preps,word,rkf_checkout=root)["records"]
            session=BellBatch(seed,word,"hs",rkf_checkout=root,sdk_mode=True)
            return [session.read(p) for p in preps]
        expected=old()
        # Independent native future preparation, not merely both engines agreeing.
        for prep,report in zip(preps,expected,strict=True):
            native={p:read(prepare(prep+word),p) for p in seed}
            if native!=report["expectations"]:
                raise RuntimeError("independent native result mismatch")
        exact=check({"existing_single_interface":old,"precompiled_forward_batch":forward,
                     "sdk_fixed_word_batch":sdk},expected,repeats)
        routed=recognize_batch(seed,preps,word,rkf_checkout=root)
        if routed["records"]!=expected or (routed["sdk_revision"] is not None)!=_admit_sdk(seed,preps,word,"hs"):
            raise RuntimeError("admission changed legacy record")
        records.append({"seed":seed,"word_length":len(word),"records":len(preps),
                        "sdk_admitted":_admit_sdk(seed,preps,word,"hs"),
                        "expectation_requests":sum(r["exact_expectation_requests"] for r in expected),
                        "exact_report_sha256":sha256(json.dumps(expected,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
                        "timings":exact})
    return {"sdk_revision":SDK_REVISION,"baseline_revision":"358636aacf890845ed991e21bc1bd4917180b0c3",
            "python":platform.python_version(),"repeats":repeats,"quick":quick,
            "scope":"full local ideal circuit preparation, same actual observation requests, pinned source validation and compilation included; independent native future comparison outside timed arms; no QPU or general-circuit speed claim",
            "cases":records}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rkf-checkout",required=True)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--repeats",type=int,default=5)
    parser.add_argument("--quick",action="store_true")
    args=parser.parse_args()
    if not 3<=args.repeats<=9: parser.error("3..9 repeats")
    result=json.dumps(run(args.rkf_checkout,args.repeats,args.quick),indent=2,sort_keys=True)+"\n"
    if args.out:
        with args.out.open("x",encoding="utf-8") as file: file.write(result)
    else: print(result)
