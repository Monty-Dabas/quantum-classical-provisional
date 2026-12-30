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
