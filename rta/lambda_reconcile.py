"""Balanced Laurent-return packet for known-length sparse cache reconciliation.

Classical finite-field syndrome decoding, independently usable by RTA clients.
No network, identity, authentication, or quantum channel is implemented.
"""
from hashlib import sha256
from struct import Struct
from pathlib import Path
import argparse

P = 65521  # largest prime below 2**16
MAX_N = P-1
MAX_K = 64
HEADER = Struct(">4sHH")
MAGIC = b"LTR1"
DIGEST = 32


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(n, k):
    require(type(n) is int and type(k) is int and 2 <= n <= MAX_N and
            1 <= k <= min(MAX_K, n//2), "Invalid size or repair budget")


def moments(data, k):
    """Prefix order 0,+1,-1,+2,-2,...,+k; each level adds two readings."""
    validate(len(data), k)
    out = [0]*(2*k)
    out[0] = sum(data) % P
    for a, v in enumerate(data, 1):
        if not v:
            continue
        ap = a
        inv = pow(a, -1, P)
        an = inv
        for j in range(1, k+1):
            out[2*j-1] = (out[2*j-1] + v*ap) % P
            if j < k:
                out[2*j] = (out[2*j] + v*an) % P
                an = an*inv % P
            ap = ap*a % P
    return tuple(out)


def pack(target, k):
    """Sender takes only the target bytes and a declared maximum Hamming distance."""
    require(type(target) is bytes, "Expected target bytes")
    m = moments(target, k)
    return HEADER.pack(MAGIC, len(target), k) + sha256(target).digest() + b"".join(
        x.to_bytes(2, "big") for x in m)


def parse(packet):
    require(type(packet) is bytes and len(packet) >= HEADER.size+DIGEST,
            "Truncated packet")
    magic, n, k = HEADER.unpack_from(packet)
    require(magic == MAGIC, "Wrong packet format")
    validate(n, k)
    require(len(packet) == HEADER.size+DIGEST+4*k, "Wrong packet length")
    m = tuple(int.from_bytes(packet[i:i+2], "big")
              for i in range(HEADER.size+DIGEST, len(packet), 2))
    require(all(x < P for x in m), "Noncanonical field value")
    return n, k, packet[HEADER.size:HEADER.size+DIGEST], m


def consecutive(m, k):
    """Convert the nesting order to exponents 1-k,...,k."""
    return tuple([m[2*j] for j in range(k-1, 0, -1)] +
                 [m[0]] + [m[2*j-1] for j in range(1, k+1)])


def hankel_rank(s, k):
    """Rank of the retained k by k Hankel return bank over GF(P)."""
    rows = [[s[i+j] for j in range(k)] for i in range(k)]
    r = 0
    for j in range(k):
        pivot = next((i for i in range(r, k) if rows[i][j]), None)
        if pivot is None:
            continue
        rows[r], rows[pivot] = rows[pivot], rows[r]
        inv = pow(rows[r][j], -1, P)
        rows[r] = [v*inv % P for v in rows[r]]
        for i in range(r+1,k):
            if rows[i][j]:
                c=rows[i][j]
                rows[i]=[(v-c*w)%P for v,w in zip(rows[i],rows[r])]
        r+=1
        if r==k:
            break
    return r


def recurrence(s, k):
    """Sparse annihilator from exact Hankel rank, not an assumed error count."""
    t=hankel_rank(s,k)
    if t==0:
        return [1]
    coeff=solve([[s[i+j] for j in range(t)] for i in range(t)],
                [-s[i+t] for i in range(t)])
    return [1]+list(reversed(coeff))


def locators(C, n):
    """Roots of the monic forward characteristic polynomial on declared positions."""
    roots = []
    for a in range(1, n+1):
        v = 0
        for c in C:
            v = (v*a+c) % P
        if v == 0:
            roots.append(a)
    return roots


def solve(A, b):
    """Exact Gaussian elimination. A square invertible matrix is required."""
    rows = [[v % P for v in row] + [rhs % P] for row, rhs in zip(A, b)]
    n = len(b)
    for j in range(n):
        i = next((i for i in range(j, n) if rows[i][j]), None)
        require(i is not None, "Singular amplitude matrix")
        rows[j], rows[i] = rows[i], rows[j]
        inv = pow(rows[j][j], -1, P)
        rows[j] = [v*inv % P for v in rows[j]]
        for i in range(n):
            if i != j and rows[i][j]:
                c = rows[i][j]
                rows[i] = [(v-c*w) % P for v,w in zip(rows[i],rows[j])]
    return [row[-1] for row in rows]


def repair(packet, cache, expected_digest=None):
    """Return (recovered bytes, changed positions); never mutate cache.

    expected_digest may be a separately retained trusted 32-byte value.
    Packet digest is a consistency guard, not authentication.
    """
    n,k,digest,target_m = parse(packet)
    require(type(cache) is bytes and len(cache)==n, "Wrong cache length")
    if expected_digest is not None:
        require(type(expected_digest) is bytes and len(expected_digest)==32 and
                expected_digest==digest, "Trusted target digest mismatch")
    local_m = moments(cache, k)
    diff = tuple((u-v)%P for u,v in zip(target_m,local_m))
    if not any(diff):
        require(sha256(cache).digest()==digest, "Zero syndrome but digest mismatch")
        return cache, ()
    s = consecutive(diff,k)
    C = recurrence(s,k)
    L = len(C)-1
    require(0 < L <= k, "No sparse recurrence within budget")
    roots = locators(C,n)
    require(len(roots)==L, "Locator roots incomplete")
    w = solve([[pow(a,j,P) for a in roots] for j in range(L)],s[:L])
    require(all(w), "Zero amplitude")
    require(all(sum(v*pow(a,j,P) for a,v in zip(roots,w))%P==sj
                for j,sj in enumerate(s)), "Unexplained syndrome")
    output = bytearray(cache)
    for a,v in zip(roots,w):
        delta = v*pow(a,k-1,P)%P
        target = (output[a-1]+delta)%P
        require(0 <= target <= 255 and delta, "Non-byte or empty correction")
        output[a-1]=target
    data=bytes(output)
    require(sha256(data).digest()==digest, "Target digest mismatch; request full data")
    return data, tuple(a-1 for a in roots)


def prefix_packet(packet, depth):
    """Extract a smaller nested repair budget from a full packet."""
    n,k,digest,m=parse(packet)
    require(type(depth) is int and 1 <= depth <= k, "Invalid prefix depth")
    return HEADER.pack(MAGIC,n,depth)+digest+packet[HEADER.size+DIGEST:HEADER.size+DIGEST+4*depth]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("pack")
    a.add_argument("target",type=Path)
    a.add_argument("packet",type=Path)
    a.add_argument("--budget",type=int,required=True)
    b = sub.add_parser("repair")
    b.add_argument("packet",type=Path)
    b.add_argument("cache",type=Path)
    b.add_argument("output",type=Path)
    b.add_argument("--trusted-sha256")
    args=p.parse_args()
    try:
        if args.command=="pack":
            data=pack(args.target.read_bytes(),args.budget)
            with args.packet.open("xb") as stream:
                stream.write(data)
            print(f"Packet: {len(data)} bytes; target SHA-256 {parse(data)[2].hex()}")
        else:
            expected=bytes.fromhex(args.trusted_sha256) if args.trusted_sha256 else None
            data,positions=repair(args.packet.read_bytes(),args.cache.read_bytes(),expected)
            with args.output.open("xb") as stream:
                stream.write(data)
            print(f"Reconstructed {len(data)} bytes, {len(positions)} changes; SHA-256 {sha256(data).hexdigest()}")
            if expected is None:
                print("Packet consistency only; no separately trusted target digest supplied.")
    except (ValueError,OSError) as exc:
        p.exit(2,f"Refused: {exc}\n")


if __name__=="__main__":
    main()
