# Recognition Quantum Internet · RQI-1

Can a network run a distributed quantum gate when ordinary link tests give the wrong answer? This executable simulator compares the whole task with what can be inferred from separate links. All fixtures are synthetic. They make no claim of field deployment, distance, measured throughput or priority.

Run from the repository root with the calculator dependencies.

```sh
python3.12 -B -m native_relational_qc.rqi check
python3.12 -B -m native_relational_qc.rqi simulate native_relational_qc/rqi_network.json
python3.12 -B -m native_relational_qc.rqi witness XX
python3.12 -B -m native_relational_qc.rqi witness IZ --task teleport
python3.12 -B -m native_relational_qc.rqi pilots native_relational_qc/rqi_network.json native_relational_qc/rqi_pilots.json
python3.12 -B -m native_relational_qc.rqi_star native_relational_qc/rqi_star.json
python3.12 -B -m unittest discover -s tests -p test_rqi.py
```

[Routing and circuits](rqi.py) · [Three-node circuit](rqi_star.py) · [Network](rqi_network.json) · [Three-node request](rqi_star.json) · [Pilot data](rqi_pilots.json) · [Frozen result](rqi_certificate.json) · [Tests](../tests/test_rqi.py)

## 1. The three-node result

Prepare a hub control (|0⟩ + exp(i k π/4)|1⟩)/√2 and two remote targets |0⟩. Each target shares one Bell resource with the hub. A random phase bit on each resource gives the joint table below, conditional on both resources arriving.

| Phase bits | 00 | 01 | 10 | 11 |
|---|---:|---:|---:|---:|
| Probability | 99/200 | 1/200 | 1/200 | 99/200 |

Each individual pair has Bell fidelity 1/2. Its marginal is the separable mixture of 00 and 11 computational states. Yet the *joint* resource retains entanglement. Two remote CNOTs produce the intended three-node GHZ state with **99% conditional fidelity**. At independent 90% herald rates, both pairs arrive in 81% of slots. Only the simulator has been tested.

**Proof.** By the remote-gate identity below, each phase bit adds Z to the same control. Both commute with both controlled operations. The final state is the GHZ superposition of 000 and 111 with phase index k + 4(z₁ XOR z₂) modulo eight. Odd parity yields an orthogonal state. Consequently F = P(00)+P(11) = (1+E[(-1)^(z₁+z₂)])/2. For m targets the same argument gives the even-parity probability. A perfectly shared phase bit cancels for an even number of targets. This exploits a shared error history supplied by the source model. Independent separable resources cannot supply this effect by local operations and classical messaging.

**Sharp ambiguity.** For marginal phase rates a,b, write t=P(11). The four nonnegative cells require max(0,a+b−1) ≤ t ≤ min(a,b), and each such t gives a distribution. Substitution into F=1−a−b+2t gives exactly [|1−a−b|, 1−|a−b|]. At a=b=1/2 every fidelity from zero to one is possible. Independence selects 1/2. The conventional joint calculation ties RQI at 99%. No controller can recover that result from those marginals alone.

The existing [relational calculator](relational_quantum_calculator.py) supplies the eight reference signatures, compatibility and minimum separating sets. The [dynamic backend](dynamic.py) executes all 32 phase and error branches with measurements and classical feedback. XXX and YXX give cosine and sine of the final phase, respectively. Together these separate all eight pure phases, while each individual query in the five-query bank has collisions. These are ensemble expectations on fresh copies. Branch identification in the simulation does not reveal a hidden label on a delivered specimen. For the mixed phase-only family, the projection of the two measured quadratures onto the target unit direction is 2F−1. Other errors require additional observables.

The offline request borrows disposable aliases from [SETU](https://github.com/Parveen117/Publications/blob/0a462cc3fb64910e3ffffdbee50d237378517faf/setu/README.md) and checks domain, endpoint identity, epoch and budget before the witness, inspired by the CELEXTRIX geometric integrity gate. No app credentials, user data, relay or website connections are used. These checks enforce internal agreement. They cannot authenticate a source or detect a wholly replayed session without an external current epoch. The declared joint law requires independent calibration. No positive decision is made with zero delivery.

## 2. End-to-end derivation

Use |β(x,z)⟩=(I ⊗ X^x Z^z)|Φ+⟩. A Pauli word lists one label per directed link in chronological order, with Y equal to XZ up to phase. All declared imperfections here are resource labels and heralded losses. Local gates, memories during a slot, readout and classical messages are ideal.

**Swaps and teleportation.** Contract an input |ψ⟩ and the first half of a perfect Bell pair with ⟨β(u,v)|. Expanding the two computational indices gives X^u Z^v |ψ⟩/2 up to phase. An error on the other half left-multiplies this vector. Correcting the outcome commutes through any such Pauli up to sign. Applying the identity to half of an existing pair and inducting gives the XOR of all labels on a path. The argument extends by linearity to inputs entangled with a reference. Each successful swap consumes the two local halves and sends two classical bits.

**Remote gate.** Let C and T denote data and a,b the two halves. Apply CNOT(C,a), measure a in Z, send bit m and apply X^m to b. For control value c the surviving b is c XOR x, with amplitude factor (-1)^(zc) up to a common phase. Apply CNOT(b,T), measure b in X, send bit n back and apply Z^n on C. The measurement phase (-1)^(n(c XOR x)) then becomes global. Thus the gate is Z_C^z X_T^x CNOT on every superposition. This consumes one end-to-end pair and two classical bits. Pair preparation gates in the ideal circuit stand for delivered resources. They do not assume a freely executable intersite data gate.

Nonidentity output Paulis have zero trace, hence orthogonal normalized Choi vectors to the ideal gate by the maximally entangled trace identity. Conditional process fidelity is p_I, as are Bell fidelity and teleportation process fidelity. Computational truth-table accuracy is p_I+p_Z and reverse X-basis accuracy is p_I+p_X. This is why a perfect classical truth table can conceal complete dephasing. [Remote gate context](https://arxiv.org/abs/quant-ph/0005101).

**Recognition.** The three correlations XX, ZZ, −YY of the final pair have signs (-1)^z, (-1)^x, (-1)^(x+z). Each sign multiplies under XOR. Average the product *inside* each correlated group, then multiply independent group averages. The four rows (1,±1,±1,±1) with last sign the product of the previous two are orthogonal of squared length four. Inverting this matrix recovers all four populations. A second implementation propagates the ordinary Bell probabilities by XOR convolution of group laws. Linearity proves equality, including correlated errors inside a group. Separate link summaries lose that information.

## 3. Matched service test

One slot reserves one attempt per edge on one simple path. Links independently herald with the probabilities in the third link column. Each intermediate Bell measurement independently succeeds with probability s. A length h path has rate product(link probabilities) × s^(h−1). Failure consumes the slot before data is touched. No storage between slots or retry of an unknown consumed state. A link probability includes detection once. The ordered noise group indices refer to zero-based link rows. Groups partition all links, independent of heralding. A group word distribution can encode arbitrarily correlated Pauli errors within that group.

Enumerate all simple paths up to the hop cap. Among paths meeting the task threshold choose the highest herald rate, then lexical order. Enumeration proves optimality for one static request under this objective. Slots reserve capacity even on failure. No contention, latency, queueing or clock-rate extrapolation is modeled. Simulator limits are 32 links, eight hops and 128 candidates.

All routes in the example use two elementary attempts, one swap reservation with s=1/2 and identical conditional gate hardware per slot. The same hidden world, slots and resources apply to every method. The marginal ablation discards correlations. The full conventional comparator retains exactly the same information as recognition.

| Selection rule | Chosen relay | Actual conditional process fidelity | Expected heralds in 100,000 service slots | Meets 95% |
|---|---|---:|---:|---|
| Highest rate | A | 50% | 45,125 | No |
| Independent-link model | B | 96% | 32,000 | Yes |
| Conventional joint model | C | 99% | 40,500 | Yes |
| Recognition signs | C | 99% | 40,500 | Yes |

These are expected heralds on a qualifying channel, not observed flawless operations. The 26.5625% improvement over B disappears against the full comparator. C has two 20% bit-flip marginals, with 19.5% simultaneous flips. Replacing the simultaneous flips by disjoint events preserves both marginals but gives 60% fidelity and moves the correct choice to B. No universal gain follows.

## 4. Can the route be selected without knowing the error law?

Use independent randomized pilot attempts. After heralding, prepare two local reference pairs, run the remote gate and test one uniformly chosen nonidentity stabilizer of the ideal four-qubit Choi state. Use fresh preparations. With qubit order C,T,Rc,Rt, conjugating the two reference pairs' generators by CNOT gives XXXI, ZZIZ, ZIZI and IXIX. Multiply them with the Pauli signs retained. Each test needs only local basis measurements and comparison of classical outcomes.

**Proof of admission bound.** The four commuting independent positive generators give a rank-one projector by multiplying (I+g)/2. Its expansion includes the identity and all fifteen signed products. For any common normalized conditional Choi state of fidelity F, average pass probability is (7+8F)/15. Thus for F at most 19/20 the pass probability is at most 73/75. Conditional on n heralds, iid sampling makes the pass count binomial. Coupling Bernoulli draws by shared uniforms shows its upper tail increases with success probability. The exact worst-null tail at the observed count is evaluated by integer recurrence and compared to α divided by the number of predeclared paths. A union bound controls any false admission by α, even after choosing among paths. An extra above-null screen only reduces admission. Display rounds p-values upward to trillionths. Missing values indicate the screen did not pass.

The fixture uses a fixed seed and 4,096 attempts per path before service, charging 24,576 elementary attempts and 12,288 swap reservations. C alone passes with 1,635 positive outcomes among 1,651 heralds. B's true 96% does not guarantee admission with finite data. This stage uses observed herald fractions and no error priors. A conventional stabilizer test using the same observations and rule makes the same decision. Model rates in section 3 are separate from finite pilot estimates.

The pilot file stores [pass, fail] per signed setting plus failed attempts. For new counts predeclare the same family, budget and threshold. The pilots command accepts a topology without noise_groups. It cannot verify honest sampling, calibration, epochs, no postselection or stable iid behavior. Decisions require trusted preparation and analysis, setting-independent heralding and a representative service channel. With drift, stop and recalibrate. The test bounds process fidelity under these assumptions, never certifies an individual unmeasured output. [Direct fidelity estimation](https://arxiv.org/abs/1104.4695).

The certificate regenerates the deterministic fixture and compares all outputs, including 48 two-link native circuits, 32 three-node branches, omitted-correction controls and an extra output fault. No log supplies independent evidence of hardware operation.
