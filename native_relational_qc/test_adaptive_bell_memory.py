import json
import unittest
from .adaptive_bell_memory import closure, packet, CERTIFICATE


class AdaptiveBellTests(unittest.TestCase):
    def test_frozen_certificate(self):
        self.assertEqual(packet(),json.loads(CERTIFICATE.read_text()))

    def test_restricted_gates(self):
        self.assertEqual(closure(["ZZ"],"h"),[["ZZ"],["XZ","ZZ"]])
        self.assertEqual(closure(["ZZ"],"s"),[["ZZ"]])
        for seed, gates in (([],"hs"),(["ZZ","ZZ"],"hs"),(["ZZ"],"t"),(["ZI"],"hs")):
            with self.assertRaises(ValueError):
                closure(seed,gates)
