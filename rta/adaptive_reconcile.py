"""Staged local reconciliation transcript using existing nested Laurent packets.

This is an offline application-byte model, not a SETU transport or security
protocol. Caller MUST supply an independently trusted digest.
"""
from hashlib import sha256
from struct import Struct
from . import lambda_reconcile as ltr

META=Struct(">4sHH")
FRAME=Struct(">BB")
ACK=b"\x00"
FULL_REQUEST=b"\xff"
FALLBACK=FRAME.pack(0,0)


def schedule(k):
    result=[]; n=1
    while n<k:
        result.append(n); n*=2
    return result+[k]


def simulate(target,cache,k,expected_digest,depths=None):
    """Return exact recovered bytes, or refuse; report serialized bytes both ways."""
    ltr.require(type(target) is bytes and type(cache) is bytes,"byte inputs required")
    ltr.require(type(expected_digest) is bytes and len(expected_digest)==32,
                "independently trusted digest required")
    full=ltr.pack(target,k)
    n,_,digest,_=ltr.parse(full)
    ltr.require(digest==expected_digest,"trusted target digest mismatch")
    if depths is None:
        depths=schedule(k)
    ltr.require(depths and list(depths)==sorted(set(depths)) and depths[-1]==k and
                all(type(d) is int and 1<=d<=k for d in depths),"invalid stage schedule")
    # Header fixes length, total depth and digest once, before receiver requests.
    meta=META.pack(b"LTA1",n,k)+digest
    sender_bytes=len(meta); receiver_bytes=0
    frames=[]; stored=b""; prev=0; attempts=0
    if len(cache)==n and sha256(cache).digest()==expected_digest:
        receiver_bytes+=len(ACK)
        return cache,{"sender_bytes":sender_bytes,"receiver_bytes":receiver_bytes,
                      "total_bytes":sender_bytes+receiver_bytes,"attempts":0,
                      "depth":0,"fallback":False,"frames":frames}
    if len(cache)==n:
        for depth in depths:
            # One-byte request carries next depth; reply has explicit start/end.
            req=bytes([depth]); receiver_bytes+=len(req)
            delta=full[META.size+ltr.DIGEST+4*prev:META.size+ltr.DIGEST+4*depth]
            frame=FRAME.pack(prev,depth)+delta
            sender_bytes+=len(frame); attempts+=1
            start,end=FRAME.unpack_from(frame)
            ltr.require(start==prev and end==depth and len(frame)==FRAME.size+4*(end-start),
                        "invalid incremental frame")
            stored+=frame[FRAME.size:]
            reconstructed=ltr.HEADER.pack(ltr.MAGIC,n,depth)+digest+stored
            frames.append({"start":start,"end":end,"bytes":len(frame)})
            prev=depth
            try:
                recovered,_=ltr.repair(reconstructed,cache,expected_digest)
            except ValueError:
                continue
            receiver_bytes+=len(ACK)
            return recovered,{"sender_bytes":sender_bytes,"receiver_bytes":receiver_bytes,
                             "total_bytes":sender_bytes+receiver_bytes,"attempts":attempts,
                             "depth":depth,"fallback":False,"frames":frames}
    # Failed sparse repair or length mismatch; complete literal fallback.
    receiver_bytes+=len(FULL_REQUEST)
    frame=FALLBACK+target
    sender_bytes+=len(frame)
    recovered=frame[FRAME.size:]
    ltr.require(len(recovered)==n and sha256(recovered).digest()==expected_digest,
                "full fallback target mismatch")
    receiver_bytes+=len(ACK)
    return recovered,{"sender_bytes":sender_bytes,"receiver_bytes":receiver_bytes,
                     "total_bytes":sender_bytes+receiver_bytes,"attempts":attempts,
                     "depth":prev,"fallback":True,"frames":frames}


def fixed(target,cache,k,expected_digest):
    """Matched fixed-depth existing LTR1 packet, including ACK/fallback bytes."""
    packet=ltr.pack(target,k)
    sender_bytes=len(packet); receiver_bytes=0; fallback=False
    try:
        recovered,_=ltr.repair(packet,cache,expected_digest)
    except ValueError:
        fallback=True
        receiver_bytes+=len(FULL_REQUEST)
        sender_bytes+=FRAME.size+len(target)
        recovered=target
        ltr.require(sha256(recovered).digest()==expected_digest,"trusted digest mismatch")
    receiver_bytes+=len(ACK)
    return recovered,{"total_bytes":sender_bytes+receiver_bytes,"fallback":fallback}
