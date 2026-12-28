# Λ cache repair on real SETU transport

**29 December 2026.** A local, executable Relational Internet application of the [Λ-return theorem](LAMBDA_RECONCILE.md). A fixed-length target has different local views at different receivers. The sender generates one sparse reconciliation packet from the target and declared repair budget, not the receivers' individual priors. A receiver independently checks its recovered bytes against the digest inside the SETU-protected envelope.

The app calls the actual pinned SETU Mobile v2 pairing client, relay, ratchet, recognition path and receipt chain over HTTP on loopback. It uses disposable paired endpoints; the upstream mobile source remains unchanged. This is not a deployed WAN service, native mobile UI release, or quantum channel.

## Protocol and guarantee

For each UTF-8 target of 2–32,000 bytes and declared budget k ≤ min(64, floor(N/2)), the sender computes 2k balanced field moments and SHA-256; the existing exact finite-field proof gives unique recovery for same-length caches within k byte substitutions. The payload has 40+4k bytes before the common transport envelope. No exact sender-side prior is needed. Arbitrary insertions/deletions and excess substitutions have no sparse guarantee.

1. Send the Λ envelope via the real SETU session.
2. A separate Python receiver process sees only its cache, session identifier and decrypted envelope. It verifies the target digest. On failure it returns NACK, never an asserted repair.
3. The NACK is itself sent back through SETU. Send the smaller full raw or zlib envelope and require an exact verified ACK. The original pairing and both receive-side certificate chains are preserved.
4. Independently pair raw and zlib comparison sessions and require both to deliver and acknowledge the same target. Baselines use the same sender information, envelope, transport, receiver count, and reply procedure. All three methods count setup and message exchange.

The fallback selection uses packet size, not measured traffic or receiver contents. The Λ experiment deliberately attempts repair first, even if zlib is smaller. There is no universal savings guarantee, no authentication from SHA-256 alone, and no new information-theoretic coding advantage: the [matched conventional sparse syndrome baseline](LAMBDA_RECONCILE.md) has the same 2k-field-symbol budget. Equal-sized syndrome packets can use the same transport; raw and zlib are full-payload comparators, not the strongest possible cache-aware methods. A sender with each exact prior could use conventional delta/dictionary coding instead.

## Frozen measured traffic

Request and response **body bytes** observed at the pinned HTTP client's fetch boundary against its real loopback relay; the response body is read from a clone of the actual response. The relay is uncompressed HTTP. The instrumentation verifies that the actual send body count equals the SETU JSON submission counter. Includes pairing setup, encrypted submit, poll response, ACK, NACK and fallback, including historical records returned during polling. Excludes HTTP headers, TCP/IP, TLS, link framing, retransmissions below HTTP, and WAN measurements. Each method gets new independent sessions. No latency, throughput, energy or quantum claim.

| Workload | Λ exchange | Raw exchange | zlib exchange | Λ total | Raw total | zlib total |
|---|---:|---:|---:|---:|---:|---:|
| 32,000 ASCII bytes, two sparse caches (16 and 12 substitutions) | 27,628 | 254,428 | 215,772 | 188,904 | 415,704 | 377,048 |
| Same target, one sparse and one wrong-length cache | 137,764 | 254,428 | 215,772 | 299,040 | 415,704 | 377,048 |
| Pinned RTA source file, 12 substitutions | 13,806 | 41,206 | 24,454 | 94,444 | 121,844 | 105,092 |
| 1,000-byte compressible control, one substitution | 13,606 | 16,990 | 13,502 | 94,244 | 97,628 | 94,140 |

Exchange savings vs zlib: 87.20%, 36.15%, 43.54%, −0.77%. Including setup: 49.90%, 20.69%, 10.13%, −0.11%. Two-pair setup was 161,276 bytes per method; single-pair setup 80,638. Initial application envelope on the 32 KB target: 270 bytes Λ (104-byte inner packet), 42,795 raw, 35,547 zlib. These are observed sample results, not asymptotic guarantees or repeatable network byte constants. Random IDs and implementation versions can change future measurements.

## Run and replay

From repository root with Python 3.12, Node 24.24.0 and numpy 2.3.5:

```sh
python -m pip install numpy==2.3.5
python -B -m rta setup
python -B -m rta serve
# Select “Λ cache repair” in the Relational Internet GUI.
python -B -m rta.lambda_network_benchmark rta/lambda_network_certs --verify
python -B -m rta.lambda_network_benchmark /tmp/fresh-lambda
python -B -m rta.lambda_network_benchmark /tmp/fresh-lambda --verify
python -B -m unittest -v rta.lambda_network_suite rta.integration_suite
```

[Exact measurements and IEL heads](lambda_network_certs/summary.json). Each proof in the same directory is a base64-encoded XZ-compressed JSON file, decoded by the replay script; it includes the public/synthetic input, receipt transitions, HTTP observations, and recorded totals. Replay recomputes the sparse correction, fallback decision, full-message decoding, packet sizes, exact integer accounting, IEL transition chain, and SETU receipt chains. It rejects changed counters that disagree with submission bytes, removed fallbacks, incorrect receipt links and altered committed data. The retained head is an integrity checkpoint, not third-party evidence of external delivery; HTTP counters are local observations, not independently authenticated packet captures. An adversary who controls measurement and replacement of the entire checkpoint is outside this certificate's trust model. Do not publish private data: GUI local history and proofs hold plaintext caches and target.

## Next validation gate

Run the same pre-registered workload and comparable conventional receiver-assisted schemes (including matched syndrome coding) between physical devices, record headers/link bytes, loss and latency, amortize pairing over repeated exchanges, and evaluate selection policies on independent workloads. This milestone establishes the actual local application path, not a production Internet performance claim.
