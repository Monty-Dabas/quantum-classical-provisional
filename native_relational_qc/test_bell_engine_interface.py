"""Connect the actual ideal Bell calculator to the shared current engine."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from .adaptive_bell_memory import closure, recognize
from .bell_memory import signatures, prepare, read


@unittest.skipUnless(os.environ.get("NRQC_RKF_ROOT"), "explicit pinned RKF checkout required")
class BellRecognitionInterfaceTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(os.environ["NRQC_RKF_ROOT"])

    def test_actual_future_observations(self):
        for name in signatures():
            prepared = "" if name=="id" else name
            for seed in (["ZZ"],["XX","ZZ"]):
                for future in ("h","shh"):
                    result = recognize(seed,prepared,future,rkf_checkout=self.root)
                    required = closure(seed)[-1]
                    self.assertEqual(sorted(result["observations"]),required)
                    self.assertEqual(result["exact_expectation_requests"],len(required))
                    self.assertEqual(result["retained_rank"],len(required))
                    self.assertEqual(result["observations"],{p:read(prepare(prepared),p) for p in required})
                    self.assertEqual(result["expectations"],{p:read(prepare(prepared+future),p) for p in seed})
                    self.assertIsNone(result["hardware_job_id"])

    def test_restricted_actions_and_refusals(self):
        for gates,future,rank in (("h","hh",2),("s","sss",1)):
            result=recognize(["ZZ"],"",future,gates,rkf_checkout=self.root)
            self.assertEqual(result["retained_rank"],rank)
            self.assertEqual(result["expectations"],{"ZZ":1})
        for seed,future,gates in (([],"h","hs"),(["ZI"],"h","hs"),
                                  (["ZZ","ZZ"],"h","hs"),(["ZZ"],"t","hs"),(["ZZ"],"s","h")):
            with self.assertRaises(ValueError):
                recognize(seed,"",future,gates,rkf_checkout=self.root)
        with TemporaryDirectory() as missing:
            with self.assertRaisesRegex(ValueError,"pinned RKF"):
                recognize(["ZZ"],"","h",rkf_checkout=missing)
