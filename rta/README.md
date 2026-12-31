# Relational Internet

**31 December — [RSE v0.2 modular reconciliation telemetry](crd_checkpoint/MODULAR_GRID.md).** Exact indexed numerical replay of 22 frozen repair-comparison byte differences, rank 22 and 23 occupied bins; matched direct ties, known-position synthetic repair control and identity negative control. No new wire savings or live protocol changes.

**Imagine an Internet where the information you already possess helps you communicate, and a result can travel with evidence you can check.** A teacher can distribute a small update to a shared lesson. A colleague can recover a changed note using an earlier copy. AI and public-service calculations can show which evidence supports a number and which reading is still missing.

The Relational Internet app lets you try these experiences today. Edit and send a note through local SETU clients, carry an offline revision to another device, explore simulated quantum-phase transport, and verify claims and receipts through Covariant IEL. The vision is trustworthy, resource-aware communication, including communities with intermittent connectivity. Network-wide savings, real quantum links and independent source authentication require separate evidence.

[Exact proofs](PROOFS.md) · [Calculator certificate](certificate.json) · [Measured exchanges](measurements.json) · [Tests](../tests/test_rta.py) · [Integration controls](integration_suite.py)

**[30 December — adaptive reconciliation](ADAPTIVE_RECONCILE.md).** The offline staged adapter retains the previously received moment prefix, asks only for deeper observations if needed, and uses trusted-digest-checked literal fallback. Across 22 synthetic cache transfers, 21,584 vs 22,042 modeled two-way application bytes; 14 lower, eight higher. Matched staged conventional syndrome coding ties. Not a live SETU deployment.

## Λ-return reconciliation — recover different stale copies with one target packet

The standalone file-mode extension uses balanced Λ returns and exact Hankel rank to repair fixed-length byte caches with up to a declared number of substitutions, without giving the sender each cache. One 104-byte packet recovered all 16 controlled 32,000-byte caches (up to 16 errors); a real RTA codec file also recovered at 16 receivers. [Proof, CLI and honest baseline comparisons](LAMBDA_RECONCILE.md) · [Exact replay](LAMBDA_RECONCILE_CERTIFICATE.json). Standard classical syndrome coding ties the measurement budget. It is now integrated into the SETU transport and Relational Internet GUI, using disposable local endpoints; not a measured remote link.

### Λ cache repair — actual SETU transport

Select **Λ cache repair** to compare one cache-independent packet across two receivers with raw and zlib, through pinned SETU. Fallback, ACKs, pairing and HTTP request/response body bytes are counted. The 32 KB two-cache run measured **49.90% total savings vs zlib** (87.20% excluding pairing); one forced fallback still saved 20.69%. The compressible negative control lost 0.11%. [Measured method, exact certificates and replay commands](LAMBDA_SETU.md). No WAN, hardware, or arbitrary-data savings claim.

## Start the desktop app

Run from the repository root in a checkout containing this directory. Use Python 3.12, Node.js 24.8 or later in the 24 series, and npm. The first setup downloads pinned files and npm dependencies. The SETU sessions and phase calculator run on the same computer. Offline note files can be carried to a separate device and reconstructed there with the browser receiver. No accounts, cloud backend or quantum hardware are required.

~~~sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install numpy==2.3.5
python -B -m rta setup
python -B -m rta check
python -B -m rta serve
~~~

On Windows use `py -3.12 -m venv .venv` then `.venv\Scripts\activate.bat` in Command Prompt for the first two commands. Keep the terminal open. If the browser does not open, visit the printed 127.0.0.1 address. Stop with Ctrl+C. The app runs from source or the wheel built from this checkout. The wheel also exposes the `rta` console command.

**Only use sample data.** The local history and proofs retain the inputs, including both versions of a note, in plaintext. Offline note files can contain the entire note. The local server has no user authentication. Use a private computer, keep the loopback binding and never expose it to a network.

### Try these two deliveries

1. Under **Shared note** change the meeting time, then choose **Send using SETU**. Inspect the recovered text, raw and selected sizes, receiver receipt and IEL head. Use the received note as the base for another edit. Clear the stored note and compare. The sender is assumed to know which earlier version is shared.
2. In **Phase lab** enter `17062435` and set the error control to 14, then 15, then 50. At these settings the logical body needs 8, 16 and 24 bits respectively. Each of four local endpoints sees its own projection. At 50 the sender uses literal labels. Values are hundredths of an expectation unit, independent of link error rates. The example readings are synthetic and generated before delivery from the target under the stated model.

**Replay log** recomputes the run. **JSON proof** exports its evidence. Retain the 64-character head separately to compare an export later. Recent sessions survive process restarts. History rows are previews until opened and rechecked. Local sessions live in `~/.rta-local/runs` by default. Set `RTA_HOME` to a private folder before setup to use a different location. Remove an unwanted session folder and its downloaded files after stopping the app.

### Carry a revision to another computer

Choose **Save earlier copy** before sending, then **Offline note file** on the result. Give the JSON update to a receiver who holds the exact earlier UTF-8 bytes. Choose **Download offline receiver** to save a standalone HTML page. The recipient opens that page locally, chooses the update and earlier text file, selects **Reconstruct & check**, and saves the recovered note. No Python or SETU server is required on the receiving device. A separately conveyed trusted SHA-256 can also be compared. The check record is unsigned; it does not establish identity or prove actual remote delivery. A missing final newline matters. The portable format carries either the full bytes or the common prefix and suffix lengths with the new middle, whichever makes the smaller packet. Its wrapper includes a result checksum. It has no SETU protection or proof of origin. It is a separate export whose size can differ from the in-app measurement.

~~~sh
python -B -m rta pack request.json update.json
python -B -m rta unpack update.json earlier.txt > recovered.txt
~~~

For the CLI instead of the offline HTML receiver, use this checkout and NumPy. Use a byte-preserving shell for redirection. Packing refuses to overwrite existing files. A sample request is `{"mode":"note","before":"Meet at 08:30","after":"Meet at 09:15"}`. A short note can be cheaper to send in full.

## Evidence before action

Open **Evidence before action** from the app. Choose a registered question and propose a value. The exact [Covariant IEL application gate](https://github.com/Parveen117/IEL-Information-Entropy-Ledger/blob/343299ca7ecaa84d58caf1017660dc7ba11ac415/covariant/APPLICATION_GATE.md) checks all compatible completions, returning a supported value, contradiction, request for evidence or inconsistent-source warning. The operator-provided example registry includes AI policy, grid, payment, education, network and climate cases. For example, a combined generation reading of 120 MW cannot identify site B, while an additional reading of 70 MW at site A makes 50 MW at site B forced. Download and replay either an exact claim receipt or a Relational Internet session proof against a head kept separately.

The upgrade downloads Covariant IEL into `deps-v2`. Existing `deps-v1` and session histories remain untouched. Replay still uses the unchanged IEL-1 core. The examples are synthetic exact evidence contracts, not field measurements.

## What actually runs

* [Native calculator](../native_relational_qc/relational_quantum_calculator.py) executes eight ideal three-site GHZ cases. [codec.py](codec.py) builds the local observation sets and transmits fixed-width pair colors. Every receiver uses the same axis across a pair. The common word is sent separately to each endpoint. For notes the sender measures raw UTF-8, zlib, a prefix/suffix edit and zlib with a shared dictionary, including the base reference when used.
* [SETU Mobile](https://github.com/Parveen117/Publications/tree/0a462cc3fb64910e3ffffdbee50d237378517faf/setu/mobile) runs the actual client, in-memory vault adapter, pairing, test HTTP relay, message path and RNKE receipts. [The bridge](setu.mjs) compares the pairing codes programmatically, checks duplicate suppression and sends an acknowledgement back through the paired clients. No production service or existing contact is touched.
* [Receiver worker](worker.py) runs in a separate Python process. Each call to the decoder takes only its own cache, session identifier and delivered packet. It has no raw comparison copy. The worker processes the four inputs in a batch. This is functional separation on a single host. Fresh comparison sessions start only after all replies.
* [IEL-1](https://github.com/Parveen117/IEL-Information-Entropy-Ledger/tree/343299ca7ecaa84d58caf1017660dc7ba11ac415) stores a request, encoding, one event per receiver and a result. [Typed replay](ledger.py) checks the native chain and snapshot, reconstruction, reply, event order, SETU receipt chain and path commitment. An internally consistent journal with a false derived answer fails replay. This is a local consistency check. Byte counters are recorded measurements. Independent identities, trusted timestamps and original ciphertext are outside that check.
* [Source manifest](deps/sources.json) fixes the upstream source digests. [Setup](bootstrap.py) checks these and uses the [npm lock](deps/package-lock.json). Alternatively pass `--publications ../Publications --iel ../IEL-Information-Entropy-Ledger` to setup with the two pinned LF checkouts. npm still needs installed or cached dependencies. The sibling repositories retain their license terms.

## What changed on the local relay

| Input | Selection | Raw packet → chosen bytes per recipient | Raw → selected encrypted submission bytes, all recipients |
|---|---|---:|---:|
| Short Hindi note | Raw | 65 → 65 | 5,433 → 5,433 |
| 297-byte note, no prior | zlib | 455 → 367 | 5,953 → 5,837 |
| Same note, stored prior | Edit | 455 → 135 | 5,953 → 5,529 |
| 128 phase labels, error 0 | 2 bits per pair | 121 → 81 | 22,020 → 21,812 |
| Same, error 0.15 | 4 bits per pair | 122 → 102 | 22,036 → 21,924 |
| Same, error 0.50 | Literal | 122 → 122 | 22,036 → 22,036 |

The stored-prior note also costs 156 packet bytes with dictionary compression and 367 with ordinary compression. The encrypted column measures serialized SETU submission JSON on the send path. Replies cost a further 5,469 bytes per receiver in these runs. Pairing, HTTP headers, polling, retries, obtaining the prior, the comparison run itself and audit storage are excluded. These are six local examples. No physical bit rate, advantage over an optimized alternative or general compression guarantee follows.

## Reproduce

~~~sh
python -B -m unittest discover -s tests -p test_rta.py -v
python -B -m unittest -v rta.integration_suite
python -B -m rta.benchmark
python -B -m rta send request.json
python -B -m rta replay proof.json --head YOUR_SEPARATELY_RETAINED_HEAD
~~~

A phase request is `{"mode":"phase","phases":"17062435","tolerance":14}`. Use 2–128 digits in pairs and integer tolerance 0–100. Each note is limited to 32,000 UTF-8 bytes. The benchmark writes to a temporary history and prints the measurements. The mathematical replay compares all 14,112 unordered pair checks at seven algebraic boundaries with the frozen certificate. The integration suite exercises real local delivery, duplicate rejection, tampered records, incorrect external heads, malformed origins and a fresh internally valid journal over an incorrect result.


**[31 December — Circular recognition checkpoint pilot](crd_checkpoint/README.md).** Exact relative additive checkpoints of declared categories, matched conventional omit-last comparison, negative controls and certificate. Counts of exact-repair and fallback outcomes in 22 existing synthetic transcript records. This is an additional telemetry checkpoint, not retransmission, packet reconstruction or a measured end-to-end byte saving. No physical energy saving claimed.
