"""Incremental exact Laurent moments for known fixed-position edits."""
from hashlib import sha256
from . import lambda_reconcile as ltr

class MomentState:
    def __init__(self,data,k):
        ltr.require(type(data) is bytes,"bytes required")
        ltr.validate(len(data),k)
        self._data=bytearray(data)
        self.k=k
        self._moments=list(ltr.moments(data,k))

    def replace(self,index,expected,new):
        ltr.require(type(index) is int and 0<=index<len(self._data),"index")
        ltr.require(type(expected) is int and type(new) is int and 0<=expected<=255 and 0<=new<=255,"byte")
        ltr.require(self._data[index]==expected,"stale preimage")
        delta=new-expected
        if not delta:return
        p=ltr.P;a=index+1;inv=pow(a,-1,p)
        pos=a;neg=inv
        self._moments[0]=(self._moments[0]+delta)%p
        for j in range(1,self.k+1):
            self._moments[2*j-1]=(self._moments[2*j-1]+delta*pos)%p
            if j<self.k:
                self._moments[2*j]=(self._moments[2*j]+delta*neg)%p
                neg=neg*inv%p
            pos=pos*a%p
        self._data[index]=new

    def packet(self,depth=None):
        if depth is None:depth=self.k
        ltr.require(type(depth) is int and 1<=depth<=self.k,"depth")
        # Full content hash remains necessary; this is not an incremental SHA.
        return ltr.HEADER.pack(ltr.MAGIC,len(self._data),depth)+sha256(self._data).digest()+b"".join(
            x.to_bytes(2,"big") for x in self._moments[:2*depth])
