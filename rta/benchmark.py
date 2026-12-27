"""Run real local transfers with built-in samples. Do not publish session proofs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from .ledger import run


def suite():
    base = ("Field note 14 · Yamuna floodplain\n\n"
            "Meet at the east gate at 08:30 on Saturday. Bring the field map and the hand lens.\n\n"
            "We’ll walk the same transect and record water depth at each marker before the first ferry passes.\n\n"
            "कृपया पुराना नक्शा साथ लाएँ।")
    revision = base.replace("08:30","09:15")
    yield "short",dict(mode="note",before="",after="आज")
    yield "cold",dict(mode="note",before="",after=revision)
    yield "warm",dict(mode="note",before=base,after=revision)
    for eps in (0,15,50):
        yield f"phase-{eps}", dict(mode="phase", phases="17062435"*16, tolerance=eps)


def measure():
    with TemporaryDirectory() as root:
        for case,request in suite():
            result=run(request,Path(root))
            metrics={k:result[k] for k in ("codec","bits","baseline_bits","packet_bytes",
                     "baseline_packet_bytes","submission_bytes","baseline_submission_bytes",
                     "ack_submission_bytes","receivers","events","candidates")}
            yield dict(case=case,**metrics)


if __name__=="__main__":
    print(json.dumps(list(measure()),indent=2,sort_keys=True))
