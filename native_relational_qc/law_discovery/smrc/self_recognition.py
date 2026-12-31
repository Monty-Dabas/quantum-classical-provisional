"""Exact finite SMRC recognizer. Inputs are declared mathematical source contracts."""
from fractions import Fraction as F
from itertools import combinations

def vec(row, n):
    row = tuple(F(x) for x in row)
    if len(row) != n:
        raise ValueError("row type mismatch")
    return row

def rref(rows, n):
    a = [list(vec(row,n)) for row in rows]
    pivots=[]
    i=0
    for j in range(n):
        k=next((k for k in range(i,len(a)) if a[k][j]),None)
        if k is None: continue
        a[i],a[k]=a[k],a[i]
        d=a[i][j]; a[i]=[v/d for v in a[i]]
        for k in range(len(a)):
            if k!=i and a[k][j]:
                d=a[k][j]; a[k]=[v-d*w for v,w in zip(a[k],a[i])]
        pivots.append(j); i+=1
        if i==len(a): break
    return tuple(tuple(row) for row in a[:i]),tuple(pivots)

def rank(rows,n):
    return len(rref(rows,n)[1])

def nullspace(rows,n):
    a,pivots=rref(rows,n)
    free=[i for i in range(n) if i not in pivots]
    out=[]
    for i in free:
        x=[F(0)]*n; x[i]=F(1)
        for row,j in zip(a,pivots): x[j]=-row[i]
        out.append(tuple(x))
    return tuple(out)

def dot(a,b):
    if len(a)!=len(b): raise ValueError("vector type mismatch")
    return sum((x*y for x,y in zip(a,b)),F(0))

def particular(rows, values,n):
    rows=tuple(vec(row,n) for row in rows)
    values=tuple(F(v) for v in values)
    if len(rows)!=len(values): raise ValueError("missing readout")
    aug,p=rref([row+(v,) for row,v in zip(rows,values)],n+1)
    if n in p: raise ValueError("inconsistent source record")
    x=[F(0)]*n
    for row,j in zip(aug,p): x[j]=row[-1]
    return tuple(x)

def blindness(B,T,n):
    B=tuple(vec(row,n) for row in B); T=tuple(vec(row,n) for row in T)
    missing=rank(B+T,n)-rank(B,n)
    witness=next((z for z in nullspace(B,n) if any(dot(t,z) for t in T)),None)
    if (missing==0)!=(witness is None):
        raise RuntimeError("blindness certificate inconsistency")
    return missing,witness

def audit(B, values, T,n):
    B=tuple(vec(row,n) for row in B); T=tuple(vec(row,n) for row in T)
    x=particular(B,values,n)
    missing,z=blindness(B,T,n)
    if z is None: return {"status":"resolved","missing":0,"target":tuple(dot(t,x) for t in T)}
    y=tuple(a+b for a,b in zip(x,z))
    return {"status":"unresolved","missing":missing,"witness":(x,y)}

def innovation(B,T,A,n):
    B=tuple(B); T=tuple(T); A=tuple(A)
    learned=blindness(B,T,n)[0]-blindness(B+A,T,n)[0]
    new=rank(B+A,n)-rank(B,n)
    return {"new":new,"learned":learned,"nuisance":new-learned}

def minimum_plan(B,T,catalogue,costs,n):
    B=tuple(B); T=tuple(T); catalogue=tuple(vec(row,n) for row in catalogue)
    costs=tuple(F(c) for c in costs)
    if len(costs)!=len(catalogue) or any(c<=0 for c in costs):
        raise ValueError("invalid declared costs")
    missing,z=blindness(B+catalogue,T,n)
    if missing: return {"status":"impossible","direction":z}
    best=None
    for k in range(len(catalogue)+1):
        for S in combinations(range(len(catalogue)),k):
            c=sum((costs[i] for i in S),F(0))
            candidate=(c,S)
            if best is not None and candidate>=best: continue
            if blindness(B+tuple(catalogue[i] for i in S),T,n)[0]==0:
                best=candidate
    if best is None: raise RuntimeError("inconsistent planner")
    return {"status":"plan","cost":best[0],"indices":best[1]}

def repair(B,values,T,catalogue,costs,n,query):
    """The only new information enters through query(index); retain previous bank."""
    B=tuple(B); values=tuple(values); T=tuple(T); catalogue=tuple(catalogue)
    before=audit(B,values,T,n)
    plan=minimum_plan(B,T,catalogue,costs,n)
    if plan["status"]=="impossible":
        x=particular(B,values,n)
        y=tuple(a+b for a,b in zip(x,plan["direction"]))
        return {"status":"impossible","witness":(x,y),"steps":(),"cost":F(0)}
    steps=[]
    for i in plan["indices"]:
        a=vec(catalogue[i],n)
        gain=innovation(B,T,(a,),n)
        v=F(query(i))
        B=B+(a,); values=values+(v,)
        state=audit(B,values,T,n)
        steps.append({"probe":i,"value":v,"gain":gain,"remaining":state["missing"]})
    final=audit(B,values,T,n)
    if final["status"]!="resolved":
        raise RuntimeError("failed repair")
    return {"status":"resolved","target":final["target"],"steps":tuple(steps),
            "cost":plan["cost"],"initial_missing":before["missing"]}

def tensor_rows(U,W):
    return tuple(tuple(F(a)*F(b) for a in u for b in w) for u in U for w in W)

def rectangle_change(U,W,U1,W1,m,n):
    U=tuple(U); W=tuple(W); U1=tuple(U1); W1=tuple(W1)
    R=tensor_rows(U,W); R1=tensor_rows(U1,W1)
    joint=rank(R+R1,m*n)
    combined=rank(tensor_rows(U+U1,W+W1),m*n)
    return {"forward":joint-rank(R,m*n),"reverse":joint-rank(R1,m*n),
            "joint":joint,"mixed":combined-joint}

def psd_recover(n,read,rank_bound=None):
    """Recover an admitted PSD matrix from exact coordinate oracle.

    The PSD promise is a source contract, NOT inferred from sparse queries.
    rank_bound is optional declared prior. Query counts use symmetric positions.
    """
    if n<1 or rank_bound is not None and not 0<=rank_bound<=n:
        raise ValueError("invalid Gram shape or rank cap")
    cache={}; pivots=[]; factors=[]; trace=[]
    def get(i,j):
        key=(min(i,j),max(i,j))
        if key not in cache: cache[key]=F(read(*key))
        return cache[key]
    diag=[get(i,i) for i in range(n)]
    def known(i,j):
        return sum((u[i]*u[j]/d for u,d in factors),F(0))
    while True:
        if any(d<0 for d in diag): raise ValueError("negative residual diagonal")
        positive=[i for i,d in enumerate(diag) if d>0]
        if not positive: break
        if rank_bound is not None and len(pivots)>=rank_bound:
            raise ValueError("observed residual contradicts rank cap")
        p=max(positive,key=lambda i:(diag[i],-i))
        d=diag[p]; u=[F(0)]*n; u[p]=d
        before=len(cache)
        for i in positive:
            if i!=p: u[i]=get(i,p)-known(i,p)
        factors.append((tuple(u),d)); pivots.append(p)
        diag=[v-w*w/d for v,w in zip(diag,u)]
        trace.append({"pivot":p,"new_queries":len(cache)-before,
                      "residual_support":sum(x>0 for x in diag)})
    G=tuple(tuple(known(i,j) for j in range(n)) for i in range(n))
    if any(G[i][j]!=v for (i,j),v in cache.items()):
        raise ValueError("cached record inconsistent with Gram completion")
    return {"matrix":G,"rank":len(pivots),"queries":len(cache),
            "queried":tuple(cache),"trace":tuple(trace)}
