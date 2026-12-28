"""Deterministic exact replay; no external services and no target-dependent sender priors."""
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
from random import Random
from struct import pack as binary_pack
from statistics import mean
import argparse
import json
import zlib
try:
    from .lambda_reconcile import P, HEADER, DIGEST, pack, parse, repair, moments, prefix_packet
except ImportError:
    from lambda_reconcile import P, HEADER, DIGEST, pack, parse, repair, moments, prefix_packet

HERE=Path(__file__).resolve().parent
FROZEN_CODEC_SHA = "52c4906762c33b0e66ffe0f235c9f60c1df0a812998b5c3935569433595b2d47"
def check(ok):
    if not ok:
        raise AssertionError("Certificate control failed")


def refused(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("Expected refusal")


def corrupt(target, count, rng):
    cache=bytearray(target)
    indices=sorted(rng.sample(range(len(target)),count))
    for i in indices:
        cache[i]=(cache[i]+rng.randrange(1,256)) % 256
    return bytes(cache),tuple(indices)


def oracle_sizes(cache,target):
    # Matched binary accounting: common 8-byte header + 32-byte target digest.
    # Prior-dependent alternatives also carry the 32-byte exact prior digest.
    common=HEADER.size+DIGEST
    n=len(target)
    changed=[i for i,(a,b) in enumerate(zip(cache,target)) if a!=b]
    sparse=b"".join(binary_pack(">HB",i,target[i]) for i in changed)
    restored=bytearray(cache)
    for j in range(0,len(sparse),3):
        restored[int.from_bytes(sparse[j:j+2],"big")]=sparse[j+2]
    check(bytes(restored)==target)
    if changed:
        l=changed[0]; r=n-1-changed[-1]
    else:
        l=n;r=0
    middle=target[l:n-r]
    check(cache[:l]+middle+cache[n-r:]==target)
    co=zlib.compressobj(9,zdict=cache)
    dictionary=co.compress(target)+co.flush()
    de=zlib.decompressobj(zdict=cache)
    check(de.decompress(dictionary)+de.flush()==target)
    return {"literal":common+n,"zlib":common+len(zlib.compress(target,9)),
            "oracle_span":common+DIGEST+4+len(middle),
            "oracle_sparse":common+DIGEST+len(sparse),
            "oracle_dictionary":common+DIGEST+len(dictionary)}


def case(label,target,budget,counts,seed):
    rng=Random(seed)
    packet=pack(target,budget)  # computed ONCE, before generating the receiver caches
    trusted=sha256(target).digest()
    records=[]
    for count in counts:
        cache,positions=corrupt(target,count,rng)
        recovered,actual=repair(packet,cache,trusted)
        check(recovered==target and actual==positions)
        sizes=oracle_sizes(cache,target)
        records.append({"changed_bytes":count,"recovered_bytes":len(recovered),
                        "sender_packet_bytes":len(packet),
                        "baselines":sizes})
    # Compare exact full packet lengths; target hash included in all methods.
    return {"label":label,"target_bytes":len(target),"target_sha256":trusted.hex(),
            "budget":budget,"receivers":len(records),
            "same_packet_for_all":True,"packet_bytes":len(packet),
            "recovered":len(records),
            "sender_packet_sha256":sha256(packet).hexdigest(),
            "ordinary_full_bytes_with_header_and_digest":HEADER.size+DIGEST+len(target),
            "compressed_full_bytes_with_header_and_digest":HEADER.size+DIGEST+len(zlib.compress(target,9)),
            "records":records,
            "total_unicast_bytes":len(packet)*len(records),
            "total_full_unicast_bytes":sum(r["baselines"]["literal"] for r in records),
            "total_zlib_unicast_bytes":sum(r["baselines"]["zlib"] for r in records),
            "total_best_oracle_unicast_bytes":sum(min(r["baselines"].values()) for r in records),
            "conventional_two_k_syndrome_bytes":4*budget+HEADER.size+DIGEST}


def run(fixture):
    from math import isqrt
    check(all(P % d for d in range(2,isqrt(P)+1)))
    # Verify actual checked-in RTA codec bytes, not a synthetic text corpus.
    actual=fixture.read_bytes()
    check(sha256(actual).hexdigest()==FROZEN_CODEC_SHA)
    t=Random(20261229).randbytes(32000)
    counts=[0,1,2,3,4,5,6,7,8,9,10,11,12,13,15,16]
    cases=[case("actual RTA codec source; synthetic cache errors",actual,16,counts,19),
           case("seeded high-entropy block; synthetic cache errors",t,16,counts,29)]
    exhaustive=0
    target=bytes([128]*8)
    p=pack(target,2)
    for k in range(3):
        for pos in combinations(range(8),k):
            for signs in product((-3,3),repeat=k):
                cache=bytearray(target)
                for i,d in zip(pos,signs):cache[i]+=d
                data,got=repair(p,bytes(cache))
                check(data==target and got==pos)
                exhaustive+=1

    rng=Random(387)
    randomized=0
    for k in [1,2,4,8,16,32,64]:
        n=max(128,2*k)
        for count in [0,1,k//2,k]:
            target=rng.randbytes(n)
            cache,positions=corrupt(target,count,rng)
            check(repair(pack(target,k),cache)==(target,positions))
            randomized+=1
    # Maximum declared position and wraparound differences.
    target=bytes(MAX_N:=P-1)
    cache=bytearray(target); cache[-1]=255
    check(repair(pack(target,1),bytes(cache))==(target,(MAX_N-1,)))
    randomized+=1

    # Same signed sum; higher reciprocal reading sees the otherwise blind change.
    a=bytes([100,100,100,100])
    b=bytes([99,101,100,100])
    check(sum(a)==sum(b) and repair(pack(a,2),b)==(a,(0,1)))

    # Deterministic 3-error collision for the two syndrome readings. The digest
    # prevents accepting a zero syndrome as a proof of byte equality.
    a=bytes([100,100,100,100])
    b=bytes([99,102,99,100])
    check(moments(a,1)==moments(b,1))
    refused(lambda:repair(pack(a,1),b))
    reject=1
    small=rng.randbytes(512)
    p=pack(small,4)
    for count in [5,6,9,16,64,128]:
        cache,_=corrupt(small,count,rng)
        refused(lambda c=cache:repair(p,c))
        reject+=1
    for bad in [p[:-1],p+b"\x00",b"NOPE"+p[4:],
                p[:HEADER.size+DIGEST]+b"\xff\xff"+p[HEADER.size+DIGEST+2:]]:
        refused(lambda b=bad:repair(b,small)); reject+=1
    bad_digest=p[:HEADER.size]+bytes([p[HEADER.size]^1])+p[HEADER.size+1:]
    refused(lambda:repair(bad_digest,small));reject+=1
    refused(lambda:repair(p,small[:-1]));reject+=1
    refused(lambda:repair(p,small,bytes(32)));reject+=1

    prefix_controls=0
    target=rng.randbytes(1024)
    complete=pack(target,16)
    for k in [1,2,4,8,16]:
        p=prefix_packet(complete,k)
        check(p==pack(target,k))
        cache,positions=corrupt(target,k,rng)
        check(repair(p,cache)==(target,positions))
        prefix_controls+=1

    # Sharp linear measurement lower bound over arbitrary FIELD symbols,
    # not restricted 8-bit values. For 2k distinct locators, the Lagrange
    # leading coefficients give a vector invisible to the first 2k-1 rows.
    lower_bound_controls=0
    for k in [1,2,4,8,16,32,64]:
        points=list(range(1,2*k+1))
        from math import prod
        weights=[pow(prod((a-b)%P for b in points if a!=b)%P,-1,P) for a in points]
        check(all(sum(w*pow(a,j,P) for a,w in zip(points,weights))%P==0
                  for j in range(2*k-1)))
        check(sum(w*pow(a,2*k-1,P) for a,w in zip(points,weights))%P==1)
        lower_bound_controls+=1
    return {"status":"PASS_EXACT_LAMBDA_RETURN_RECONCILIATION",
            "zlib_runtime":zlib.ZLIB_RUNTIME_VERSION,"field":P,"field_primality_trial_division":True,"decoder":"exact Hankel rank and Vandermonde solve","cases":cases,"exhaustive_small_controls":exhaustive,
            "seeded_random_controls":randomized,"signed_sum_blind_control":1,
            "rejection_controls":reject,"nested_prefix_controls":prefix_controls,
            "linear_rank_lower_bound_controls":lower_bound_controls,
            "scope":"Classical byte-cache repair, controlled errors; no network, hardware, sender authentication or AI truth guarantee. Conventional sparse-error syndrome equals the measurement budget."}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--fixture",type=Path,default=HERE/"lambda_reconcile_fixture.txt")
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument("--write",type=Path)
    group.add_argument("--check",type=Path)
    a=p.parse_args()
    result=run(a.fixture)
    encoded=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.write:
        a.write.write_text(encoded)
    else:
        archived=json.loads(a.check.read_text())
        if archived["zlib_runtime"]==result["zlib_runtime"]:
            check(a.check.read_text()==encoded)
        else:
            # Compression output is implementation-dependent. Core exact
            # recovery, packet bytes and non-zlib comparisons must still match.
            def core(d):
                d=json.loads(json.dumps(d))
                d.pop("zlib_runtime")
                for c in d["cases"]:
                    for key in ("compressed_full_bytes_with_header_and_digest",
                                "total_zlib_unicast_bytes","total_best_oracle_unicast_bytes"):
                        c.pop(key)
                    for row in c["records"]:
                        row["baselines"].pop("zlib")
                        row["baselines"].pop("oracle_dictionary")
                return d
            check(core(archived)==core(result))
            print("Different zlib runtime; core exact replay matched, compression sizes freshly measured.")
    print(result["status"])
    for c in result["cases"]:
        print(c["label"],c["packet_bytes"],"bytes for",c["receivers"],"receivers;",
              c["recovered"],"recovered; full",c["ordinary_full_bytes_with_header_and_digest"],
              "zip",c["compressed_full_bytes_with_header_and_digest"])
    print({k:v for k,v in result.items() if k.endswith("controls")})


if __name__=="__main__":
    main()
