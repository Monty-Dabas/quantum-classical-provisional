"""Loss-inclusive SGC return discriminator and effective cosine-mode witness.

Only local exact calculator execution and unauthenticated count intake.
No device access, automatic hardware qualification, or source authentication.
"""
from __future__ import annotations

import argparse
from fractions import Fraction as F
from functools import lru_cache
import hashlib
import json
from pathlib import Path

from .calculator import calculate, validate, loads

PLAN = "nrqc-return-witness-plan-v1"
COUNTS = "nrqc-return-witness-counts-v1"
REPORT = "nrqc-return-witness-report-v1"
DEPTHS = (1, 2, 4, 8, 16)
MODELS = ("aligned", "staggered", "strict_finer")
CONTRACT = (
    "Fixed declared coherent return and repeated preparation; calibrated step/readout errors.",
    "Independent repeated trinary attempts within each fixed setting; no optional stopping.",
    "Target mean lies within the population missing-outcome completion interval plus declared systematic error.",
    "This completion relation needs independent instrument evidence; arbitrary loss alone does not establish it.",
    "Model singleton is conditional on the declared catalogue, not proof of physical model membership.",
    "No hardware access or authentication of reported counts."
)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(obj):
    return hashlib.sha256(canonical(obj).encode()).hexdigest()


def require_keys(d, keys):
    if not isinstance(d, dict) or set(d) != set(keys):
        raise ValueError("unexpected or missing fields")


def rational(x, minimum, maximum):
    if not isinstance(x, str) or len(x) > 100:
        raise ValueError("use a bounded rational string")
    q = F(x)
    if not minimum <= q <= maximum:
        raise ValueError("rational out of range")
    return q


def integer(x, a, b):
    if type(x) is not int or not a <= x <= b:
        raise ValueError("integer outside bounds")
    return x


def grid(depth, model):
    if type(depth) is not int or depth not in DEPTHS or model not in MODELS:
        raise ValueError("unsupported depth or model")
    return (4 * depth if model == "strict_finer" else 2 * depth,
            model != "aligned")


def request(depth, model, n):
    """Native controlled phase experiment: X expectation on ancilla q0."""
    length, stagger = grid(depth, model)
    integer(n, 0, 4 * depth)
    wires = length.bit_length()  # one control plus log2(length) system wires
    ops = [["h", [i]] for i in range(wires)]
    step = ([["p" + str(2 * length), [0]]] if stagger else []) + [
        ["cp" + str(length >> j), [0, j + 1]] for j in range(wires - 1)
    ]
    return {"schema": "nrqc-calculator-v1", "backend": "cyclotomic_pow2",
            "n_qubits": wires, "operations": ops + step * n,
            "queries": [{"id": "return", "kind": "expectation", "paulis": {"0": "X"}}]}


def analytic(depth, model, n):
    """Independent geometric-sum reference for a uniform phase grid."""
    length, stagger = grid(depth, model)
    if n % length:
        return F(0)
    return F(-1 if stagger and (n // length) % 2 else 1)


@lru_cache(maxsize=1024)
def native_return(depth, model, n):
    req = request(depth, model, n)
    result = calculate(req)
    if (result.get("status") != "completed" or result.get("backend") != "cyclotomic_pow2"
            or result.get("evidence_class") != "LOCAL_IDEAL_CALCULATION"
            or result.get("hardware_job_id") is not None
            or result.get("request_sha256") != digest(validate(req)[1])):
        raise ValueError("calculator did not produce complete native evidence")
    row, = result["answers"]
    if row.get("id") != "return" or row.get("kind") != "expectation" or row.get("status") != "completed" or row.get("algebraically_exact") is not True:
        raise ValueError("native evidence not exact")
    exact = row["value"]["exact"]
    coeff = exact["real_numerators"]
    if any(coeff[1:]):
        raise ValueError("expected a rational return")
    value = F(coeff[0] if coeff else 0, int(exact["denominator"]))
    if value != analytic(depth, model, n):
        raise ValueError("native result differs from independent Fourier reference")
    return (str(value), result["request_sha256"], result["circuit_sha256"], digest(exact))


def _hoeffding_ok(x, settings, alpha):
    # exp(x) >= (1+x/64)^64, so this comparison proves
    # 2*settings*exp(-x) <= alpha with exact rational arithmetic.
    return (1+x/64)**64 * alpha >= 2*settings


@lru_cache(maxsize=1024)
def sampling_radius(attempts, settings, alpha):
    """Grid-rounded safe two-sided/union radius; capped at deterministic 2."""
    scale = 10_000
    lo, hi = 0, 2*scale
    while hi-lo > 1:
        mid = (hi+lo)//2
        rad = F(mid, scale)
        if _hoeffding_ok(attempts*rad*rad/2, settings, alpha):
            hi = mid
        else:
            lo = mid
    return F(hi, scale)


@lru_cache(maxsize=1024)
def binomial_upper_cutoff(n, p, alpha):
    """Smallest k with P[Bin(n,p)>=k] <= alpha, or n+1 if none."""
    if not 0<=p<=1 or not 0<alpha<1:
        raise ValueError("invalid probability")
    if p==0:
        return 1
    if p==1:
        return n+1
    a,b=p.numerator,p.denominator;den=b**n
    w=a**n;tail=0;cutoff=n+1
    for k in range(n,-1,-1):
        tail+=w
        if tail*alpha.denominator<=den*alpha.numerator:
            cutoff=k
        else:
            break
        if k:
            num=w*k*(b-a);divisor=(n-k+1)*a
            w,rem=divmod(num,divisor)
            if rem:
                raise ArithmeticError("nonintegral binomial recurrence")
    return cutoff


def tail_cutoffs(attempts,settings,alpha,prediction,systematic):
    lo=max(F(-1),prediction-systematic);hi=min(F(1),prediction+systematic)
    return {"positive":binomial_upper_cutoff(attempts,(1+hi)/2,alpha/(2*settings)),
            "negative":binomial_upper_cutoff(attempts,(1-lo)/2,alpha/(2*settings))}


def make_plan(depth, mode="decision", attempts=512, alpha="1/100",
              step_error="0", readout_error="0", catalogue=MODELS):
    if type(depth) is not int or depth not in DEPTHS or mode not in ("decision", "rank"):
        raise ValueError("unsupported depth or mode")
    integer(attempts, 1, 10**9)
    a = rational(alpha, F(1, 10**9), F(1, 2))
    step = rational(step_error, F(0), F(2))
    readout = rational(readout_error, F(0), F(2))
    if not isinstance(catalogue, (tuple,list)) or len(catalogue) not in (2,3) or tuple(catalogue) not in (MODELS, MODELS[:2]):
        raise ValueError("use full catalogue or aligned/staggered pair")
    settings = [2*depth] if mode == "decision" else list(range(1,2*depth+1))
    # Exact count tails for small decision plans. Split alpha between the
    # displayed Hoeffding intervals and the exact decision so joint failure <= alpha.
    exact_rule=(mode=="decision" and attempts<=4096 and
                max(step.denominator.bit_length(),readout.denominator.bit_length())<=24)
    interval_alpha=a/2 if exact_rule else a
    decision_alpha=a/2 if exact_rule else a
    radius = sampling_radius(attempts,len(settings),interval_alpha)
    rows = []
    for n in settings:
        values = {}
        for model in catalogue:
            v, req, circ, ans = native_return(depth,model,n)
            values[model] = {"return":v, "request_sha256":req,
                             "circuit_sha256":circ, "answer_sha256":ans}
        systematic=min(F(2),n*step+readout)
        row={"return_index":n,"attempts":attempts,"systematic_error":str(systematic),
             "sampling_radius":str(radius),"predictions":values}
        if exact_rule:
            row["exact_exclusion_cutoffs"]={m:tail_cutoffs(attempts,len(settings),decision_alpha,
                                                    F(values[m]["return"]),systematic) for m in catalogue}
        rows.append(row)
    return {"schema":PLAN,"depth":depth,"mode":mode,"catalogue":list(catalogue),
            "attempts_per_setting":attempts,"alpha":str(a),"step_error":str(step),
            "readout_error":str(readout),"contract":list(CONTRACT),
            "decision_rule":"EXACT_ERASURE_AWARE_BINOMIAL" if exact_rule else "INTERVAL_COMPATIBILITY",
            "interval_alpha":str(interval_alpha),"decision_alpha":str(decision_alpha),
            "evidence_class":"LOCAL_IDEAL_CALCULATION","hardware_job_id":None,"settings":rows}


def validate_plan(plan):
    require_keys(plan,("schema","depth","mode","catalogue","attempts_per_setting","alpha",
                       "step_error","readout_error","contract","decision_rule","interval_alpha","decision_alpha",
                       "evidence_class","hardware_job_id","settings"))
    if plan["schema"] != PLAN:
        raise ValueError("unknown plan schema")
    rebuilt = make_plan(plan["depth"],plan["mode"],plan["attempts_per_setting"],plan["alpha"],
                        plan["step_error"],plan["readout_error"],plan["catalogue"])
    if canonical(plan) != canonical(rebuilt):
        raise ValueError("plan replay mismatch")
    return rebuilt


def positive_ldl(A):
    """Exact rational strict-PD check. A failed gate is inconclusive."""
    m=len(A);L=[[F(0) for _ in range(m)] for _ in range(m)];piv=[]
    for i in range(m):
        p=A[i][i]-sum(L[i][k]**2*piv[k] for k in range(i))
        if p<=0:
            return False
        piv.append(p);L[i][i]=1
        for j in range(i+1,m):
            L[j][i]=(A[j][i]-sum(L[j][k]*L[i][k]*piv[k] for k in range(i)))/p
    return True


def psd(A):
    """Exact Schur-complement PSD test (zero pivot must have zero row)."""
    M=[list(r) for r in A]
    while M:
        a=M[0][0];b=M[0][1:]
        if a<0 or (a==0 and any(b)):
            return False
        if a:
            M=[[M[i+1][j+1]-b[i]*b[j]/a for j in range(len(b))]
               for i in range(len(b))]
        else:
            M=[r[1:] for r in M[1:]]
    return True


def rank_gate(intervals):
    """Under a fixed coherent return, certify a lower bound, not full rank."""
    c=[(a+b)/2 for a,b in intervals];e=[(b-a)/2 for a,b in intervals]
    bound=1;checks=[];inconsistent=False
    for m in range(2,(len(c)+1)//2+1):
        A=[[(c[i+j]+c[abs(i-j)])/2 for j in range(m)] for i in range(m)]
        rho=max(sum((e[i+j]+e[abs(i-j)])/2 for j in range(m)) for i in range(m))
        passed=positive_ldl([[v-rho*(i==j) for j,v in enumerate(row)] for i,row in enumerate(A)])
        possible=psd([[v+rho*(i==j) for j,v in enumerate(row)] for i,row in enumerate(A)])
        if not possible:
            inconsistent=True
        if passed:
            bound=m
        checks.append({"size":m,"error_radius":str(rho),"strict_PD":passed,"upper_matrix_PSD":possible})
    return {"conditional_cosine_mode_lower_bound":None if inconsistent else bound,
            "status":"STATIONARY_RETURN_INCONSISTENT" if inconsistent else "CONDITIONAL_LOWER_BOUND","checks":checks,
            "scope":"effective spectral support under a fixed coherent return; not physical qubit count"}


def observe(plan, counts, *, origin="UNAUTHENTICATED_USER_SUPPLIED_COUNTS", artifact_sha256=None):
    plan=validate_plan(plan)
    require_keys(counts,("schema","plan_sha256","settings"))
    if counts["schema"]!=COUNTS or counts["plan_sha256"]!=digest(plan):
        raise ValueError("counts are not bound to this plan")
    if origin not in ("UNAUTHENTICATED_USER_SUPPLIED_COUNTS","SYNTHETIC_EXACT_COUNTS","SYNTHETIC_SEEDED_COUNTS"):
        raise ValueError("invalid evidence label")
    if artifact_sha256 is not None and (not isinstance(artifact_sha256,str) or len(artifact_sha256)!=64 or any(c not in '0123456789abcdef' for c in artifact_sha256)):
        raise ValueError("invalid raw count artifact digest")
    if not isinstance(counts["settings"],list) or len(counts["settings"])!=len(plan["settings"]):
        raise ValueError("all planned settings must be on record")
    surviving=list(plan["catalogue"]);records=[];intervals=[(F(1),F(1))]
    for setting,row in zip(plan["settings"],counts["settings"]):
        require_keys(row,("return_index","attempts","positive","negative","missing"))
        n=integer(row["return_index"],1,4*plan["depth"])
        if n!=setting["return_index"] or integer(row["attempts"],1,10**9)!=setting["attempts"]:
            raise ValueError("changed setting or attempt count")
        T=row["attempts"]
        plus,minus,missing=(integer(row[k],0,T) for k in ("positive","negative","missing"))
        if plus+minus+missing!=T:
            raise ValueError("attempt accounting failure")
        empirical=(F(plus-minus-missing,T),F(plus-minus+missing,T))
        accepted=plus+minus
        rad=F(setting["sampling_radius"])+F(setting["systematic_error"])
        lo=max(F(-1),empirical[0]-rad);hi=min(F(1),empirical[1]+rad)
        if lo>hi:
            raise ValueError("invalid return interval")
        if plan["decision_rule"]=="EXACT_ERASURE_AWARE_BINOMIAL":
            limits=setting["exact_exclusion_cutoffs"]
            surviving=[m for m in surviving if plus<limits[m]["positive"] and minus<limits[m]["negative"]]
        else:
            surviving=[m for m in surviving if lo<=F(setting["predictions"][m]["return"])<=hi]
        intervals.append((lo,hi))
        records.append({"return_index":n,"attempts":T,"accepted":accepted,"missing":missing,
                        "yield":str(F(accepted,T)),
                        "conditional_accepted_mean":str(F(plus-minus,accepted)) if accepted else None,
                        "empirical_completion_interval":[str(x) for x in empirical],
                        "target_return_interval":[str(lo),str(hi)],"surviving_models":list(surviving)})
    status=("MODEL_MISMATCH" if not surviving else
            "SINGLE_COMPATIBLE_DECLARED_MODEL" if len(surviving)==1 else "UNRESOLVED")
    rank=rank_gate(intervals) if plan["mode"]=="rank" else None
    # Rank gate can be conditional even for an outside-catalogue stationary operator;
    # a catalogue mismatch means the certificate makes no catalogue admission.
    if rank is not None:
        if rank["status"]=="STATIONARY_RETURN_INCONSISTENT":
            surviving=[];status="STATIONARY_RETURN_INCONSISTENT"
        rank["catalogue_status"]=status
    body={"schema":REPORT,"evidence_class":origin,"hardware_job_id":None,
          "plan":plan,"plan_sha256":digest(plan),"counts":counts,"counts_sha256":digest(counts),
          "raw_counts_sha256":artifact_sha256,"records":records,"status":status,
          "compatible_models":surviving,"rank_certificate":rank,
          "confidence_failure_bound_under_contract":plan["alpha"],
          "scope":"finite declared catalogue comparison and conditional spectral certificate, not authenticated hardware evidence"}
    return {**body,"report_sha256":digest(body)}


def verify(report, raw_counts=None):
    if not isinstance(report,dict) or report.get("schema")!=REPORT:
        raise ValueError("unknown report")
    if raw_counts is not None:
        if hashlib.sha256(raw_counts).hexdigest()!=report.get("raw_counts_sha256"):
            raise ValueError("raw count artifact mismatch")
        if canonical(loads(raw_counts.decode("utf-8")))!=canonical(report["counts"]):
            raise ValueError("raw counts differ from report")
    rebuilt=observe(report["plan"],report["counts"],origin=report["evidence_class"],
                     artifact_sha256=report.get("raw_counts_sha256"))
    if canonical(rebuilt)!=canonical(report):
        raise ValueError("report replay mismatch")
    return {"status":"REPLAY_MATCH","report_sha256":rebuilt["report_sha256"],
            "raw_counts_checked":raw_counts is not None,
            "scope":"replayed internal calculation, not source authentication"}


def synthetic_counts(plan, model, *, loss="none"):
    if model not in plan["catalogue"] or loss not in ("none","all","negative","high"):
        raise ValueError("invalid synthetic model/loss")
    rows=[]
    for setting in plan["settings"]:
        T=setting["attempts"]
        p=(1+F(setting["predictions"][model]["return"]))*T/2
        if p.denominator!=1:
            raise ValueError("ideal synthetic counts require exact integral counts")
        plus=int(p);minus=T-plus
        if loss=="all":
            plus=minus=0
        elif loss=="negative":
            minus=0
        elif loss=="high":
            plus//=20;minus//=20
        rows.append({"return_index":setting["return_index"],"attempts":T,
                     "positive":plus,"negative":minus,"missing":T-plus-minus})
    return {"schema":COUNTS,"plan_sha256":digest(plan),"settings":rows}


def demo(depth):
    plan=make_plan(depth)
    rankplan=make_plan(depth,mode="rank",attempts=100_000)
    cases={}
    for name,model,loss in (("aligned","aligned","none"),("staggered","staggered","none"),
                             ("strict_finer","strict_finer","none"),("all_missing","aligned","all"),
                             ("biased_loss","strict_finer","negative"),("high_loss","aligned","high")):
        rep=observe(plan,synthetic_counts(plan,model,loss=loss),origin="SYNTHETIC_EXACT_COUNTS")
        verify(rep);cases[name]={"status":rep["status"],"compatible":rep["compatible_models"],
                                  "record":rep["records"][0],"report_sha256":rep["report_sha256"]}
    pair=make_plan(depth,catalogue=MODELS[:2])
    for model in ("aligned","staggered"):
        rep=observe(pair,synthetic_counts(pair,model,loss="high"),origin="SYNTHETIC_EXACT_COUNTS")
        verify(rep);cases["pair_high_loss_"+model]={"status":rep["status"],"compatible":rep["compatible_models"],
                                                   "record":rep["records"][0],"report_sha256":rep["report_sha256"]}
    for model in ("aligned","staggered"):
        rep=observe(rankplan,synthetic_counts(rankplan,model),origin="SYNTHETIC_EXACT_COUNTS")
        verify(rep);cases["rank_"+model]={"status":rep["status"],"rank":rep["rank_certificate"],
                                           "report_sha256":rep["report_sha256"]}
    return {"depth":depth,"evidence_class":"LOCAL_IDEAL_CALCULATION_AND_SYNTHETIC_COUNTS",
            "first_distinguishing_return":2*depth,"ideal_aligned_staggered_gap":"2","cases":cases}


def read_json(path):
    data=Path(path).read_bytes()
    return loads(data.decode("utf-8")),data


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest="cmd",required=True)
    p=subs.add_parser("demo");p.add_argument("--depth",type=int,default=4);p.add_argument("--out",type=Path)
    p=subs.add_parser("plan");p.add_argument("--depth",type=int,required=True)
    p.add_argument("--mode",choices=["decision","rank"],default="decision")
    p.add_argument("--attempts",type=int,default=512);p.add_argument("--alpha",default="1/100")
    p.add_argument("--step-error",default="0");p.add_argument("--readout-error",default="0")
    p.add_argument("--pair-only",action="store_true");p.add_argument("--out",type=Path,required=True)
    p=subs.add_parser("circuit");p.add_argument("--depth",type=int,required=True);p.add_argument("--model",choices=MODELS,required=True)
    p.add_argument("--return-index",type=int,required=True);p.add_argument("--out",type=Path,required=True)
    p=subs.add_parser("template");p.add_argument("plan");p.add_argument("--out",type=Path,required=True)
    p=subs.add_parser("observe");p.add_argument("plan");p.add_argument("counts");p.add_argument("--out",type=Path,required=True)
    p=subs.add_parser("verify");p.add_argument("report");p.add_argument("--raw-counts")
    args=parser.parse_args(argv)
    if args.cmd=="demo":
        result=demo(args.depth)
    elif args.cmd=="plan":
        result=make_plan(args.depth,args.mode,args.attempts,args.alpha,args.step_error,args.readout_error,
                         MODELS[:2] if args.pair_only else MODELS)
    elif args.cmd=="circuit":
        result=request(args.depth,args.model,args.return_index)
    elif args.cmd=="template":
        plan,_=read_json(args.plan);plan=validate_plan(plan)
        result={"schema":COUNTS,"plan_sha256":digest(plan),"settings":[
            {"return_index":s["return_index"],"attempts":s["attempts"],
             "positive":None,"negative":None,"missing":None} for s in plan["settings"]]}
    elif args.cmd=="observe":
        plan,_=read_json(args.plan);counts,raw=read_json(args.counts)
        result=observe(plan,counts,artifact_sha256=hashlib.sha256(raw).hexdigest())
    else:
        report,_=read_json(args.report)
        result=verify(report,Path(args.raw_counts).read_bytes() if args.raw_counts else None)
    out=json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n"
    if getattr(args,"out",None):
        with args.out.open("x",encoding="utf-8") as f:
            f.write(out)
    print(out,end="")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
