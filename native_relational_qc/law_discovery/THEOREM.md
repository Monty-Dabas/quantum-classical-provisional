# Recognition-discovered law closure (RDLC)

30 December 2026 · additive application of Recursive Observation Model Learning
(ROML). The learner sees only an alphabet of opaque edit/operation labels and a
resettable exact report function. No operator matrix, proposed identity, state
label, law template or hidden source transition is supplied. The application
harness (not the learner) implements the source. The declared rank ceiling is
proved from its existing finite carrier. This is a model-specific exact
discovery theorem, not an assumption-free induction principle.

## RDLC-1 — contextual law completeness

Let Σ be the port alphabet, f:Σ*→Q be the raw report, and H(p,q)=f(pq).
Assume the independently justified bound rank H ≤ R. Use the pinned ROML
Schur-refinement learner, which returns a minimal reachable and observable
realization f(w)=α M_w β, with r=rank H, after the rank-saturation or finite
conformance criterion. Concatenation is chronological, M_uv=M_u M_v.
In particular, the selected Marked Hankel minor (P,Q) is invertible of
order r. The row vectors α M_p (p∈P) and columns M_q β (q∈Q) are bases
of Q^r and its dual. These statements follow from invertibility of their
product and minimality. The r=0 case is the zero report.

For any finite words u,v the following are equivalent:

1. M_u=M_v.
2. f(puq)=f(pvq) for all p,q∈Σ*.
3. f(puq)=f(pvq) for the r² pairs in P×Q.

Proof: (1) implies (2) by matrix multiplication, and (2) implies (3).
For (3), let A have the marked rows and B the marked columns; the condition
is A(M_u−M_v)B=0. A and B are invertible, so M_u−M_v=0. For r=0 all
words are equivalent. Thus global equality is a two-sided observation
congruence; it is not equality of bare reports f(u), f(v). This also proves
the linear-combination version with ∑ c_i M_wi in place of the difference.

## RDLC-2 — complete normal forms, no law list

If the learned operator monoid S={M_w:w∈Σ*} is finite, enumerate starting
from I and repeatedly right-multiply discovered matrices by each learned
token. Use exact equality to deduplicate and BFS to mark a shortest access
word n(s) for each matrix. (The program uses a finite resource budget and
refuses on exhaustion.) Every emitted matrix belongs to S by induction.
When the queue closes, it contains I and is right-stable under all tokens,
so every M_w is there by induction on |w|. For every s,a create the
transition law n(s)a = n(s M_a); trivial relations may be omitted.

To normalize any word scan left to right, replacing the current normal form
followed by the next token with the table entry. Induction yields n(M_w),
hence equality is decidable at arbitrary word length by a finite relation
presentation. Conversely each table relation preserves M_w, so no
nonidentity can be asserted by these reductions. The separate ROML linear
algebra closure gives a full finite linear multiplication table and right
relations even when a finite matrix monoid is not available. A BFS budget
failure is not evidence of an infinite monoid.

For a matrix s in a finite monoid of size m, a positive return s^k=I, if it
exists, first occurs for k≤m (the earlier powers I,s,...,s^{k−1} must
be distinct; otherwise cancel the repeated segment using s^{k−j}).
Consequently checking the first m powers yields the least identity return
or certifies its absence. No group presentation or period is supplied.

## RDLC-3 — maximal conditional law domain and ignorance

Let X={α M_p:p∈Σ*}; in the finite examples X is obtained by the same
BFS closure. For u,v define G(u,v)={x∈X:x(M_u−M_v)=0}.
At a state x=α M_p in G, every future suffix q has the same response
after u or v. Conversely if every future suffix agrees, the marked columns
span Q^r, so x(M_u−M_v)=0. Thus G is the unique maximal accessible guard
in the observable quotient. This also characterizes equality from any
reachable history, without enumerating histories individually.

If x is outside G, a suffix of length ≤r−1 separates the two rows:
the span of columns M_q β through length j increases until stable, and
if stable cannot increase later since prepending any token preserves the
span. From a nonzero β, at most r−1 strict increases are needed. Therefore
the implementation enumerates suffixes in increasing length, acquires an
actual raw separating report and outputs a shortest suffix for the chosen
access history. In particular f(u)=f(v) alone does not admit a law.
The certificate also enumerates **every unordered pair of distinct
discovered matrices**, computes its entire guard, and replays all marked
suffixes from each accessible state; the histogram covers all pairs,
not a list of chosen targets.

## RDLC-4 — refusal outside the observation contract

No finite raw bank alone certifies the rank bound. For any finite
queried word set choose a longer unqueried word and modify its value in a
new function while retaining all queried reports. The two sources agree
on the finite bank but are not all-depth equivalent. The certificate's
constant versus delayed-defect control implements this obstruction.
ROML without a justified cap returns PROVISIONAL, and LawBook refuses to
promote this to a global law catalogue. A changed source is evaluated as a
new contract, never silently combined with old reports. Equality here is
observational; hidden implementation or physical identity is not implied.

## Exact source provenance and replay

The two vendored files are byte-identical upstream snapshots, not changed
foundations:

- [ROML LEARNER.py](https://github.com/Monty-Dabas/Recognition-Kernel-Framework/blob/37f0d7976e7014b208566edd5a5aa4d3f02f1d80/calculus/00-recognition-residue/roml/LEARNER.py)
  (SHA-256 64ce956b99705c90f1c81b5ba065dcf46f632e568227171db6532a09cb6e471e).
- [SMRC self_recognition.py](https://github.com/Monty-Dabas/Recognition-Kernel-Framework/blob/c3e4459c886f3bd489bc3e8f1a28b0f7a7c45fcf/calculus/00-recognition-residue/smrc/self_recognition.py)
  (SHA-256 8a0d0390eeeb489e50e6763a301a6e3a16c9ce676477c1b140338abe5663212b).
- [ROML theorem](https://github.com/Monty-Dabas/Recognition-Kernel-Framework/blob/37f0d7976e7014b208566edd5a5aa4d3f02f1d80/calculus/00-recognition-residue/roml/THEOREM.md).
  The pinned upstream work is a draft, vendored here for offline reproducibility.

The certificate explicitly hashes the application source and discovery
implementation, records training queries separately from subsequent
verification, and checks exact rational equality (no floating tolerances).
Context checks count comparisons, not independent physical observations.
Replay horizon checks can overlap training and certificate contexts; they are
not a statistically independent test set. No runtime advantage is claimed.
The proofs are elementary finite realization/automata/algebra arguments;
the novelty here is their application to the framework's own raw
recognition interfaces, not a claim of previously unknown abstract algebra.

## Quantum specialization — learn an entire algebra from one scalar sensor

Source: the existing exact native [Bell memory](../bell_memory.py) and
[stabilizer backend](../stabilizer.py), at
[calculator revision a88238a](https://github.com/Monty-Dabas/quantum-classical-provisional/tree/a88238ad2dff0abfbedfa9d4c5d52d7bc26a2e02).
Each query resets a Bell pair, applies an opaque chronological sequence to
qubit 0, and returns only the exact ZZ expectation. The oracle uses the
actual calculator, not a reimplemented forward gate table. After learning
the ports are decoded: a=H, b=S. No Pauli action, operator matrix, target
group size, known identities or extra sensors enter the learner.

**Rank bound:** for single-site unitary operations on site 0, conjugation
preserves the real three-dimensional traceless Hermitian span X,Y,Z.
With site 1 held at Z, the corresponding three correlations
(XZ,YZ,ZZ) form an invariant real linear carrier. The ideal H/S transport
has rational coefficients (signed permutations), as established by the
existing calculator. The raw report is a coordinate of that carrier, so
Hankel rank≤3 over Q. This argument uses dimensionality, not any gate
relation; the matrices themselves are never passed to the learner.
ROML finds an invertible 3×3 Hankel minor from 24 exact words, saturating
the cap. The learned minimal representation is therefore similar to the
entire 3D carrier action, not merely a quotient of lower dimension.
This conclusion does not identify an absolute physical basis or
unitary phase from the scalar reports.

**Results of the automatic BFS and conditional catalogue:**

- 3-dimensional observable rank, 6 reachable residuals, 24 operator
  transformations, 9-dimensional rational linear algebra.
- 25 nontrivial right-append rewrites give a complete finite normalizer.
  The period sweep discovers least periods a=2, b=4, ab=3, equivalently
  H²=S⁴=(HS)³=I in the observable channel. These are known ideal Clifford
  identities; here they are *recovered*, not supplied as rules.
- All 276 distinct pairs: 168 have no shared compatible residual; 108
  agree on exactly two of six. S is invisible at the initial ZZ-oriented
  residual but not universally; it is indistinguishable from identity
  only after access ε or abba. HS and SH have equal bare ZZ report 0,
  but suffix H separates them from the initial history (0 vs 1).
- A changed b port (identity in place of S) has learned rank 2,
  two transformations, and breaks the original ab return: ababab
  yields 0 rather than 1.
- Single-site Z on the Bell input has identically zero response;
  learner recovers rank 0, not the gate algebra. A rank-zero report
  provides no action identification. The source still acts.
- Extra global phase −I inserted after each gate (XZXZ) leaves every
  density expectation invariant because (−U)ρ(−U)†=UρU†.
  63 explicit native simulator word checks corroborate this exact
  blindness. The source cannot reveal absolute phase.
- Baseline 225 rule-context comparisons, 4,968 pair-guard comparisons,
  255 horizon word comparisons (depth 7), 390 total distinct raw reports
  including subsequent verification, and only 24 reports for learning.

Run from repo root with the existing package dependencies:

    python -B -m native_relational_qc.law_discovery.replay --check
    python -OB -m native_relational_qc.law_discovery.replay --check

The law book is a potential exact circuit word normalizer and probe
diagnostic, only for the declared ideal H/S channel. This is a software
experiment, no QPU, physical shot savings, generic quantum speedup,
arbitrary gate-set identification or discovery of a new law of nature.
Existing Bell, adaptive memory and learning certificates remain untouched.
