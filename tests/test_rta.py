"""Pure exact codec and native calculator controls. No relay or external checkout."""
from fractions import Fraction as F
from itertools import product
from unittest import TestCase
import random
import zlib

from rta import codec as c
from rta import certificate as cert

SID = "a"*32


class RtaTests(TestCase):
    def test_frozen_proof(self):
        self.assertEqual(cert.check()["minimum_bits"],[2,4,4,6,6,6,6])

    def test_exact_boundaries(self):
        low = (1-c.ROOT_HALF)/2
        for t, expected in [(low-c.Exact(F(1,10**18)),2),(low,4),
                            (c.Exact(F(49,100)),4),(c.Exact(F(1,2)),6)]:
            self.assertEqual(c.width(t),expected)
        self.assertEqual(len(cert.lower_bound(6)),34)

    def test_complete_pair_family_and_noise_edges(self):
        phases = "".join(a+b for a,b in product("01234567",repeat=2))
        for error,bits in ((0,2),(14,2),(15,4),(35,4),(36,4),(49,4),(50,6),(100,6)):
            req = {"mode":"phase","phases":phases,"tolerance":error}
            selected,base,_ = c.prepare(req,SID)
            self.assertEqual(selected["bits"],64*bits)
            for cache in c.caches(req):
                self.assertEqual(c.decode(selected["packet"],SID,cache),phases)
                self.assertEqual(c.decode(base["packet"],SID,cache),phases)

    def test_naive_low_bit_and_wrong_context(self):
        # A simple projection onto the first phase misses a change in the second.
        self.assertEqual(c.cut(0,1),c.cut(0,7))
        self.assertNotEqual(c.color(0,1,2),c.color(0,7,2))
        req = {"mode":"phase","phases":"17","tolerance":0}
        selected,_,_ = c.prepare(req,SID)
        cache = c.caches(req)[0]
        with self.assertRaises(ValueError):
            c.decode(selected["packet"],"b"*32,cache)
        cache["samples"][0]=["10","0"]
        with self.assertRaises(ValueError):
            c.decode(selected["packet"],SID,cache)

    def test_padding_and_noncanonical(self):
        req = {"mode":"phase","phases":"17","tolerance":1}
        a,_,_=c.prepare(req,SID)
        obj=c.loads(a["packet"])
        obj[-1]="/w=="
        with self.assertRaises(ValueError):
            c.decode(c.canonical(obj),SID,c.caches(req)[0])
        with self.assertRaises(ValueError):
            c.loads('{"id":1,"id":2}')

    def test_notes(self):
        rng = random.Random(81)
        for n in (1,9,600,1700):
            a = "".join(rng.choice("Zगॐ 🙏2026\n") for _ in range(n))
            for b in (a,a[:n//2]+"φ"+a[n//2:],"🌍","a"*32000):
                req=dict(mode="note",before=a,after=b)
                selected,base,sizes = c.prepare(req,SID)
                self.assertEqual(len(selected["packet"]),min(sizes.values()))
                for codec,context,raw in c.note_choices(a.encode(),b.encode()):
                    packet=c.canonical(["RTA1",SID,codec,len(b.encode()),context,
                                        c.b64encode(raw).decode()])
                    self.assertEqual(c.decode(packet,SID,{"note":a}),b)

    def test_wrong_prior_and_excess_data(self):
        a = "0123456789abcdef"*1000
        req = dict(mode="note",before=a,after=a+"!")
        selected,_,_=c.prepare(req,SID)
        self.assertEqual(selected["codec"],"cut")
        with self.assertRaisesRegex(ValueError,"prior"):
            c.decode(selected["packet"],SID,{"note":"old"})
        for data in (zlib.compress(b"x"*33000), zlib.compress(b"x")+b"garbage"):
            packet = c.canonical(["RTA1",SID,"zip",1,"",c.b64encode(data).decode()])
            with self.assertRaises(ValueError):
                c.decode(packet,SID,{"note":""})

    def test_malformed(self):
        for phases,t in [("00",True),("1",0),("77",101),("09",0),("00"*65,2)]:
            with self.assertRaises(ValueError):
                c.prepare(dict(mode="phase",phases=phases,tolerance=t),SID)
        for v in ("","न"*11000):
            with self.assertRaises(ValueError):
                c.prepare(dict(mode="note",before="",after=v),SID)

    def test_portable_handoff(self):
        from rta.portable import write_note, read_note
        for base, target, name in [("", "🌻", "raw"), ("किताब"*100, "किताब"*99+"كتاب", "cut")]:
            data = write_note(dict(mode="note",before=base,after=target),SID)
            self.assertEqual(read_note(data,base),target)
            fields = c.loads(data)
            self.assertEqual(fields[1][2],name)
            fields[2] = "0"*64
            with self.assertRaisesRegex(ValueError,"digest"):
                read_note(c.canonical(fields).encode(),base)
            if name=="cut":
                with self.assertRaisesRegex(ValueError,"prior"):
                    read_note(data,base+"!")
            with self.assertRaises(ValueError):
                read_note(data+b"\n",base)
