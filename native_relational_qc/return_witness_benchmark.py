"""Deterministic local-native and synthetic-loss benchmark; no hardware calls."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path
from random import Random
from .return_witness import (MODELS,COUNTS,native_return,make_plan,digest,observe,rank_gate)

SEED=2026122807
TRIALS=128
ATTEMPTS=512
SCENARIOS=(
    ("ideal",0,0,0),
    ("loss_20_percent",200,200,0),
    ("loss_70_percent",700,700,0),
    ("loss_95_percent",950,950,0),
    ("selective_negative_erasure",0,1000,0),
    ("calibrated_2_percent_flips_20_percent_loss",200,200,20),
)

def exact_bank():
    out=[]
    for d in (1,2,4,8):
        table={}
        for m in MODELS:
            rows=[]
            for n in range(2*d+1):
                v,q,c,a=native_return(d,m,n)
                rows.append({"n":n,"return":v,"request_sha256":q,"circuit_sha256":c,"answer_sha256":a})
            table[m]=rows
        assert all(table[m][j]["return"]=="0" for m in MODELS for j in range(1,2*d))
        assert [table[m][-1]["return"] for m in MODELS]==["1","-1","0"]
        rank={m:rank_gate([(F(r["return"]),F(r["return"])) for r in rows])["conditional_cosine_mode_lower_bound"]
              for m,rows in table.items()}
        assert rank["aligned"]==d+1 and rank["staggered"]==d and rank["strict_finer"]==d+1
        out.append({"depth":d,"settings":table,"certified_rank_lower_bound":rank})
    return out

def draw_counts(plan,model,loss_plus,loss_minus,flip,rng):
    setting,=plan["settings"];T=setting["attempts"];r=F(setting["predictions"][model]["return"])
    positive=negative=0
    for _ in range(T):
        y=(1 if r==1 else -1 if r==-1 else (1 if rng.getrandbits(1) else -1))
        if rng.randrange(1000)<flip:y=-y
        if rng.randrange(1000)<(loss_plus if y==1 else loss_minus):continue
        if y==1:positive+=1
        else:negative+=1
    return {"schema":COUNTS,"plan_sha256":digest(plan),"settings":[{"return_index":setting["return_index"],
                "attempts":T,"positive":positive,"negative":negative,"missing":T-positive-negative}]}

def classify_nearest(plan,data):
    # Deliberately naive comparator: discard missing attempts and take nearest
    # conditional accepted mean. It is not an optimized conventional verifier.
    row,=data["settings"];total=row["positive"]+row["negative"]
    if not total:return []
    x=F(row["positive"]-row["negative"],total)
    s,=plan["settings"]
    distances={m:abs(x-F(s["predictions"][m]["return"])) for m in plan["catalogue"]}
    minimum=min(distances.values())
    return [m for m,v in distances.items() if v==minimum]

def compare_interval(plan,rep):
    record,=rep["records"];lo,hi=map(F,record["target_return_interval"]);s,=plan["settings"]
    return [m for m in plan["catalogue"] if lo<=F(s["predictions"][m]["return"])<=hi]

def counter():
    return {"correct_singleton":0,"wrong_singleton":0,"unresolved":0,"model_mismatch":0}

def update(t,selected,truth):
    if len(selected)==1:
        t["correct_singleton" if selected[0]==truth else "wrong_singleton"]+=1
    else:t["unresolved" if selected else "model_mismatch"]+=1

def run():
    rng=Random(SEED);rows=[]
    for name,lp,lm,flip in SCENARIOS:
        plan=make_plan(4,attempts=ATTEMPTS,readout_error=str(F(2*flip,1000)))
        results={m:counter() for m in ("exact_erasure_aware","interval_only","naive_accepted_only")}
        for truth in MODELS:
            for _ in range(TRIALS):
                c=draw_counts(plan,truth,lp,lm,flip,rng)
                rep=observe(plan,c,origin="SYNTHETIC_SEEDED_COUNTS")
                update(results["exact_erasure_aware"],rep["compatible_models"],truth)
                update(results["interval_only"],compare_interval(plan,rep),truth)
                update(results["naive_accepted_only"],classify_nearest(plan,c),truth)
        rows.append({"scenario":name,"trials":3*TRIALS,"attempts_per_trial":ATTEMPTS,"results":results})
    pair=make_plan(4,attempts=ATTEMPTS,catalogue=MODELS[:2])
    pair_results={m:counter() for m in ("exact_erasure_aware","interval_only","naive_accepted_only")}
    for truth in pair["catalogue"]:
        for _ in range(TRIALS):
            c=draw_counts(pair,truth,950,950,0,rng)
            rep=observe(pair,c,origin="SYNTHETIC_SEEDED_COUNTS")
            update(pair_results["exact_erasure_aware"],rep["compatible_models"],truth)
            update(pair_results["interval_only"],compare_interval(pair,rep),truth)
            update(pair_results["naive_accepted_only"],classify_nearest(pair,c),truth)
    rows.append({"scenario":"pair_only_95_percent_loss","trials":2*TRIALS,
                 "attempts_per_trial":ATTEMPTS,"results":pair_results})
    body={"schema":"nrqc-return-witness-benchmark-v1",
          "evidence_class":"LOCAL_IDEAL_CALCULATION_AND_SEEDED_SYNTHETIC_COUNTS",
          "hardware_job_id":None,"seed":SEED,"fixed_trials_per_model":TRIALS,
          "scope":"declared grid catalogue and independent simulated calibrated trinary draws",
          "exact_native_bank":exact_bank(),"synthetic_cases":rows}
    return {**body,"certificate_sha256":digest(body)}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group();group.add_argument("--out",type=Path);group.add_argument("--verify",type=Path)
    args=p.parse_args(argv);r=run()
    if args.verify:
        if r!=json.loads(args.verify.read_text(encoding="utf-8")):
            raise ValueError("benchmark certificate mismatch")
        print("PASS_RETURN_WITNESS_BENCHMARK",r["certificate_sha256"])
    elif args.out:
        with args.out.open("x",encoding="utf-8") as f:json.dump(r,f,sort_keys=True,indent=2);f.write("\n")
    else:print(json.dumps(r,sort_keys=True,indent=2))
if __name__=="__main__":main()
