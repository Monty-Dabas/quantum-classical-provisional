"""Run explicitly after setup. Uses real disposable SETU clients and IEL-1."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import json
from threading import Thread
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from . import ledger
from .app import Handler, ThreadingHTTPServer


class TransportTests(unittest.TestCase):
    def test_delivery_replay_and_rejection(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            for req,n in [(dict(mode="note",before="अक्षर"*90,after="अक्षर"*90+"!"),1),
                          (dict(mode="phase",phases="17062435"*8,tolerance=15),4)]:
                report = ledger.run(req,root)
                self.assertEqual(report["receivers"],n)
                self.assertEqual(report["events"],3+n)
                self.assertTrue(all(d["match"] for d in report["deliveries"]))
                proof,again = ledger.get(report["id"],root)
                self.assertEqual(again,report)
                with self.assertRaisesRegex(ValueError,"checkpoint"):
                    ledger.replay_proof(proof,"0"*64)
                altered=deepcopy(proof)
                altered["records"][-1]["tau"]["payload"]["report"]["bits"]+=1
                with self.assertRaisesRegex(ValueError,"IEL replay"):
                    ledger.replay_proof(altered)
                # A fresh syntactically valid ledger over the wrong result must still fail.
                core,storage = ledger.iel()
                other = root/("bad-"+report["id"])
                storage.init_ledger(str(other))
                for record in altered["records"]:
                    entry=storage.append_transition(str(other),core.Transition.from_dict(record["tau"]))
                (other/"head.txt").write_text(entry.commit_hash)
                self.assertTrue(storage.verify_ledger(str(other))["ok"])
                with self.assertRaisesRegex(ValueError,"Typed replay"):
                    ledger.replay_proof(ledger.export(other))
                row = deepcopy(proof["records"][2]["tau"]["payload"]["proof"])
                row["primary"]["receipt"]["currentCertHash"]="0"*64
                headers = proof["records"][1]["tau"]["payload"]
                with self.assertRaisesRegex(ValueError,"SETU"):
                    ledger.bridge(dict(action="verify",rows=[row],packet=headers["packet"],
                                       baseline=headers["baseline"]))
            self.assertEqual(len(ledger.history(root)),2)

    def test_browser_boundary(self):
        with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
            thread=Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                url=f"http://127.0.0.1:{server.server_port}"
                with urlopen(url,timeout=10) as f:
                    self.assertIn("Phase lab",f.read().decode())
                for origin,want in [("https://example.invalid",403),(url,400)]:
                    bad=Request(url+"/api/send",data=b'{}',headers={
                        "Origin": origin, "Content-Type":"application/json"})
                    with self.assertRaises(HTTPError) as err:
                        urlopen(bad,timeout=10)
                    self.assertEqual(err.exception.code,want)
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
