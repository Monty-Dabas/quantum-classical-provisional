import unittest
from fractions import Fraction as F
from math import comb

from native_relational_qc import rqi as r
from native_relational_qc.rqi_star import session


class TestRQI(unittest.TestCase):
    def setUp(self):
        self.plan = r.read(r.NETWORK)
        self.req = r.read(r.HERE/"rqi_star.json")

    def test_frozen(self):
        self.assertEqual(r.encode(r.certificate()),r.encode(r.read(r.CERTIFICATE)))

    def test_routes(self):
        out = r.simulate(self.plan)["services"]
        c = out["remote_cnot"]
        self.assertEqual(c["recognition"],c["conventional_joint"])
        self.assertEqual(c["recognition"]["expected_heralds"],40500)
        self.assertEqual(c["independent_links"]["expected_heralds"],32000)
        self.assertEqual(c["rate_only"]["qualifying_rate"],0)
        self.assertEqual(out["z_truth"]["recognition"]["conditional_score"],1)

    def test_correlations_break(self):
        self.plan["noise_groups"][2][1] = [["II","3/5"],["IX","1/5"],["XI","1/5"]]
        out = r.simulate(self.plan)
        self.assertEqual(out["channels"]["Alice>C>Bob"]["recognition"][0], F(3,5))
        self.assertEqual(out["services"]["remote_cnot"]["recognition"]["route"],"Alice>B>Bob")

    def test_more_hops(self):
        self.assertEqual(r.witness("XYZ")["fidelity"],1)
        self.assertEqual(r.witness("XIY")["fidelity"],0)
        self.assertEqual(r.witness("II",feedback=False)["fidelity"], F(1,4))

    def test_zero(self):
        self.plan["swap_success"]=0
        self.assertIsNone(r.simulate(self.plan)["services"]["remote_cnot"]["recognition"]["route"])
        self.assertIsNone(r.pilots(self.plan,r.synthetic_pilots(self.plan))["route"])

    def test_pilot_independence(self):
        self.plan.pop("noise_groups")
        record = r.read(r.PILOTS)
        self.assertEqual(r.pilots(self.plan,record)["route"],"Alice>C>Bob")
        record["routes"]["Alice>C>Bob"]["no_herald"] += 1
        with self.assertRaises(ValueError):
            r.pilots(self.plan,record)

    def test_tail(self):
        p = F(4,7)
        for n in range(1,12):
            for k in range(n+1):
                self.assertEqual(r.tail(n,k,p),sum(comb(n,i)*p**i*(1-p)**(n-i)
                                                     for i in range(k,n+1)))

    def test_star(self):
        out = session(self.req)
        self.assertEqual(out["resource_fidelities"],[F(1,2)]*2)
        self.assertEqual(out["recognition_fidelity"],F(99,100))
        self.assertEqual(out["paired_herald_probability"], F(81,100))
        for p in (0,F(1,2),1):
            self.req["joint_z"] = {w:str((p if w[0]==w[1] else 1-p)/F(2))
                                   for w in ("00","01","10","11")}
            out = session(self.req)
            self.assertEqual(out["resource_fidelities"],[F(1,2)]*2)
            self.assertEqual(out["recognition_fidelity"],p)

    def test_epoch_and_endpoint(self):
        for field,v in (("session","old"),("epoch",0),("to","Left"),("success",True)):
            req = r.read(r.HERE/"rqi_star.json")
            req["links"][1][field] = v
            with self.assertRaises(ValueError):
                session(req)

    def test_fail_closed(self):
        self.plan["noise_groups"][1][0] = [0,1]
        with self.assertRaises(ValueError):
            r.simulate(self.plan)
        self.req.pop("joint_z")
        with self.assertRaises(ValueError):
            session(self.req)
