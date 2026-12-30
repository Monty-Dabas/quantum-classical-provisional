# Λ-return reconciliation — one target packet, many different caches

**29 December 2026. Executable classical control-plane extension to Relational Internet.**

**[30 December adaptive extension](ADAPTIVE_RECONCILE.md):** exact staged local transcript reuses complementary returns and requests deeper moments only if required. All 22 synthetic cache cases reconstruct or fall back exactly; 21,584 vs 22,042 modeled two-way application bytes (14 cases fewer, eight more). Matched conventional staged syndrome coding ties. No live network or authenticated SETU deployment.


A receiver with a sparse damaged or stale copy can recover the exact common
target from a fixed-size set of balanced reciprocal returns. The sender does
not need to know any receiver's old bytes or the positions of its errors.
Distinct receivers can use the **same** packet; the output is released only
after exact syndrome explanation and a target digest comparison.

For a 32,000-byte high-entropy file, a budget of 16 arbitrary byte
substitutions requires **104 bytes** including the format header and target
SHA-256. A single packet repaired all 16 independently generated caches,
exactly. A real 7,812-byte RTA source file was also repaired at all 16 caches,
using a different 104-byte packet. This is a controlled local file experiment,
not a measured network throughput, quantum communication, or novel coding
theory claim. Conventional syndrome reconciliation has exactly the same
2k-symbol budget; the application is the framework's explicit, runnable
source-faithful reciprocal-return adapter.

## Try it

No NumPy, network, credentials, or quantum hardware is required by this
standalone module. In the repository root, create a fixed-length sample
target and stale copy (at most the chosen number of modified byte positions).
These are ordinary byte files, not unknown quantum states.

```sh
python3.12 -B -m rta.lambda_reconcile pack target.bin target.ltr --budget 16
python3.12 -B -m rta.lambda_reconcile repair target.ltr stale.bin recovered.bin
python3.12 -B -m rta.lambda_reconcile_benchmark --check rta/LAMBDA_RECONCILE_CERTIFICATE.json
python3.12 -B -m unittest discover -s tests -p test_lambda_reconcile.py -v
```

Use fresh output filenames; the tool refuses to overwrite. The sender prints
the target digest. For higher-assurance local use compare a separately
trusted digest with `--trusted-sha256 HEX`. A digest within an untrusted
packet is a consistency check only, not origin authentication. This module is
not wired into the existing SETU GUI, application's live relay, or browser
receiver yet; it is a runnable binary file-mode prototype alongside them.

## Mathematical source and adapter

The source citations are immutable research commits, not declarations that
their draft RH conclusions have merged or that RH is solved:

- [LTN-1–7: Lambda tower existence and necessity](https://github.com/Parveen117/Publications/blob/976a53a5d23860e5cf68c344a6bf6556dc493ebe/papers/lambda-tower-necessity/THEOREM.md), especially reciprocal words, cyclic observability, Hankel rank, and source-faithful equality; PR #371.
- [PCO: Prime change as object](https://github.com/Parveen117/Publications/blob/9a85c22f902f5f4d8b5cca2d071b69bfed3425a3/papers/layered-shunya/prime-gamma-flux/PRIME_CHANGE_OBJECT.md), especially the distinction between local signed cancellation and retained change; PR #370.
- [Recognition completion T28](https://github.com/Parveen117/Recognition-Kernel-Framework/blob/2d93a432fa170a5c3d7d4db54ce8b7355c10ccec/theorum/28_recognition_complete_finite_to_infinite_cut_theorem.md).

We use a **finite-field** reciprocal-return specialization, NOT the actual
Riemann ξ moment functional or its positivity. It is classical sparse
syndrome / Prony-Vandermonde reconstruction expressed as a nested balanced
Λ return bank. The reciprocal words act as multiplication by a and a^-1 on
each locator mode; the seed is the signed discrepancy. The observation
retains the reading of each word, rather than the total signed discrepancy.

### Theorem 1 — exact arbitrary-position repair

Use the prime field F_p, p=65521 (primality verified by trial division);
N<=65520 positions with distinct nonzero locators a_i=i+1. Represent target
and cache as byte vectors X,Y and let e=X-Y in F_p. Fix 1<=k<=min(64,N/2).
The sender computes the 2k moments

    M_j(X)=sum_i X_i a_i^j mod p,
    j = 0,1,-1,2,-2,...,-(k-1),k.

They depend only on X and k. Receiver subtraction yields M_j(e), including
negative signed byte changes through field arithmetic. The first 2r moments
are exactly the smaller depth-r packet body, for r<=k.

If e has t<=k nonzero coordinates with locators b_1,...,b_t, reorder the
moments to exponents 1-k,...,k and write

    s_l = M_(1-k+l)(e) = sum_(i=1)^t w_i b_i^l,
    w_i=e_i b_i^(1-k) != 0,    l=0,...,2k-1.

The k by k Hankel return matrix H=(s_(i+j))_(i,j=0,...,k-1)
equals V diag(w) V^T, where V_(i,j)=b_j^i.
V has full column rank t by the square leading Vandermonde minor; V^T
is onto F_p^t and diag(w) is invertible. Thus rank H=t, even for
arbitrary signed nonzero weights. Further, the leading t by t H is
invertible since its determinant is prod(w_i) times the squared
Vandermonde determinant. For t=0 all return differences vanish.
For t>0 solve

    sum_(j=0)^(t-1) s_(i+j) c_j = -s_(i+t), i=0,...,t-1.

The monic polynomial z^t+sum_j c_j z^j vanishes at every b_i:
the equations factor through the invertible Vandermonde and nonzero
w_i. It has exactly those t distinct roots. Scanning the declared
locators identifies positions; solving the first t readings by
Vandermonde recovers the amplitudes w_i and then e_i=w_i b_i^(k-1).
Adding to Y modulo p recovers X; its byte values are in [0,255].
The implementation checks all 2k explained moments, root count, amplitude
nonvanishing, byte range, and SHA-256. It never modifies its input.

**Theorem 2 — sharp linear observation size.** Any linear measurement into
fewer than 2k field scalars fails to separate all pairs of k-sparse field
vectors when N>=2k: restrict to 2k columns, take a nonzero kernel vector,
and split its support into two sets of size <=k, writing it as the
difference of two distinct admissible vectors. Conversely the contiguous
Laurent rows uniquely separate these pairs because multiplying a column
by its nonzero shift makes an ordinary Vandermonde. Thus the 2k nested
returns attain the exact minimum **for arbitrary field-valued sparse
vectors and linear field observations**. This is not a claim of universal
bit optimality for byte inputs, interactive protocols, or compression.
The certificate constructs an explicit kernel vector for 2k-1 rows
using the Lagrange leading coefficients 1/prod_(j!=i)(a_i-a_j).

### Fail-closed boundary

Beyond k substitutions the theorem does not guarantee recovery. The
implementation refuses unexplained syndromes or inconsistent target digest.
A concrete out-of-budget counter-control uses k=1, target four bytes of
100, cache [99,102,99,100]. Their total and first weighted sum are equal;
the two syndrome moments collide exactly. The digest catches this fixture,
not an information-theoretic proof against all possible hash collisions.
A party able to replace packet and digest can substitute a different
target. No cryptographic authentication or post-quantum security claim
is made. Length changes, insertions/deletions, unknown positions not in
the declared index set, and high-density cache changes require fallback
to the full object or a larger admissible repair budget.

## Reproducible measured result

Binary accounting: 8-byte magic/length/budget header, 32-byte target
digest, and 4k bytes for 2k canonical field elements of two bytes each.
For k=16 the complete packet is 104 bytes. All baselines below use the
same 40-byte header-plus-target-digest accounting; oracle deltas also
charge an exact 32-byte cache reference and their binary edit body.
Ordinary zlib input is the full target; the dictionary, span and sparse
index baselines know the exact receiver cache, which the new sender
does not. These are controlled payload comparisons, not actual encrypted
SETU/HTTP byte counters.

| Target | Same packet / 16 receivers | Full incl. header | zlib full incl. header | exact reconstruction |
|---|---:|---:|---:|---:|
| Actual RTA codec source, 7,812 bytes | 104 B | 7,852 B | 3,140 B | 16/16 |
| Seeded high-entropy block, 32,000 bytes | 104 B | 32,040 B | 32,056 B | 16/16 |

The large block uses **308x smaller application packet than full literal
transmission** (32,040/104), about 99.68% fewer application bytes. It
requires a same-length local cache with <=16 substitutions; this is
**not** compression of arbitrary 32,000-byte messages with no side
information. The real source file fixture is an exact snapshot of
[rta/codec.py at a62cf7e](https://github.com/Parveen117/quantum-classical-provisional/blob/a62cf7efe03b0aadc6a41eb27294914616365fa5/rta/codec.py),
SHA-256 52c4906762c33b0e66ffe0f235c9f60c1df0a812998b5c3935569433595b2d47.
Cache mutations are seeded synthetic errors, not field telemetry.

The 16 receiver caches contain distinct bounded changes (0 through
16 at the listed counts), generated after the target packet. Individual
unicast application bytes for the large block sum to 1,664 versus
512,640 full literal or 512,896 ordinary zlib. A real multicast transport
has not been tested. The best per-receiver oracle deltas sum to 1,518
bytes on each fixture, so an exact-known-prior oracle is slightly smaller
in these trials; conventional 2k-syndrome reconciliation ties 104 bytes.
The advantage tested here is **same target packet, independently different
receiver caches, no exact sender-side prior**, not superiority to optimal
classical coding.

The replay includes 32 recovered receiver cases, 129 exhaustively enumerated
small-support/sign cases, 29 seeded controls spanning budgets 1–64 including
the largest declared locator, one signed-sum blind control, 14 refusals,
five nested-prefix controls, seven exact rank-lower-bound witnesses, and
separate CLI filesystem roundtrip/no-overwrite tests. The certificate
records exact bytes, hashes and individual comparator sizes. zlib output
sizes depend on runtime version; replay compares them exactly if the version
matches, or compares all non-zlib exact fields and measures compression
again if it differs. Python 3.12 local runs passed deterministically.

## Applications and next integration

- Relational Internet: repair sparse fixed-position stale file replicas with
  one reusable packet rather than a sender-maintained patch per receiver.
- AI: reconcile quantized evidence, embeddings or ledger blocks when both
  ends possess nearly identical fixed-size data. This verifies byte equality
  to the named target, not whether a statement is factually true.
- Quantum-network control plane: reconcile classical measurement logs or
  calibration blocks under the same exact sparse error condition; no unknown
  quantum state is reconstructed and no physical quantum link was used.

Next gates: incorporate into authenticated SETU transport with a conservative
fallback; account for actual serialized packets, feedback, prior acquisition,
network failures and runtime; compare against an optimized conventional
syndrome implementation; then test real sparse cache mismatch traces.
