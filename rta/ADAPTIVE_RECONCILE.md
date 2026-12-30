# Adaptive nested reconciliation — request only the missing return depth

30 December 2026 · Local classical file protocol model. Uses the existing [29 December balanced Laurent-return codec](LAMBDA_RECONCILE.md) unchanged, with its frozen real-source fixture. This specializes adaptive recognition and the P3 stopping principle (see [cross-repository mathematical audit](https://github.com/Monty-Dabas/IEL-Information-Entropy-Ledger/blob/c8eeb86bef3bc694617f63fdf70eca21a29811f9/covariant/DEC30_APPLICATION_UPGRADES.md)) to the actual nested finite-field observation bank. No live SETU, sockets, authentication or quantum link is changed. The adapter requires an independently trusted target digest; a digest inside an untrusted message is not origin authentication.

## Construction and guarantee

The existing codec's first 2d rows for depth d are the exact prefix of the maximum-depth 2k balanced return bank. The frozen proof shows that a cache with t≤d arbitrary substitutions is recoverable by d, while more discrepancies may defy that guarantee. The new receiver starts with a 40-byte descriptor (magic, length, max depth, trusted digest). If the cache already matches the digest, send one-byte ACK and no syndrome. Otherwise request depths 1,2,4,...,k (last stage clamped to k). Each request is one byte and response is a two-byte start/end descriptor plus only the missing 4(d−previous) bytes. Accumulate the body and reconstruct an ordinary LTR1 prefix packet; use the actual existing decoder including all exact syndrome checks, byte-range check and trusted digest. Success sends one-byte ACK; failure at max depth or length mismatch sends one-byte full request, then two-byte fallback marker and literal target, verified against the trusted digest before acceptance. This is an offline two-way application transcript, with every modeled descriptor/request/reply counted. It does not implement independent transport authentication, corruption recovery framing or loss/retransmission.

For 0<t≤k, the first stage at least t suffices by the old exact sparse theorem; no earlier success can decode more than its stated budget unless digest equality is violated. Conceptually all lower-order recognized distinctions are retained between stages. For t>k, use the verified full fallback, not an unjustified decoded result. The count assumes no dropped frames and no digest collisions. For a success at depth d after s stages, total bytes are 41+4d+3s; a digest-only match costs 41. One-shot k costs 41+4k. Thus staged transfer is smaller iff 4(k−d)>3s and can be worse close to budget. These are exact application bytes, not rate, latency or time. The existing decoder recomputes local moments and the sender precomputes the max bank; no processing-efficiency claim.

## Matched synthetic cache experiment

The existing frozen 7,812 byte actual RTA codec snapshot (SHA-256 52c4906762c33b0e66ffe0f235c9f60c1df0a812998b5c3935569433595b2d47) and a 2,048 byte seeded high-entropy target each receive 11 deliberately chosen synthetic cache distances. Same 16-error budget, identical trusted digest and same fallback rule for one-shot and staged repair. Every target was recovered, including over-budget fallback.

| Substitutions | Staged bytes (success) | Fixed bytes |
|---:|---:|---:|
| 0 | 41 | 105 |
| 1 | 48 | 105 |
| 2 | 55 | 105 |
| 3–4 | 66 | 105 |
| 5–8 | 85 | 105 |
| 10–16 | 120 | 105 |

Over-budget fallback costs 15 extra bytes with staging compared with fixed. Aggregate of 22 cases: 21,584 vs 22,042 bytes (2.078% fewer); 14 fewer, 8 more. Two additional length mismatch controls use full fallback without sparse attempts. Conventional exact Laurent syndrome calculation independently matches the existing codec at all nested depths for both targets. Conventional staged syndrome coding with the very same descriptor schedule and retained moment prefix has exactly the same byte cost; no coding-theory advantage over that matched implementation is asserted. The observed improvement is a profile-dependent comparison against fixed-depth delivery, not live network savings. Dynamic selection of a depth schedule should use authorized real cache/error traces and account for round trips, retransmissions, encryption overhead and sender/receiver processing. The next SETU integration must authenticate the descriptor and all fragments, bind requests to the exact target and retain safe fallback.

    python -B -m unittest rta.test_adaptive_reconcile
    python -OB -m unittest rta.test_adaptive_reconcile

[Implementation](adaptive_reconcile.py) · [Exact transcript certificate](ADAPTIVE_RECONCILE_CERTIFICATE.json).
