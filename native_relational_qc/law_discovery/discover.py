"""Exact law extraction from ROML, independent of the source semantics."""
from fractions import Fraction
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
from .roml.LEARNER import learn_linear, eye, mm, rm, dot, words, operation_algebra

ROOT = Path(__file__).parent
PIN = {"roml/LEARNER.py":"64ce956b99705c90f1c81b5ba065dcf46f632e568227171db6532a09cb6e471e",
       "smrc/self_recognition.py":"8a0d0390eeeb489e50e6763a301a6e3a16c9ce676477c1b140338abe5663212b"}

def require(condition, msg):
    if not condition:
        raise RuntimeError(msg)

def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()

def show(w):
    return "".join(w) or "ε"

def exact_json(x):
    if isinstance(x, Fraction):
        return str(x)
    raise TypeError(type(x).__name__)

def encode(x):
    return json.dumps(x, default=exact_json, ensure_ascii=False, sort_keys=True, indent=2)+"\n"

def check_pins():
    for p,h in PIN.items():
        require(digest(ROOT/p)==h,"pinned ROML/SMRC dependency changed: "+p)

class SourceBank:
    def __init__(self, query):
        self.query=query
        self.data={}
    def __call__(self,w):
        w=tuple(w)
        if w not in self.data:
            v=self.query(w)
            require(type(v) in (int,Fraction),"require exact numeric report")
            self.data[w]=Fraction(v)
        return self.data[w]

def orbit(seed,alphabet,step,budget):
    """Breadth-first finite closure, canonical shortest words; no target laws."""
    seen={seed:()}; queue=[seed]; i=0
    while i<len(queue):
        s=queue[i];i+=1
        for a in alphabet:
            z=step(s,a)
            if z not in seen:
                require(len(queue)<budget,"finite closure budget exceeded; refuse law book")
                seen[z]=seen[s]+(a,); queue.append(z)
    return seen

class LawBook:
    def __init__(self, result, budget=4096):
        require(result["status"]=="EXACT_UNDER_RANK_CAP","unverified observation contract; refuse global laws")
        m=self.model=result["model"]
        self.P=result["P"];self.Q=result["Q"]
        self.ops=orbit(eye(m.dimension),m.alphabet,lambda s,a:mm(s,m.operations[a]),budget)
        self.states=orbit(m.alpha,m.alphabet,lambda s,a:rm(s,m.operations[a]),budget)
        self.rules=[]
        for M,u in self.ops.items():
            for a in m.alphabet:
                v=self.ops[mm(M,m.operations[a])]
                if u+(a,)!=v:
                    self.rules.append((u+(a,),v))
        self.algebra=operation_algebra(m)

    def relation(self,u,v,bank):
        """Maximal accessible guard and a minimal distinguishing suffix per failure."""
        m=self.model;u=tuple(u);v=tuple(v);U=m.operator(u);V=m.operator(v)
        yes=[];no=[]
        for x,p in self.states.items():
            if rm(x,U)==rm(x,V):
                yes.append(show(p))
            else:
                # A minimal observable model distinguishes unequal rows by depth r-1.
                q=next(q for q in words(m.alphabet,m.dimension-1)
                       if m.predict(p+u+q)!=m.predict(p+v+q))
                a,b=bank(p+u+q),bank(p+v+q)
                require(a==m.predict(p+u+q) and b==m.predict(p+v+q) and a!=b,
                        "source disagrees with counterexample")
                no.append({"access":show(p),"suffix":show(q),"reports":[a,b]})
        require((U==V)==(not no),"reachable span did not separate operators")
        return {"u":show(u),"v":show(v),"global":U==V,"guard":yes,"counterexamples":no}

    def certify(self,bank,depth):
        m=self.model; checks=0
        for u,v in self.rules:
            for p,q in product(self.P,self.Q):
                a,b=bank(p+u+q),bank(p+v+q)
                require(a==b==m.predict(p+u+q)==m.predict(p+v+q),"rule bank mismatch")
                checks+=1
        # Also compare the learner's predictions on a fixed finite replay horizon.
        horizon_checks=0
        for w in words(m.alphabet,depth):
            require(bank(w)==m.predict(w),"replay prediction mismatch")
            horizon_checks+=1
        return {"rule_context_checks":checks,"horizon":depth,"horizon_checks":horizon_checks}

    def all_pair_guards(self,bank):
        """Candidate-free catalogue: every unordered pair of distinct operators.

        Marked suffixes determine row equality; raw source validates each
        complete guard and its complement, not merely selected examples.
        """
        m=self.model
        items=list(self.ops.items()); histogram={}; examples={}; checks=0
        for i,(U,u) in enumerate(items):
            for V,v in items[i+1:]:
                guard=[]
                for x,p in self.states.items():
                    equal=rm(x,U)==rm(x,V)
                    observed=[]
                    for q in self.Q:
                        a,b=bank(p+u+q),bank(p+v+q)
                        require(a==m.predict(p+u+q) and b==m.predict(p+v+q),
                                "pair guard report mismatch")
                        observed.append(a==b);checks+=1
                    require(equal==all(observed),"inadequate marked observation basis")
                    if equal: guard.append(show(p))
                key=str(len(guard))
                histogram[key]=histogram.get(key,0)+1
                if key not in examples:
                    examples[key]={"u":show(u),"v":show(v),"guard":guard}
        return {"unordered_distinct_operator_pairs":len(items)*(len(items)-1)//2,
                "guard_size_histogram":histogram,"first_example_by_size":examples,
                "raw_context_checks":checks}

    def periods(self):
        """Discover least positive identity-return powers, or absence of one."""
        m=self.model;unit=eye(m.dimension); out={}
        for M,w in self.ops.items():
            power=unit
            for i in range(1,len(self.ops)+1):
                power=mm(power,M)
                if power==unit:
                    out[show(w)]=i;break
            else: out[show(w)]=None
        return out

    def packet(self):
        m=self.model
        return {"rank":m.dimension,"operator_monoid_size":len(self.ops),
                "reachable_residuals":len(self.states),"linear_algebra_dimension":len(self.algebra["basis"]),
                "access_words":[show(p) for p in self.states.values()],
                "normal_forms":[show(p) for p in self.ops.values()],
                "identity_return_periods":self.periods(),
                "complete_rewrites":[[show(u),show(v)] for u,v in self.rules],
                "linear_basis":[show(w) for w in self.algebra["basis"]],
                "linear_right_relations":[[show(w),c] for w,c in self.algebra["right_relations"]],
                "multiplication":self.algebra["multiplication"]}

def discover(alphabet, query, cap, depth):
    check_pins()
    bank=SourceBank(query)
    result=learn_linear(alphabet,bank,rank_cap=cap)
    training=len(bank.data)
    book=LawBook(result)
    packet=book.packet()
    packet.update({"training_queries":training,"test":book.certify(bank,depth),
                   "all_pair_guards":book.all_pair_guards(bank),
                   "hankel_prefixes":[show(p) for p in book.P],
                   "hankel_suffixes":[show(q) for q in book.Q],
                   "refinements":result["refinements"]})
    return book,bank,packet

def no_cap_control():
    # Identical finite horizon, opposite unknown continuation.
    constant=lambda w: 1
    delayed=lambda w: int(len(w)!=4)
    result=learn_linear(("a",),constant,horizon=3)
    other=learn_linear(("a",),delayed,horizon=3)
    require(result["bank"]==other["bank"] and constant(("a",)*4)!=delayed(("a",)*4),
            "delayed alternative not distinguished")
    require(result["status"]==other["status"]=="PROVISIONAL","unbounded fit promoted")
    try:
        LawBook(result)
    except RuntimeError:
        return {"status":result["status"],"global_law_book":"REFUSED",
                "late_alternative":[1,1,1,1,0],"same_through_depth":3}
    raise RuntimeError("provisional law book admitted")

def run_cli(build):
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write",action="store_true");group.add_argument("--check",action="store_true")
    args=parser.parse_args()
    content=encode(build())
    path=ROOT/"CERTIFICATE.json"
    if args.write:
        path.write_text(content,encoding="utf8")
    else:
        require(path.read_text(encoding="utf8")==content,"certificate differs")
    print("certificate "+("written" if args.write else "verified")+": "+digest(path))
