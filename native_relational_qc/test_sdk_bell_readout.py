"""No physical jobs, no regenerated evidence. Compare all actual legacy fields."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from .adaptive_bell_memory import recognize
from .bell_memory import signatures,prepare,read
from .sdk_bell_readout import recognize_batch,BellBatch,load_sdk,SDK_REVISION


@unittest.skipUnless(os.environ.get("NRQC_SDK_ROOT"),"explicit trusted SDK checkout required")
class SDKBellTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(os.environ["NRQC_SDK_ROOT"])
        self.preps=tuple("" if p=="id" else p for p in signatures())

    def test_24_actual_reports_and_independent_native_outputs(self):
        for word in ("hs"*16,"hhs"*16):
            seed=["XX","ZZ"]
            result=recognize_batch(seed,self.preps,word,rkf_checkout=self.root)
            self.assertEqual(result["sdk_revision"],SDK_REVISION)
            old=[recognize(seed,p,word,rkf_checkout=self.root) for p in self.preps]
            self.assertEqual(result["records"],old)
            for p,record in zip(self.preps,result["records"],strict=True):
                self.assertEqual(record["expectations"],{q:read(prepare(p+word),q) for q in seed})
                self.assertEqual(record["exact_expectation_requests"],6)
                self.assertIsNone(record["hardware_job_id"])

    def test_forward_comparator_and_record_independence(self):
        word="sh"*16
        seed=["XX","ZZ"]
        session=BellBatch(seed,word,"hs",rkf_checkout=self.root,sdk_mode=False)
        new=recognize_batch(seed,self.preps,word,rkf_checkout=self.root)["records"]
        self.assertEqual(new,[session.read(p) for p in self.preps])

    def test_short_and_one_column_use_existing_backend(self):
        for seed,preps,word in ((["ZZ"],self.preps,"hs"*16),
                               (["XX","ZZ"],self.preps,"h"),
                               (["XX","ZZ"],self.preps[:1],"hs"*16)):
            with patch("native_relational_qc.sdk_bell_readout.load_sdk",
                       side_effect=AssertionError("SDK must not be imported on fallback")):
                got=recognize_batch(seed,preps,word,rkf_checkout=self.root)
            self.assertEqual(got["backend"],"PDRC")
            self.assertIsNone(got["sdk_revision"])
            self.assertEqual(got["records"],[recognize(seed,p,word,rkf_checkout=self.root) for p in preps])

    def test_refusals_and_missing_sdk(self):
        for seed,preps,word in (([],self.preps,"h"),(["XX","ZZ"],[],"h"),
                               (["XX","ZZ"],self.preps,"t"),
                               (["XX","ZZ"],self.preps+("t",),"hs"*16)):
            with self.assertRaises(ValueError):
                recognize_batch(seed,preps,word,rkf_checkout=self.root)
        with TemporaryDirectory() as missing:
            with self.assertRaisesRegex(ValueError,"pinned RKF SDK"):
                load_sdk(missing)
