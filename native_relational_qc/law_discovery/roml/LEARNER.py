"""Raw-trace recognition model learning. No hidden source matrix is read.

Exact arithmetic on the existing SMRC field adapter. A rank/state cap is a
declared external contract, never a conclusion of observing a finite plateau.
"""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"smrc"))
from self_recognition import rank, rref, dot

def tokens(alphabet):
    a=tuple(alphabet)
    if len(set(a))!=len(a) or any(not isinstance(x,str) or not x for x in a):
        raise ValueError("require distinct nonempty raw token labels")
    return a

def words(alphabet, maxlen):
    for n in range(maxlen+1):
        yield from product(alphabet,repeat=n)

def eye(n):
    return tuple(tuple(F(int(i==j)) for j in range(n)) for i in range(n))

def tr(A): return tuple(zip(*A))
def mm(A,B): return tuple(tuple(dot(a,b) for b in tr(B)) for a in A)
def rm(x,A): return tuple(dot(x,c) for c in tr(A))
def flat(A): return tuple(t for row in A for t in row)

def inverse(A):
    n=len(A)
    reduced,pivots=rref(tuple(a+b for a,b in zip(A,eye(n))),2*n)
    if pivots!=tuple(range(n)): raise ValueError("singular marked Hankel basis")
    return tuple(row[n:] for row in reduced)

class Bank:
    """Cache only actual requested source words; no oracle introspection."""
    def __init__(self,alphabet,query,scalar=True):
        self.alphabet=tokens(alphabet); self.query=query; self.scalar=scalar; self.data={}
    def __call__(self,w):
        w=tuple(w)
        if any(a not in self.alphabet for a in w): raise ValueError("undeclared raw token")
        if w not in self.data:
            z=self.query(w)
            self.data[w]=F(z) if self.scalar else z
        return self.data[w]

class LinearModel:
    def __init__(self,alphabet,alpha,operations,beta):
        self.alphabet=alphabet; self.alpha=alpha; self.operations=operations; self.beta=beta
        self.dimension=len(alpha)
    def state(self,w):
        x=self.alpha
        for a in w:
            if a not in self.operations: raise ValueError("unlearned raw token")
            x=rm(x,self.operations[a])
        return x
    def predict(self,w): return dot(self.state(w),self.beta)
    def operator(self,w):
        x=eye(self.dimension)
        for a in w:
            if a not in self.operations: raise ValueError("unlearned raw token")
            x=mm(x,self.operations[a])
        return x

def block(bank,P,Q):
    return tuple(tuple(bank(p+q) for q in Q) for p in P)

def model_from_minor(bank,P,Q):
    r=len(P)
    if len(Q)!=r: raise ValueError("basis shape")
    if not r: return LinearModel(bank.alphabet,(),{a:() for a in bank.alphabet},())
    B=block(bank,P,Q); inv=inverse(B)
    alpha=tuple(bank(q) for q in Q)
    beta=tuple(dot(row,tuple(bank(p) for p in P)) for row in inv)
    operations={a:mm(inv,block(bank,tuple(p+(a,) for p in P),Q)) for a in bank.alphabet}
    return LinearModel(bank.alphabet,alpha,operations,beta)

def refine(bank,P,Q,model,w):
    """A counterexample yields a rank-(r+1) Hankel minor, with no guessed operation."""
    if model.predict(w)==bank(w): raise ValueError("not a counterexample")
    if not P:
        return (w,),((),),bank(w)
    for i,a in enumerate(w):
        u=w[:i]
        present=tuple(bank(u+s) for s in Q)
        predicted=rm(present,model.operations[a])
        for j,s in enumerate(Q):
            delta=bank(u+(a,)+s)-predicted[j]
            if delta:
                return P+(u,),Q+((a,)+s,),delta
    present=tuple(bank(w+s) for s in Q)
    delta=bank(w)-dot(present,model.beta)
    if not delta: raise RuntimeError("counterexample did not yield a Schur defect")
    return P+(w,),Q+((),),delta

def learn_linear(alphabet,query,rank_cap=None,horizon=None,prior=None,basis=None):
    """Learn unknown operations from word queries.

    If rank_cap is None, finite horizon is required. Result is provisional
    even if every tested word agrees; cached mismatches are reported.
    With a verified rank cap the exactness theorem is conditional on that cap.
    Optional prior/basis must be actual retained records from the same verified
    repeatable source; they may come from a smaller token manifest.
    """
    if rank_cap is not None and (type(rank_cap)!=int or rank_cap<0):
        raise ValueError("invalid rank cap")
    if rank_cap is None and (type(horizon)!=int or horizon<0):
        raise ValueError("supply finite test horizon or verified rank cap")
    bank=Bank(alphabet,query)
    if prior is not None:
        for w,v in prior.items():
            w=tuple(w)
            if any(a not in bank.alphabet for a in w): raise ValueError("prior record outside enlarged manifest")
            bank.data[w]=F(v)
    bank(())
    P,Q=((),()) if basis is None else (tuple(tuple(w) for w in basis[0]),tuple(tuple(w) for w in basis[1]))
    if len(P)!=len(Q) or rank_cap is not None and len(P)>rank_cap:
        raise ValueError("incompatible retained Hankel basis")
    if rank(block(bank,P,Q),len(P))!=len(P): raise ValueError("singular retained Hankel basis")
    trace=[]
    while True:
        m=model_from_minor(bank,P,Q); r=m.dimension
        # Saturated *promised* rank means the observed minor spans the true Hankel.
        if rank_cap is not None and r==rank_cap:
            if any(m.predict(w)!=v for w,v in bank.data.items()):
                raise ValueError("record contradicts declared rank cap")
            return {"status":"EXACT_UNDER_RANK_CAP","model":m,"P":P,"Q":Q,
                    "refinements":tuple(trace),"bank":bank.data,"test_limit":None}
        limit=rank_cap+r-1 if rank_cap is not None else horizon
        mismatch=None
        # In the promised case also check already acquired longer probes.
        if rank_cap is not None:
            mismatch=next((w for w,v in bank.data.items() if m.predict(w)!=v),None)
        if mismatch is None:
            mismatch=next((w for w in words(bank.alphabet,limit) if m.predict(w)!=bank(w)),None)
        if mismatch is None:
            contradiction=next((w for w,v in bank.data.items() if m.predict(w)!=v),None)
            if rank_cap is not None and contradiction is not None:
                raise ValueError("record contradicts certified horizon")
            status=("EXACT_UNDER_RANK_CAP" if rank_cap is not None else
                    "PROVISIONAL" if contradiction is None else "UNRESOLVED_ACQUIRED_MISMATCH")
            return {"status":status,"model":m,"P":P,"Q":Q,"refinements":tuple(trace),
                    "bank":bank.data,"test_limit":limit,"acquired_mismatch":contradiction}
        P,Q,delta=refine(bank,P,Q,m,mismatch)
        if rank(block(bank,P,Q),len(P))!=len(P):
            raise RuntimeError("invalid independent innovation")
        trace.append({"counterexample":mismatch,"prefix":P[-1],"suffix":Q[-1],
                      "schur":delta,"new_rank":len(P)})
        if rank_cap is not None and len(P)>rank_cap:
            raise ValueError("observations exceed declared rank cap")

def operation_algebra(model):
    """Discover a complete finite multiplication/linear relation presentation."""
    r=model.dimension
    if not r:
        return {"basis":(),"operators":(),"right_relations":(((),()),),"multiplication":(),"unit_zero":True}
    B=[eye(r)]; W=[()]; j=0
    while j<len(B):
        for a in model.alphabet:
            candidate=mm(B[j],model.operations[a])
            if rank(tuple(flat(M) for M in B)+(flat(candidate),),r*r)>len(B):
                B.append(candidate);W.append(W[j]+(a,))
        j+=1
    D=tuple(flat(A) for A in B)
    _,pivots=rref(D,r*r)
    minor=tuple(tuple(row[j] for j in pivots) for row in D)
    inv=inverse(minor)
    def coeff(A):
        v=flat(A); c=rm(tuple(v[j] for j in pivots),inv)
        if any(dot(row,c)!=value for row,value in zip(tr(D),v)):
            raise RuntimeError("operation not in discovered algebra")
        return c
    relations=tuple((w+(a,),coeff(mm(M,model.operations[a])))
                    for w,M in zip(W,B) for a in model.alphabet)
    table=tuple(tuple(coeff(mm(A,C)) for C in B) for A in B)
    return {"basis":tuple(W),"operators":tuple(B),"right_relations":relations,
            "multiplication":table,"unit_zero":False}

def learn_guarded(alphabet,query,state_cap,refusal=None):
    """Unknown deterministic guarded transducer from raw exact reports.

    state_cap includes all reachable states, including refusal sink if used.
    None means refusal semantics are not declared, not an inferred absence.
    """
    if type(state_cap)!=int or state_cap<1: raise ValueError("invalid state cap")
    bank=Bank(alphabet,query,scalar=False)
    P=tuple(words(bank.alphabet,state_cap-1));Q=P
    def signature(w): return tuple(bank(w+s) for s in Q)
    index={}; representatives=[]
    for p in P:
        s=signature(p)
        if s not in index:
            index[s]=len(representatives);representatives.append(p)
    if len(representatives)>state_cap: raise ValueError("state cap contradicted")
    out=tuple(bank(p) for p in representatives); transitions=[]
    for p in representatives:
        row=[]
        for a in bank.alphabet:
            s=signature(p+(a,))
            if s not in index: raise ValueError("unclosed state bank; cap or protocol failed")
            row.append(index[s])
        transitions.append(tuple(row))
    if refusal is not None:
        for i,o in enumerate(out):
            if o==refusal and any(out[j]!=refusal for j in transitions[i]):
                raise ValueError("nonabsorbing refusal contradicts declared protocol")
    model={"alphabet":bank.alphabet,"initial":index[signature(())],"outputs":out,
           "transitions":tuple(transitions),"representatives":tuple(representatives)}
    if any(predict_guarded(model,w)!=v for w,v in bank.data.items()):
        raise ValueError("acquired record contradicts learned guarded model")
    return {"status":"EXACT_UNDER_STATE_CAP","model":model,"bank":bank.data}

def predict_guarded(model,w):
    state=model["initial"]
    for a in w: state=model["transitions"][state][model["alphabet"].index(a)]
    return model["outputs"][state]
