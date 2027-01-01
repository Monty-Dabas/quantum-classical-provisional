# Adaptive memory over the existing Bell recognition source

30 December 2026. This adds a finite GPIC-P3 / adaptive EMK / P10 memory diagnostic to the existing [Bell memory benchmark](BELL_MEMORY.md). It uses the same native stabilizer circuits, same 24 single-site Clifford preparations, same nine Pauli correlations and same H/S gate family. No hardware job or shot count is added; the previous certificate remains unchanged. For the broader provenance see the [December 30 application audit](https://github.com/Monty-Dabas/IEL-Information-Entropy-Ledger/blob/c8eeb86bef3bc694617f63fdf70eca21a29811f9/covariant/DEC30_APPLICATION_UPGRADES.md).

## Minimum word-response bank

Write the observed correlation row as the coordinate functional e_p^T on the existing nine-coordinate real correlation carrier. The actual ideal H and S transport on the first-site tensor index is a signed permutation. For each declared gate g, e_p^T T_g = s e_q^T for exactly one q and s in {-1,+1}. Let U0 contain the initial coordinate rows. P3/AEG requires the least stable retained row space U_(j+1)=U_j+sum_g U_j T_g. By induction this spans all response words through depth j+1. Every stable extension containing U0 contains every U_j. Thus the first stable cut is minimal, and its dimension is the number of distinct coordinates in its support. Coordinate-sign information is preserved in the actual word pullback. This is a linear memory theorem on the declared carrier, not a lower bound for all nonlinear encodings of a 24-member orbit.

The code constructs signed pullbacks from the existing transport and then checks them against the actual native expectation function on every prepared source state and all 15 words of length 0–3. Conversely the matched conventional baseline explicitly evolves each of the nine standard basis tensors under every word through depth 3 and enumerates its seeded observable support. In this gate family the first-index graph on X,Y,Z has diameter two; second-index labels never change. Hence no additional support can arise at greater depth. The exact results coincide for all 511 nonempty initial subsets of the nine coordinates.

| Initial bank | Stable dimension trajectory | Extra linear coordinates | Distinguishable classes out of 24 |
|---|---:|---:|---:|
| ZZ | 1,2,3 | 2 | 6 |
| ZZ, XX | 2,5,6 | 4 | 24 |
| All nine | 9 | 0 | 24 |

For H alone, ZZ expands to XZ and ZZ; for S alone, ZZ is already stable. Different future gate families demand different memory. A three-coordinate stable bank can still miss four possible Clifford preparations per observed class: closure of a declared response is not complete state recognition. With two marked columns the finite Bell orbit is separated; this does not replace the earlier minimum-probe adaptive protocol.

## Two-moment false-match control

Under H, the normalized real correlation operator is symmetric orthogonal. The one-dimensional port L=e_ZZ has compression R=L^T H L=0. It matches its putative zero retained return at first moment, but L^T H² L=1, giving P10 second-return defect 1. Expanding ||HL-LR||² yields the same 1. The 1D return is not an intertwinement; XZ carries the missing response, and the second H restores ZZ. This is the actual existing native H–H seam, not a new fitted physical model.

## Reproduce

    python -B -m unittest native_relational_qc.test_adaptive_bell_memory
    python -OB -m unittest native_relational_qc.test_adaptive_bell_memory
    python -B -m native_relational_qc.adaptive_bell_memory

[Certificate](adaptive_bell_memory_certificate.json): 511/511 exact matched conventional closure cases; 3,240 actual ideal stabilizer expectation checks; normal and optimized certificates byte equal. The frozen [Bell benchmark certificate](bell_memory_certificate.json) also replays unchanged. No hardware acquisition, shot-budget advantage, quantum speedup, or runtime gain demonstrated; the prior conventional tomography tie remains in force.

## 1 January — Use the shared recognition engine

Use a trusted canonical RKF checkout at
[836b3e3](https://github.com/Monty-Dabas/Recognition-Kernel-Framework/tree/836b3e3b48605492ac3c52ea80b1e18ba8af4a9b)
and select a requested readout and future word on the existing ideal Bell H/S source:

```sh
python3.12 -B -m native_relational_qc.adaptive_bell_memory \
  --rkf-checkout /path/to/rkf --seed ZZ --prepared "" --future hh
```

The existing Bell transport defines the typed world actions, each Pauli port
is a unit-cost read recipe, and the shared engine compiles the purpose and
selects the minimum retained observation bank. Its actual acquisition callback
runs the original stabilizer expectation function on the requested initial
preparation. It uses the acquired values only, then applies the engine's
restricted operators and reads the future target. For ZZ under H/S this selects
XZ, YZ and ZZ; the two H gates return ZZ=1 on the initial Phi+ pair. To request
both XX and ZZ use `--seed XX ZZ`; six initial correlations are sufficient.
Restrict the declared action family with `--gates h` or `--gates s`.
An undeclared future gate refuses rather than guessing.

The original no-argument replay, native simulator, actual observation formulas
and frozen certificates remain unchanged. The trusted checkout's imported
source files are checked against the exact pin. Interface tests cover all
24 ideal orbit states, two seed banks, two future words (96 requests),
restricted gate families and refusals, matched against independent native
future preparation/readout. This is a practical shared-engine path, not a new
quantum proof, trial, QPU result, physical shot count or demonstrated speedup.
