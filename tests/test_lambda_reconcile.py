import sys
import tempfile
import unittest
from pathlib import Path
from subprocess import run
from hashlib import sha256

try:
    from rta.lambda_reconcile import pack,repair,parse,prefix_packet
    MODULE=["-m","rta.lambda_reconcile"]
except ImportError:
    from lambda_reconcile import pack,repair,parse,prefix_packet
    MODULE=[str(Path(__file__).with_name("lambda_reconcile.py"))]


class TestLambdaReconciliation(unittest.TestCase):
    def test_api_signed_wrap_and_refusal(self):
        target=bytes([0,255,31,76,100,100,100,100])
        cache=bytes([255,0,31,76,100,100,100,100])
        packet=pack(target,2)
        self.assertEqual(repair(packet,cache,sha256(target).digest()),(target,(0,1)))
        self.assertEqual(prefix_packet(packet,1),pack(target,1))
        self.assertEqual(parse(packet)[:2],(8,2))
        with self.assertRaises(ValueError):repair(packet,cache,b"\x00"*32)
        with self.assertRaises(ValueError):repair(packet,cache[:-1])

    def test_real_file_cli_roundtrip_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); target=p/"target";cache=p/"cache";packet=p/"packet";out=p/"out"
            data=bytes(range(256))*16
            target.write_bytes(data)
            modified=bytearray(data)
            for i in (5,77,1000,4095):modified[i]^=255
            cache.write_bytes(modified)
            cmd=[sys.executable,"-B",*MODULE]
            result=run([*cmd,"pack",str(target),str(packet),"--budget","4"],capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(packet.stat().st_size,56)
            args=[*cmd,"repair",str(packet),str(cache),str(out),"--trusted-sha256",sha256(data).hexdigest()]
            result=run(args,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(out.read_bytes(),data)
            self.assertNotEqual(run(args,capture_output=True).returncode,0)
            self.assertEqual(out.read_bytes(),data)


if __name__=="__main__":
    unittest.main()
