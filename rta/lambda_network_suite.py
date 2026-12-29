"""CI regression: real pinned transport and GUI API, not mocked delivery."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.request import Request, urlopen
from . import ledger, lambda_transport as lt
from .app import Handler, ThreadingHTTPServer
from .codec import canonical


class LambdaNetworkTests(unittest.TestCase):
    def test_cache_blindness_and_exact_repair(self):
        target = "A"*512
        sid = "a"*32
        req = dict(mode="lambda", after=target, budget=4, caches=["X"+target[1:]])
        p, _, _ = lt.prepare(req, sid)
        changed = req | {"caches": ["", "z"*512, target]}
        self.assertEqual(p, lt.prepare(changed, sid)[0])
        for m in lt.METHODS:
            self.assertIsNotNone(lt.receive(p[m], sid, req["caches"][0])["digest"])
        self.assertIsNone(lt.receive(p["lambda"], sid, "")["digest"])
        self.assertIsNone(lt.receive(p["lambda"], sid, "Z"*512)["digest"])
        with self.assertRaises(ValueError):
            lt.prepare(req | {"budget": True}, sid)

    def test_actual_gui_api_delivery_and_tamper(self):
        target = "".join(chr(33+(i*i+19*i)%90) for i in range(4096))
        request = dict(mode="lambda", after=target, budget=4,
                       caches=[" "+target[1:], "Z"*len(target)])
        with TemporaryDirectory() as d, ThreadingHTTPServer(("127.0.0.1",0), Handler) as server:
            root = Path(d)
            original_run,original_get,original_history = ledger.run,ledger.get,ledger.history
            with patch.object(ledger,"run",lambda req:original_run(req,root)), \
                 patch.object(ledger,"get",lambda sid:original_get(sid,root)), \
                 patch.object(ledger,"history",lambda:original_history(root)):
                thread=Thread(target=server.serve_forever,daemon=True)
                thread.start()
                try:
                    url=f"http://127.0.0.1:{server.server_port}"
                    def get(path):
                        with urlopen(url+path,timeout=100) as f:
                            return f.read()
                    def post(path,body):
                        req=Request(url+path,data=canonical(body).encode(),
                                    headers={"Origin":url,"Content-Type":"application/json"})
                        with urlopen(req,timeout=100) as f:
                            return json.load(f)
                    self.assertIn(b'id="lambdaTab"',get("/"))
                    self.assertIn(b'id="networkRows"',get("/"))
                    report=post("/api/send",request)
                    self.assertEqual(report["decoded"],target)
                    self.assertEqual(report["network"]["methods"]["lambda"]["fallbacks"],1)
                    self.assertEqual(report["network"]["receivers"][0]["lambda"]["fallbacks"],0)
                    for m in lt.METHODS:
                        numbers=report["network"]["methods"][m]
                        self.assertEqual(numbers["total"],numbers["setup"]+numbers["exchange"])
                        self.assertEqual(numbers["total"],sum(r[m]["total"] for r in report["network"]["receivers"]))
                    sid=report["id"]
                    proof=json.loads(get("/api/proof/"+sid))
                    self.assertEqual(post("/api/proof/verify",{"proof":proof,"head":report["head"]})["head"],report["head"])
                    self.assertEqual(post("/api/replay/"+sid,{})["head"],report["head"])
                    self.assertEqual(json.loads(get("/api/history"))["runs"][0]["mode"],"lambda")
                    rows=[r["tau"]["payload"]["proof"] for r in proof["records"][2:-1]]
                    bad=deepcopy(rows)
                    bad[0]["lambda"]["messages"][0]["http"][0]["request"]+=1
                    with self.assertRaisesRegex(ValueError,"counter mismatch"):
                        ledger.derive(request,sid,report["created"],bad,False)
                    bad=deepcopy(rows)
                    bad[1]["lambda"]["messages"].pop()
                    with self.assertRaisesRegex(ValueError,"Incomplete exchange"):
                        ledger.derive(request,sid,report["created"],bad,False)
                    bad=deepcopy(rows)
                    bad[1]["lambda"]["messages"][2]["evidence"]["receipt"]["previousCertHash"]="0"*64
                    with self.assertRaisesRegex(ValueError,"SETU"):
                        ledger.derive(request,sid,report["created"],bad,True)
                finally:
                    server.shutdown()
                    thread.join()


if __name__ == "__main__":
    unittest.main()
