import copy,json,unittest
from fractions import Fraction as F
from native_relational_qc.return_witness import (
    MODELS, analytic, native_return, make_plan, synthetic_counts, observe, verify,
    rank_gate, sampling_radius, _hoeffding_ok, demo, digest, COUNTS, binomial_upper_cutoff,
)

class ReturnWitnessTest(unittest.TestCase):
    def test_first_return_and_native(self):
        for d in (1,2,4,8):
            r={m:[F(native_return(d,m,n)[0]) for n in range(2*d+1)] for m in MODELS}
            for m in MODELS:
                self.assertEqual(r[m],[F(1)]+[F(0)]*(2*d-1)+[analytic(d,m,2*d)])
            self.assertEqual(r['aligned'][-1]-r['staggered'][-1],2)
            ra=rank_gate([(x,x) for x in r["aligned"]])
            rs=rank_gate([(x,x) for x in r["staggered"]])
            self.assertEqual(ra["conditional_cosine_mode_lower_bound"],d+1)
            self.assertEqual(rs["conditional_cosine_mode_lower_bound"],d)
    def test_demo(self):
        a=demo(4)["cases"]
        for model in MODELS:
            self.assertEqual(a[model]["compatible"],[model])
        for model in ("all_missing","biased_loss","high_loss"):
            self.assertEqual(a[model]["status"],"UNRESOLVED")
        self.assertEqual(a["rank_aligned"]["rank"]["conditional_cosine_mode_lower_bound"],5)
        self.assertEqual(a["rank_staggered"]["rank"]["conditional_cosine_mode_lower_bound"],4)
    def test_hoeffding_bound(self):
        for shots in (1,128,512,100_000):
            for settings in (1,8,16):
                a=F(1,100)
                r=sampling_radius(shots,settings,a)
                self.assertTrue(r==2 or _hoeffding_ok(shots*r*r/2,settings,a))
                if r>F(1,10000) and r<2:
                    self.assertFalse(_hoeffding_ok(shots*(r-F(1,10000))**2/2,settings,a))
    def test_exact_binomial_and_erasure_pair(self):
        from math import comb
        for n in range(1,16):
            for p in (F(0),F(1,5),F(1,2),F(4,5),F(1)):
                for a in (F(1,20),F(1,100)):
                    cutoff=binomial_upper_cutoff(n,p,a)
                    def tail(k):return sum(F(comb(n,i))*p**i*(1-p)**(n-i) for i in range(k,n+1))
                    self.assertLessEqual(tail(cutoff),a)
                    self.assertGreater(tail(cutoff-1),a)
        p=make_plan(4,catalogue=MODELS[:2])
        for m,sign in (("aligned","positive"),("staggered","negative")):
            c=synthetic_counts(p,m,loss="all")
            c["settings"][0][sign]=1
            c["settings"][0]["missing"]-=1
            self.assertEqual(observe(p,c)["compatible_models"],[m])
        self.assertEqual(observe(p,synthetic_counts(p,"aligned",loss="all"))["status"],"UNRESOLVED")
    def test_count_and_tamper(self):
        p=make_plan(2);c=synthetic_counts(p,"aligned")
        r=observe(p,c,origin="SYNTHETIC_EXACT_COUNTS")
        self.assertEqual(verify(r)["status"],"REPLAY_MATCH")
        for key,value in (("missing",1),("attempts",513),("positive",-1),("positive",True)):
            z=copy.deepcopy(c);z["settings"][0][key]=value
            with self.assertRaises(ValueError):observe(p,z)
        z=copy.deepcopy(c);z["plan_sha256"]="a"*64
        with self.assertRaises(ValueError):observe(p,z)
        z=copy.deepcopy(p);z["settings"][0]["predictions"]["aligned"]["return"]="0"
        with self.assertRaises(ValueError):observe(z,c)
        z=copy.deepcopy(r);z["status"]="UNRESOLVED"
        with self.assertRaises(ValueError):verify(z)
        p2=make_plan(2,mode="rank")
        c2=synthetic_counts(p2,"aligned");c2["settings"].pop()
        with self.assertRaises(ValueError):observe(p2,c2)
    def test_empty_loss_and_drift(self):
        p=make_plan(2,step_error="1/2",readout_error="1/4")
        r=observe(p,synthetic_counts(p,"aligned"))
        self.assertEqual(r["status"],"UNRESOLVED")
        r=observe(p,synthetic_counts(p,"aligned",loss="all"))
        self.assertIsNone(r["records"][0]["conditional_accepted_mean"])
        self.assertEqual(r["records"][0]["yield"],"0")
        self.assertEqual(r["records"][0]["target_return_interval"],["-1","1"])
        self.assertEqual(rank_gate([(F(1),F(1)),(F(1),F(1)),(F(-1),F(-1))])["status"],"STATIONARY_RETURN_INCONSISTENT")
    def test_raw_bytes(self):
        import hashlib
        p=make_plan(2); c=synthetic_counts(p,"staggered")
        raw=json.dumps(c,indent=2).encode()
        r=observe(p,c,artifact_sha256=hashlib.sha256(raw).hexdigest())
        self.assertTrue(verify(r,raw)["raw_counts_checked"])
        with self.assertRaises(ValueError):verify(r,raw+b" ")
    def test_no_false_resolution_zero_conflict(self):
        p=make_plan(2,mode="rank",attempts=100_000)
        c=synthetic_counts(p,"aligned")
        # force impossible r1=1 and r2=-1; cannot be a PSD stationary return.
        T=p["attempts_per_setting"]
        for row,n in zip(c["settings"],range(1,5)):
            if n==1:
                row.update(positive=T,negative=0,missing=0)
            elif n==2:
                row.update(positive=0,negative=T,missing=0)
        r=observe(p,c)
        self.assertEqual(r["status"],"STATIONARY_RETURN_INCONSISTENT")
        self.assertIsNone(r["rank_certificate"]["conditional_cosine_mode_lower_bound"])

if __name__=="__main__":unittest.main()
