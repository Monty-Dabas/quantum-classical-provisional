"""Recognition Quantum Internet. Exact routing and distributed gate simulator.

No device access. See RQI.md for the conditional channel and pilot contract.
"""
import argparse
from fractions import Fraction as F
from itertools import product
import json
from math import prod
from pathlib import Path
from random import Random
import re

from .dynamic import DynamicCircuit, expectation

HERE = Path(__file__).parent
NETWORK = HERE / "rqi_network.json"
PILOTS = HERE / "rqi_pilots.json"
CERTIFICATE = HERE / "rqi_certificate.json"
PAULI = "IXZY"  # low bit X, high bit Z. Overall phase is ignored.
TASKS = ("bell", "teleport", "remote_cnot", "z_truth", "x_truth")


def require(test, message):
    if not test:
        raise ValueError(message)


def _unique(pairs):
    d = dict(pairs)
    require(len(d) == len(pairs), "duplicate object key")
    return d


def _reject(value):
    raise ValueError(f"no floats or nonfinite tokens: {value}")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"), object_pairs_hook=_unique,
                      parse_float=_reject, parse_constant=_reject)


def encode(value):
    return json.dumps(value, sort_keys=True, indent=2,
                      default=lambda q: str(q) if isinstance(q, F) else _reject(q)) + "\n"


def prob(v):
    require(type(v) in (int, str), "rational required")
    f = F(v)
    require(0 <= f <= 1 and str(f) == str(v) and f.denominator <= 10**9,
            "expected reduced probability with denominator at most 10^9")
    return f


def count(x, low, high):
    require(type(x) is int and low <= x <= high, f"expected integer in {low}..{high}")
    return x


def node(x):
    require(type(x) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,32}", x), "bad node")
    return x


def layout(plan):
    """Public topology only. No noise law is used to select a pilot route."""
    keys = ("schema source target links max_hops swap_success min_process_fidelity "
            "pilot_attempts_per_route family_alpha service_slots")
    require(type(plan) is dict and set(plan) in (set(keys.split()), set(keys.split())|{"noise_groups"})
            and plan["schema"] == "rqi-network-1", "bad network fields")
    source, target = node(plan["source"]), node(plan["target"])
    require(source != target, "equal endpoints")
    hops = count(plan["max_hops"], 1, 8)
    count(plan["service_slots"], 1, 10**9)
    count(plan["pilot_attempts_per_route"], 1, 20000)
    require(0 < prob(plan["family_alpha"]) < 1 and
            F(1,2) < prob(plan["min_process_fidelity"]) < 1, "bad statistical contract")
    swap = prob(plan["swap_success"])
    links = plan["links"]
    require(type(links) is list and 1 <= len(links) <= 32, "bad links")
    adj, edge = {}, {}
    for i, row in enumerate(links):
        require(type(row) is list and len(row) == 3, "bad link")
        a, b, w = node(row[0]), node(row[1]), prob(row[2])
        require(a != b and (a,b) not in edge, "loop or duplicate directed link")
        edge[a,b] = (i,w)
        adj.setdefault(a, []).append(b)
    routes = {}

    def visit(path, ids, rate):
        last = path[-1]
        if last == target:
            require(len(routes) < 128, "too many paths")
            routes[">".join(path)] = (ids, rate*swap**(len(ids)-1))
        elif len(ids) < hops:
            for nxt in sorted(adj.get(last, [])):
                if nxt not in path:
                    i, p = edge[last,nxt]
                    visit(path+[nxt], ids+[i], rate*p)
    visit([source], [], F(1))
    require(routes, "no candidate path within resource cap")
    return routes


def noise(plan):
    """Independent groups of joint, per-attempt Pauli histories."""
    n = len(plan["links"])
    groups = plan.get("noise_groups")
    require(type(groups) is list and groups, "noise model required for simulation")
    used, laws = set(), []
    for group in groups:
        require(type(group) is list and len(group) == 2, "bad noise group")
        indices, events = group
        require(type(indices) is list and indices and type(events) is list and
                1 <= len(events) <= 4096, "invalid history list")
        for index in indices:
            count(index, 0, n-1)
            require(index not in used, "duplicate link in noise groups")
            used.add(index)
        law = {}
        for row in events:
            require(type(row) is list and len(row) == 2, "bad history")
            w, p = row
            require(type(w) is str and len(w) == len(indices) and set(w) <= set(PAULI)
                    and w not in law, "invalid or repeated Pauli word")
            law[w] = prob(p)
        require(sum(law.values()) == 1, "unnormalized history")
        laws.append((indices,law))
    require(len(used) == n, "each link requires a noise law")
    return laws


def channels(ids, laws):
    """Three recognition signs vs full conventional Bell populations and a lossy summary."""
    moments = [F(1)]*3
    full = marginal = [F(1), F(0), F(0), F(0)]

    def compose(p, q):
        return [sum(p[a]*q[a ^ b] for a in range(4)) for b in range(4)]

    for links, law in laws:
        use = [j for j, i in enumerate(links) if i in ids]
        if not use:
            continue
        local = [F(0)]*4
        single = [[F(0)]*4 for _ in use]
        signs = [F(0)]*3
        for word, weight in law.items():
            label = 0
            for j, pos in enumerate(use):
                v = PAULI.index(word[pos])
                single[j][v] += weight
                label ^= v
            local[label] += weight
            for i, flips in enumerate(("ZY", "XY", "XZ")):
                signs[i] += weight * (-1)**sum(word[j] in flips for j in use)
        moments = [u*v for u,v in zip(moments, signs)]
        full = compose(full, local)
        for p in single:
            marginal = compose(marginal, p)
    a,b,c = moments
    inferred = [(1+a+b+c)/4, (1+a-b-c)/4, (1-a+b-c)/4, (1-a-b+c)/4]
    require(inferred == full and sum(full) == 1 and min(full) >= 0, "channel mismatch")
    return {"recognition": inferred, "conventional_joint": full,
            "independent_links": marginal, "signs_XX_ZZ_minusYY": moments}


def score(p, task):
    require(task in TASKS, "unknown service")
    return p[0] + (p[2] if task == "z_truth" else p[1] if task == "x_truth" else 0)


def choose(rates, eligible):
    candidates = [k for k, rate in rates.items() if rate > 0 and k in eligible]
    return min(candidates, key=lambda k: (-rates[k], k)) if candidates else None


def simulate(plan):
    routes = layout(plan)
    laws = noise(plan)
    rates = {k: p for k, (_,p) in routes.items()}
    values = {k: channels(ids,laws) for k,(ids,_) in routes.items()}
    threshold = prob(plan["min_process_fidelity"])
    decisions = {}
    for task in TASKS:
        results = {}
        for method in ("recognition", "conventional_joint", "independent_links", "rate_only"):
            eligible = [k for k in routes if method == "rate_only"
                        or score(values[k][method],task) >= threshold]
            key = choose(rates,eligible)
            if key is None:
                results[method] = {"route": None}
                continue
            rate = rates[key]
            f = score(values[key]["conventional_joint"],task)
            results[method] = {"route": key, "conditional_score": f,
                               "threshold_met": f >= threshold, "herald_rate": rate,
                               "expected_heralds": rate*plan["service_slots"],
                               "qualifying_rate": rate if f >= threshold else F(0)}
        decisions[task] = results
    return {"rates": rates, "channels": values, "services": decisions}


def circuit(word, task="remote_cnot", *, swaps=True, feedback=True, extra_xx=False):
    """One heralded branch. Bell links are supplied resources, not free remote gates.

    Qubits 0,1 are data, 2,3 local references. Pairs start at 4.
    Measurements and classical feed-forward are evaluated by the native engine.
    """
    require(type(word) is str and 1 <= len(word) <= 8 and set(word) <= set(PAULI),
            "expected 1..8 Pauli labels")
    require(task in ("remote_cnot", "bell", "teleport"), "bad circuit task")
    c = DynamicCircuit(4+2*len(word), 2*len(word))
    for i, error in enumerate(word):
        l = 4 + 2*i
        c.add("h", l).add("cx", l, l+1)
        if error != "I":
            c.add(error.lower(), l+1)
        if i:
            k = 2*i-2
            c.add("cx", l-1, l).add("h", l-1).measure(l-1,k).measure(l,k+1)
            if swaps:
                c.add("x", l+1, condition={k+1:1}).add("z", l+1, condition={k:1})
    a, b, j = 4, 3+2*len(word), 2*len(word)-2
    if task == "bell":
        return c, (a,b)
    c.add("h",2).add("cx",2,0)
    if task == "teleport":
        c.add("cx",0,a).add("h",0).measure(0,j).measure(a,j+1)
        if feedback:
            c.add("x",b,condition={j+1:1}).add("z",b,condition={j:1})
        return c, (2,b)
    c.add("h",3).add("cx",3,1)
    c.add("cx",0,a).measure(a,j)
    if feedback:
        c.add("x",b,condition={j:1})
    c.add("cx",b,1).add("h",b).measure(b,j+1)
    if feedback:
        c.add("z",0,condition={j+1:1})
    if extra_xx:
        c.add("x",0).add("x",1)
    return c, (0,1,2,3)


def stabilizers(task):
    # Ordered as control, target, control reference, target reference.
    gens = ("XXXI", "ZZIZ", "ZIZI", "IXIX") if task == "remote_cnot" else ("XX","ZZ")
    tags = []
    for mask in range(1, 1 << len(gens)):
        sign_i = 0
        axes = ["I"]*len(gens[0])
        for i, term in enumerate(gens):
            if mask & (1 << i):
                for j, q in enumerate(term):
                    u = axes[j]
                    if "I" not in (u,q) and u != q:
                        sign_i += 1 if u+q in ("XY","YZ","ZX") else -1
                    axes[j] = PAULI[PAULI.index(u)^PAULI.index(q)]
        require(sign_i % 2 == 0, "noncommuting generators")
        tags.append(("-" if sign_i % 4 else "+") + "".join(axes))
    return tags


def witness(word, task="remote_cnot", **options):
    c, qubits = circuit(word, task, **options)
    profile = {}
    for tag in stabilizers(task):
        op = {i:p for i,p in zip(qubits,tag[1:]) if p != "I"}
        v = expectation(c, op).value
        require(v.coefficients[1:] == (0,0,0), "nonrational observable")
        profile[tag] = -v.a if tag[0] == "-" else v.a
    return {"fidelity": (1+sum(profile.values()))/(len(profile)+1),
            "signed_expectations": profile}


def certificate_circuits():
    """Cross-check every two-link Pauli word against full native channel witnesses."""
    profiles = {}
    for w in map("".join, product(PAULI, repeat=2)):
        expected = int(w[0] == w[1])
        for task in TASKS[:3]:
            r = witness(w, task)
            require(r["fidelity"] == expected, f"native mismatch on {task} {w}")
            if task == "remote_cnot":
                profiles[w] = "".join("+" if x == 1 else "-" for x in
                                      r["signed_expectations"].values())
    controls = {k: witness("II", **v)["fidelity"] for k,v in
                (("no_swap_feedforward", {"swaps":False}),
                 ("no_gate_feedforward", {"feedback":False}),
                 ("out_of_model_xx", {"extra_xx":True}))}
    require(all(v < 1 for v in controls.values()), "missed control")
    return {"exact_circuits": 48, "CNOT_generators_and_products": stabilizers("remote_cnot"),
            "profiles": profiles, "control_fidelities": controls}


def synthetic_pilots(plan, seed=20261227):
    """Simulate heralds and randomized tests. Only the generator sees the joint law."""
    rng = Random(seed)
    paths, groups = layout(plan), noise(plan)
    tags = stabilizers("remote_cnot")
    sign = [list(witness(w)["signed_expectations"].values()) for w in PAULI]

    def toss(p):
        return rng.randrange(p.denominator) < p.numerator

    rows = {}
    for path,(ids,_) in paths.items():
        counts = {tag:[0,0] for tag in tags}
        failed = 0
        for _ in range(plan["pilot_attempts_per_route"]):
            links = [toss(prob(plan["links"][i][2])) for i in ids]
            swaps = [toss(prob(plan["swap_success"])) for _ in ids[1:]]
            if not all(links+swaps):
                failed += 1
                continue
            label = 0
            for indices, law in groups:
                remain = F(1)
                for word, weight in law.items():
                    if toss(weight/remain):
                        for j,i in enumerate(indices):
                            if i in ids:
                                label ^= PAULI.index(word[j])
                        break
                    remain -= weight
            setting = rng.randrange(15)
            counts[tags[setting]][int(sign[label][setting] == -1)] += 1
        rows[path] = {"no_herald": failed, "pass_fail": counts}
    return {"schema":"rqi-pilots-1", "routes":rows}


def tail(n, k, p):
    """Exact binomial Pr[K >= k], most useful near the upper endpoint."""
    a, b = p.numerator, p.denominator
    require(0 < a < b and 0 <= k <= n, "invalid binomial parameters")
    term = total = a**n
    for i in range(n,k,-1):
        term = term*i*(b-a)//((n-i+1)*a)
        total += term
    return F(total,b**n)


def pilots(plan, record):
    """Decide using noisy pilot counts only. No link error prior or true rates."""
    routes = layout(plan)
    require(type(record) is dict and set(record) == {"schema","routes"} and
            record["schema"] == "rqi-pilots-1" and type(record["routes"]) is dict
            and set(record["routes"]) == set(routes), "incomplete pilot family")
    n = plan["pilot_attempts_per_route"]
    threshold = (7+8*prob(plan["min_process_fidelity"]))/15
    cutoff = prob(plan["family_alpha"])/len(routes)
    tags = stabilizers("remote_cnot")
    rates, reports, accepted = {}, {}, []
    for path,(ids, nominal) in routes.items():
        row = record["routes"][path]
        require(type(row) is dict and set(row) == {"no_herald","pass_fail"}, "bad row")
        hits = n-count(row["no_herald"],0,n)
        counts = row["pass_fail"]
        require(type(counts) is dict and set(counts) == set(tags), "incomplete settings")
        require(all(type(v) is list and len(v) == 2 for v in counts.values()), "bad counts")
        require(sum(count(k,0,n) for v in counts.values() for k in v) == hits,
                "pilot budget mismatch")
        require(not hits or nominal > 0, "herald on impossible path")
        ok = sum(v[0] for v in counts.values())
        # The extra above-null screen can only shrink the rejection region.
        pv = tail(hits,ok,threshold) if ok > hits*threshold else None
        if pv is not None and pv <= cutoff:
            accepted.append(path)
        rates[path] = F(hits,n)
        reports[path] = {"heralds":hits, "passes":ok, "rate":rates[path],
                         "eligible":path in accepted,
                         "p_upper_trillionths": None if pv is None else
                         -((-pv.numerator*10**12)//pv.denominator)}
    return {"routes":reports, "route":choose(rates,accepted),
            "evidence":"conditional on the declared sampling contract",
            "family_threshold":cutoff, "null_pass_probability":threshold,
            "attempts":len(routes)*n, "link_reservations":n*sum(len(r[0]) for r in routes.values()),
            "swap_reservations":n*sum(len(r[0])-1 for r in routes.values()),
            "reference_pairs":2*sum(r["heralds"] for r in reports.values())}


def certificate():
    from .rqi_star import star_check
    plan = read(NETWORK)
    record = read(PILOTS)
    require(encode(record) == encode(synthetic_pilots(plan)), "pilot fixture mismatch")
    output = simulate(plan)
    decision = pilots(plan,record)
    return {"schema":"rqi-certificate-1", "evidence":"synthetic only",
            "network":plan, "seed":20261227, "model":output, "pilot":decision,
            "native":certificate_circuits(), "star":star_check()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    run = sub.add_parser("simulate")
    run.add_argument("network", nargs="?", default=NETWORK)
    audit = sub.add_parser("pilots")
    audit.add_argument("network")
    audit.add_argument("counts")
    verify = sub.add_parser("witness")
    verify.add_argument("word")
    verify.add_argument("--task", choices=TASKS[:3], default="remote_cnot")
    args = parser.parse_args()
    try:
        if args.cmd == "check":
            result = certificate()
            require(encode(result) == encode(read(CERTIFICATE)), "certificate mismatch")
            result = {"status":"PASS", "evidence":result["evidence"],
                      "native":result["native"]["exact_circuits"],
                      "remote_cnot":result["model"]["services"]["remote_cnot"],
                      "pilot":result["pilot"], "star":result["star"]["session"]}
        elif args.cmd == "simulate":
            result = simulate(read(args.network))
        elif args.cmd == "pilots":
            result = pilots(read(args.network),read(args.counts))
        else:
            result = witness(args.word,args.task)
        print(encode(result),end="")
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError) as exc:
        parser.exit(2, f"FAIL: {exc}\n")


if __name__ == "__main__":
    main()
