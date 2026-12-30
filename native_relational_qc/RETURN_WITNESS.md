# Recognition Return Witness — distinguish invisible dynamics even when many trials are lost

28 December 2026 · executable exact calculator application, synthetic acquisition benchmark, and external-count intake.

## What is working

Run `nrqc return-witness demo --depth 4`. Two declared coherent return models have respectively four and five distinct accessible cosine modes. Their first seven nonzero-index return means are all exactly zero. At the eighth return the means are −1 and +1: the maximal possible contrast. The exact native cyclotomic calculator independently reproduces both, together with a stricter, finer-grid control whose eighth mean is zero. The tool also exports reference native circuit requests, creates a frozen acquisition plan and count template, accepts all attempt counts including missing events, derives a conditional model result, and replays its evidence packet.

In the constrained ideal two-model catalogue, one sign-resolved result at the distinguishing return identifies the candidate even if all other attempts are erased. With an uncalibrated third model or sign error, that conclusion need not follow. In the complete three-model benchmark the application deliberately abstains when the available evidence does not discriminate. This is an offline software application, not a newly executed quantum device experiment.

## Source and attribution

The first-visible-return principle comes from [Layered Śūnya generator closure, SGC-5](https://github.com/Parveen117/Publications/blob/f4e767ac9ecd5763cce7edcc48d976ec44824152/papers/layered-shunya/GENERATOR_CLOSURE.md). The calculator's [cyclotomic power-of-two backend](POW2_FIELD.md), [loss acquisition contract](LOSS_ACQUISITION.md), and [model-adequacy/independent confirmation](model_adequacy_quantum_methodology.md) supply the execution and evidence boundaries. The numerical integration uses the pinned calculator base a62cf7efe03b0aadc6a41eb27294914616365fa5. Discrete Fourier sums, Chebyshev Gram matrices, exact binomial tests, and Hoeffding bounds are standard mathematical tools. The contribution is the source-guided earliest-visible-return protocol, native execution, loss-inclusive finite-statistical certificate and replayable tool. A matched Fourier-based conventional description predicts the same distinguishing indices and means.

## 1. Exact finite coherent fixture and maximal first-visible contrast

Take depth N=1,2,4,8,16 and L=2N. Define the L-dimensional return operators U_b on system basis |j> by

    U_b |j> = exp(2π i (j+b)/L)|j>,  j=0,...,L−1.

A uniform superposition ψ=L^(−1/2) Σ|j> is prepared. The aligned model has b=0; the staggered model has b=1/2. On an extra ancilla prepare |+>, apply the controlled U_b repeatedly n times, and measure X. Expanding the ancilla components gives the exact expectation r_b(n)=Re〈ψ,U_b^nψ〉. The finite geometric sum yields

    r_b(n) = 0 if L does not divide n,
           = cos(2π n b/L) otherwise.

At n=L the two means are +1 and −1. No real return earlier than L distinguishes the models, and no pair of ±1 means can exceed their gap 2. Independent repetitions of only the earlier Bernoulli measurements cannot distinguish these two ideal preparations. This optimality is relative to the chosen scalar-return protocol, not to arbitrary quantum measurements or identification tasks.

The aligned cosine spectrum has N+1 distinct values (two endpoints occur once, interior values twice), while the staggered one has N distinct values. The aligned grid includes cosine endpoints; this is a finite boundary fixture of the return-readout principle, not an assertion that a strict ILC/RH bank has endpoint atoms. As an additional control, use L'=4N with b=1/2: it has 2N distinct cosine values strictly inside (−1,1), so at n=L its mean is zero and all earlier scalar means agree. The complete catalogue is therefore aligned, staggered, strict finer.

For all models the circuit prepares Hadamards on the ancilla and log2(L) phase-label qubits, applies the appropriate controlled powers of the root of unity for each bit, and a single ancilla phase per step for the half-step offset. It uses the exact native `cyclotomic_pow2` backend. Circuit requests, normalized request SHA-256, circuit SHA-256 and exact-result SHA-256 are retained. The benchmark independently evaluates the Fourier formula, rejects any nonexact or incomplete native calculation, and checks all 102 native real returns at N=1,2,4,8 and n=0,...,2N.

## 2. Count intake that does not discard missing observations

For every planned setting retain exactly T attempts: positive count p, negative count m, missing count e, with p+m+e=T. All are nonnegative integers. The accepted conditional mean (p−m)/(p+m), if defined, is informational only. The empirical full-attempt completion interval is

    [(p−m−e)/T, (p−m+e)/T].

Every assignment of missing attempts to ±1 lies in the interval. For populations, use trinary outcomes (+1,−1,missing) per fixed setting. Define lower and upper scores by assigning missing to −1 and +1 respectively. The admitted target mean must lie between their population expectations plus a declared systematic calibration allowance δ_n. This instrument/completion relation is essential; arbitrary optical loss does not establish it. In particular a photon lost before the return operation need not have a well-defined counterfactual signed measurement. Independent repeated trinary attempts at each fixed setting and predeclared T,n are also required. No arbitrary drift, optional stopping or correlated trials are covered.

For measured lower and upper empirical scores, one-sided Hoeffding for bounded ±1 scores gives failure probabilities at most exp(−T ε²/2) per endpoint. The union bound over both endpoints and all S planned settings is at most 2S exp(−T ε²/2). The program chooses a rational radius on a 1/10000 grid. Instead of using a floating log, it proves that bound by (1+x/64)^64 <= exp(x) with x=T ε²/2 and exact rational arithmetic. If a radius below 2 cannot be certified, 2 is a deterministic bound. Expanding by ε+δ_n and intersecting with [−1,1] yields the target interval.

If each implemented controlled step is contractive and differs from the declared ideal one by at most η in operator norm, a telescoping product gives ‖V_n...V_1−U^n‖ <= nη. Add a separately bounded preparation/readout mean error β and use δ_n=min(2,nη+β). For unknown loss or arbitrary devices, the calibration claims must be established independently.

## 3. Exact erasure-aware rejection, including high loss

For a candidate ideal mean r, its allowable completion probability of +1 is at most p_U=(1+min(1,r+δ_n))/2. Similarly the allowable probability of −1 is at most m_U=(1−max(−1,r−δ_n))/2. The observed unconditional probabilities of positive and negative trinary outcomes cannot exceed those bounds under the completion relation. Thus observed positive and negative counts are marginally binomial with parameters bounded above by p_U,m_U, respectively. For each sign, the binomial upper tail is monotone in the parameter (couple trials by a shared uniform variate). An exact binomial cutoff at the upper parameter certifies rejection against that candidate if the corresponding observed count at least meets the cutoff.

The implementation evaluates integer binomial weights exactly using the adjacent-weight recurrence, retaining the least count with upper-tail probability <= allocated alpha. The union bound over both signs and planned settings controls the probability of rejecting the true declared candidate; independence between plus and minus counts or between settings is not required. For small decision plans (T<=4096, bounded rational calibration denominators) exact tests are used, splitting alpha equally between the displayed completion-interval confidence statement and exact decisions. Other plans use only interval compatibility. All alpha allocations and cutoffs are frozen before acquisition. These are conventional exact binomial tests, not a new statistical optimality theorem.

For the perfect two-model aligned/staggered catalogue at n=L with δ=0, the probability bound for a sign contradicting either model is exactly zero. Its exclusion cutoff is 1. Hence one surviving sign rejects the other declared model, regardless of how many attempts were erased. All missing leaves both compatible. This conclusion is conditional on the two possible ideal candidates, calibrated sign and missing-outcome contract. When the stricter third model is admitted, a single sign is insufficient; the tool correctly withholds identity where multiple models remain possible.

At confidence level 1−alpha, true-model exclusion probability is bounded by alpha under the declared assumptions. Thus wrong singleton probability is bounded by alpha when the true physical model is a member of this finite catalogue and its calibration is correct. This is not a conditional-on-admission error rate, unrestricted membership proof or guarantee against model mismatch.

## 4. Blind cosine-mode lower bound and inconsistency witness

For a fixed coherent U let C=(U+U*)/2. The cosine-return identity Re U^n=T_n(C) gives the exact Gram

    K(i,j)=(r_(i+j)+r_|i−j|)/2.

For distinct accessible cosine values its rank at size m is min(m,d), by the degree-ordered Chebyshev basis and Vandermonde matrix. The interval midpoint rhat_j and half-width e_j give an elementwise Gram error matrix bounded by (e_(i+j)+e_|i−j|)/2, with e_0=0. The symmetric row-sum radius ρ bounds the operator norm. A strict positive rational LDL of Khat−ρI certifies at least m accessible cosine modes. If Khat+ρI is not PSD then no true stationary coherent Gram is compatible with that confidence region; exact Schur complement including zero-pivot controls checks this and suppresses rank admission. Otherwise an unsuccessful rank certificate is inconclusive. These are spectral mode bounds, not physical qubit counts or non-Markovianity claims. Real returns lose sign orientation and can be reproduced by classical oscillators; a decaying signal can also mimic effective spectral support unless coherent return and instrument assumptions are independently established.

## 5. Working CLI

From an installed checkout (or use `python -m native_relational_qc return-witness ...`):
~~~sh
nrqc return-witness demo --depth 4
nrqc return-witness plan --depth 4 --attempts 512 --out return-plan.json
nrqc return-witness template return-plan.json --out counts.json
nrqc return-witness circuit --depth 4 --model aligned --return-index 8 --out circuit.json
nrqc calculate circuit.json
# Fill counts.json with actual positive, negative and missing attempt totals.
# Template null counts are intentionally rejected until populated.
nrqc return-witness observe return-plan.json counts.json --out report.json
nrqc return-witness verify report.json --raw-counts counts.json
~~~

Use `--pair-only` if independent pre-registration truly limits the physical candidates to aligned/staggered. Use `--mode rank` for all 1..2N returns, and `--step-error` / `--readout-error` with rational bounds. The reference circuit export is a local exact calculator request, not an automatic hardware-submission service. A measured device must implement the declared controlled return and provide the appropriate calibrated attempted-readout record. No login, paid QPU, network or hardware access occurs. The report is hashed and deterministic but unsigned; raw bytes may be verified when supplied. Rehashing fictitious counts can create internally consistent false evidence, so neither replay nor hashes authenticate device origin.

## 6. Benchmark and replay

Run `python -B -m native_relational_qc.return_witness_benchmark --verify native_relational_qc/return_witness_certificate.json`.
The frozen benchmark uses seed 2026122807, 128 independent simulated trials per catalogue model per scenario, 512 attempts per trial. The decision and comparison methods share the very same raw counts. No physical data or independently preregistered trial is claimed. The exact test and interval-only test are both conventional statistical rules under the same calibrated assumptions; the naive accepted-only nearest-mean baseline intentionally discards losses and is not an optimized comparator. The full results retain wrong and withheld classifications separately.

| Scenario | Exact correct / wrong / withheld | Interval correct / wrong / withheld | Naive accepted-only correct / wrong / withheld |
|---|---:|---:|---:|
| Ideal (384 trials) | 384 / 0 / 0 | 384 / 0 / 0 | 384 / 0 / 0 |
| 20% independent erasure | 384 / 0 / 0 | 384 / 0 / 0 | 384 / 0 / 0 |
| 70% independent erasure | 128 / 0 / 256 | 128 / 0 / 256 | 384 / 0 / 0 |
| 95% independent erasure | 128 / 0 / 256 | 0 / 0 / 384 | 382 / 2 / 0 |
| Selective negative erasure | 128 / 0 / 256 | 128 / 0 / 256 | 128 / 128 / 128 |
| Calibrated 2% flip, 20% erasure | 384 / 0 / 0 | 384 / 0 / 0 | 384 / 0 / 0 |
| Pair-only, 95% erasure (256 trials) | 256 / 0 / 0 | 0 / 0 / 256 | 256 / 0 / 0 |

Withheld combines unresolved and no-compatible-model. The exact gate made zero wrong singleton identifications in these frozen simulations, which does not certify zero future risk. Its protective abstentions are important: the accepted-only baseline is more permissive in some clean-loss cases. In the restricted ideal pair at high loss it ties the naive baseline; a stronger conclusion is the exact proof of when a single surviving sign suffices.

The code and tests include all-missing, invalid count conservation, altered plan/report, raw artifact mismatch, inconsistent stationary trace, large systematic error, selectively erased outcomes, exact binomial cutoff proofs, and native-vs-analytic checks. The **102** exact native returns and **2,560** seeded simulated trials (6×384+256, 1,310,720 attempted outcomes) are distinct evidence classes. No hardware throughput, novel physical law, or quantum speed advantage is asserted.
