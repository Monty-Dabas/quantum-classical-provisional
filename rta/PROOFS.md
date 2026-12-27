# RTA · Which distinction still has to travel?

Here RTA means Relational Transport Algebra. We derive a finite, one-way transport problem from [EMK cut topology](https://github.com/Parveen117/Publications/blob/0a462cc3fb64910e3ffffdbee50d237378517faf/EMK_CUT_TOPOLOGY.md), [recognition residue calculus](https://github.com/Parveen117/Recognition-Kernel-Framework/blob/main/RECOGNITION_RESIDUE_CALCULUS.md) and the [distinction between a detector witness and a discrete repair budget](https://github.com/Parveen117/Publications/blob/0a462cc3fb64910e3ffffdbee50d237378517faf/papers/information-invariance-corrected/CROSS_CUT_COST.md). The graph below is the conventional zero-error coding representation of this finite construction. We make no priority claim for graph coloring or delta compression.

## RTA-1 · From a cut to a demand

Fix a nonempty finite source $X$. Receiver $r$ needs $h_r(x)$ and can see any $y\in O_r(x)$, where each nonempty set of readings is declared before encoding. For an exact cut $O_r(x)=\{c_r(x)\}$, the visible quotient identifies $x,x'$ when their readings agree. The missing distinctions for that receiver are precisely

$$D_r=\{(x,x') : O_r(x)\cap O_r(x')\ne\varnothing,\ h_r(x)\ne h_r(x')\}.$$

Indeed, at reading $y$ the surviving targets are $\{h_r(x): y\in O_r(x)\}$. Two distinct surviving targets witness a pair in $D_r$, and every pair in $D_r$ supplies such a reading. With noise, overlap need not be transitive. Taking its transitive closure would change the problem.

For the linear case on a finite-dimensional inner product space let $P+Q=I$ be complementary orthogonal projections. A transport $U$ followed by a destination cut $P'$ gives $P'Ux=P'UPx+P'UQx$. If the receiver knows $Px$, the second term is the correction needed for this target. Inserting $P'+Q'=I$ in a second transport gives
$P''VUP=P''VP'UP+P''VQ'UP$.
The second term is the exact intermediate seam contribution. For a finite list of inputs indistinguishable under $P$, unequal projected corrections give exactly the pairs in $D_r$ for target $P'U$. The finite relation formulation extends this test to non-linear readings without assuming that the packet is a vector or a physical curvature.

## RTA-2 · Necessary and sufficient transport law

A sender knowing $x$ emits a single common word $f(x)$, with no feedback. All receivers reconstruct exactly for every admissible reading **if and only if**

$$\ker f\ \cap\ \bigcup_r D_r =\varnothing,\qquad \ker f=\{(x,x'):f(x)=f(x')\}.$$

**Proof.** If an intersection exists then one receiver sees identical inputs for two different answers. Conversely, for a received word and observation intersect the word fibre with the observation fibre. On every nonempty intersection the target is constant by the displayed condition. Return that value and reject empty intersections. This proves sufficiency. A message class is therefore an independent set in the graph $G$ with edges $\bigcup_rD_r$. Partitioning into the fewest classes is exactly proper coloring, hence the minimum fixed binary width is $\lceil\log_2\chi(G)\rceil$. A maximum individual fibre size alone can underestimate this cost.

**Composition and monotonicity.** A first message $g$ leaves demand $D_r\cap\ker g$. A second message $f$ leaves $D_r\cap\ker g\cap\ker f$, since equality of a pair is equality in both components. Enlarging observation sets can only add edges. Refining a deterministic cut can only remove edges. Thus the optimal width is monotone in these directions. Zero bits suffice precisely when every observation fibre has a unique target. A receiver with no information and identity target forces the complete graph.

## RTA-3 · Four cuts of the native phase family

The [calculator](../native_relational_qc/relational_quantum_calculator.py) prepares $(|000\rangle+e^{ij\pi/4}|111\rangle)/\sqrt2$ for $j=0,\ldots,7$. The product $X^{\otimes3}$ interchanges the two basis words. Taking the inner product gives $\cos(j\pi/4)$. Rotating the first factor to $\cos(r\pi/4)X+\sin(r\pi/4)Y$ gives

$$c_r(j)=\cos((j-r)\pi/4),\qquad r=0,1,2,3.$$

The implementation obtains these by shifting the calculator's phase index and checks all eight exact signatures against the analytic expressions. The test uses synthetic local expectation values, never a claim that an unknown label can be read from one specimen.

At zero error, distinct phases collide for receiver $r$ exactly when $j+j'=2r\bmod8$. Every pair of the same parity collides for one receiver. Opposite parities never collide. The resulting two disjoint four-cliques require four words, attained by $\lfloor j/2\rfloor$. One phase costs **two bits** although each receiver has at most two candidates.

## RTA-4 · Paired transport and the exact noise thresholds

Each receiver retains the **same axis** across two positions. The two readings may independently deviate from their true expectations by any amount in $[-\epsilon,\epsilon]$, including both endpoints. All receivers need the ordered pair. There is no side channel in packet size, timing or choice of receiver. For fixed-width common words the exact optimum is

$$b_2(\epsilon)=\begin{cases}
2 & 0\le\epsilon<(1-1/\sqrt2)/2,\\
4 & (1-1/\sqrt2)/2\le\epsilon<1/2,\\
6 & 1/2\le\epsilon .
\end{cases}$$

**Upper bounds.** Write $j=2a+p,\ k=2b+q$ with parity bits $p,q$. Let $T=(0,2,3,1)$ in input order. Send $L=a\operatorname{xor}(T(b)\ \text{if }p=q\text{ else }b)$. This is a two-bit word. For the middle regime send $p,q,L$. For the high regime send $j,k$ directly.

Here is a finite verification of the two-bit construction. The minimum nonzero gap in the projection alphabet $\{-1,-s,0,s,1\}$ for $s=1/\sqrt2$ is $1-s$. Below the first threshold, only equal projections can overlap. The rows of the left table list the eight words $L$ in increasing column order. The right table lists non-singleton fibres, writing 17 for $\{1,7\}$.

~~~text
j    k=01234567           axis   doubletons    singletons
0      00213213            0      17 26 35       0 4
1      00122331            1      02 37 46       1 5
2      11302302            2      13 04 57       2 6
3      11033220            3      24 15 06       3 7
4      22031031
5      22300113
6      33120120
7      33211002
~~~

For each of the four axes take the three listed row doubletons and three listed column doubletons. Each of the nine rectangles has the four digits 0,1,2,3 once each. For a singleton on one side, distinctions on the other follow because parity is constant on a fibre and both $T$ and XOR with a fixed word are permutations. This checks every fibre product. In the middle regime, after parity is sent, distinct projected values of a fixed parity on a fixed axis are separated by at least 1. Thus $2\epsilon<1$ reduces to the same rectangles. Literal transmission works for all errors.

**Lower bounds.** Axis zero confuses $\{1,7\}^2$ even at zero error. At the first threshold it confuses $\{0,1,7\}^2$ at the common coordinate reading $(1+s)/2$. The resulting clique sizes 4 and 9 force at least 2 and 4 bits. At error $1/2$ the 25 pairs in $\{0,1,2,6,7\}^2$ all admit reading $(1/2,1/2)$ on axis zero. Each pair with $j=k\bmod4$ is adjacent to every *other* pair, since some axis gives both coordinates zero and every other projection lies within 1 of zero. The closed intervals therefore overlap in each coordinate on that axis. These 16 universal vertices include seven already among the 25. The union has size 34, forcing six bits. Monotonicity extends the bounds. The proof determines fixed binary width, without claiming that 16 and 64 are the minimum color counts.

**When the gain disappears.** If receivers can use any independent axis pair, all 16 even-even pairs form a clique already at zero error, since each coordinate collision can select its own axis. Four bits suffice by separate coding. With no prior readings at all, 64 pairs force six bits. A sender cannot create the assumed receiver knowledge for free.

## RTA-5 · Exact replay and application invariants

[certificate.py](certificate.py) enumerates all $\binom{64}{2}=2016$ candidate edges at the seven possible half-distances $0,(1-s)/2,s/2,1/2,s,(1+s)/2,1$. Membership changes only at these boundaries by closed interval intersection. The certificate checks all edges against the coloring and all pairs in each lower-bound clique, using exact rational coefficients in $\mathbb Q(\sqrt2)$. Squaring magnitudes with signs handled separately determines order. The [frozen certificate](certificate.json) and [controls](../tests/test_rta.py) are reproducible. The 14,112 pair comparisons cover all real radii, including boundaries.

For notes write old and new UTF-8 byte strings as $A=PUS$ and $B=PVS$ with disjoint prefix and suffix spans in each string. The packet carries the two lengths and $V$, with a base digest. Copying the first and last declared bytes of the same $A$ around $V$ gives $B$ exactly, including edits inside multibyte sequences. Decode UTF-8 only after reassembly. The digest is a practical base check. The equality proof assumes the actual prior bytes agree. Selecting the smallest serialized candidate, including the raw candidate, bounds packet length by the raw packet length. This says nothing about optimal compression or total network traffic.

IEL replays the transitions from a fixed initial state. Recomputing the packet, each reconstruction, reply and summary and requiring event equality at each index forces agreement with the deterministic calculation by induction. The tests also construct an internally valid ledger containing a wrong derived result. It passes ordinary ledger verification and fails typed replay. An independently retained head detects replacement with another head. Local replay cannot establish authorship, a trusted clock, a physically independent observer, original ciphertext length or a remote delivery. Receipt checks and byte counts are local software evidence.
