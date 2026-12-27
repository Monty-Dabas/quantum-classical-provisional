# Relational Internet

Edit a note, deliver its revision through SETU, then use IEL to check what the recipient recovered. Or give four receivers different projections of the same sequence and see how little additional information they need. RTA is the finite Relational Transport Algebra used here.

[Exact proofs](PROOFS.md) · [Calculator certificate](certificate.json) · [Measured exchanges](measurements.json) · [Tests](../tests/test_rta.py) · [Integration controls](integration_test.py)

## Start the desktop app

Run from the repository root in a checkout containing this directory. Use Python 3.12, Node.js 24.8 or later in the 24 series, and npm. The first setup downloads pinned files and npm dependencies. All sessions thereafter run on the same computer. No accounts, phones, cloud backend or quantum hardware are required.

~~~sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install numpy==2.3.5
python -B -m rta setup
python -B -m rta check
python -B -m rta serve
~~~

On Windows use `py -3.12 -m venv .venv` then `.venv\Scripts\activate.bat` in Command Prompt for the first two commands. Keep the terminal open. If the browser does not open, visit the printed 127.0.0.1 address. Stop with Ctrl+C. The app runs from source and is separate from the nrqc wheel.

**Only use sample data.** The local history and proofs retain the inputs, including both versions of a note, in plaintext. Offline note files can contain the entire note. The local server has no user authentication. Use a private computer, keep the loopback binding and never expose it to a network.

### Try these two deliveries

1. Under **Shared note** change the meeting time, then choose **Send using SETU**. Inspect the recovered text, raw and selected sizes, receiver receipt and IEL head. Use the received note as the base for another edit. Clear the stored note and compare. The sender is assumed to know which earlier version is shared.
2. In **Phase lab** enter `17062435` and set the error control to 14, then 15, then 50. At these settings the logical body needs 8, 16 and 24 bits respectively. Each of four local endpoints sees its own projection. At 50 the sender uses literal labels. Values are hundredths of an expectation unit, independent of link error rates. The example readings are synthetic and generated before delivery from the target under the stated model.

**Replay log** recomputes the run. **JSON proof** exports its evidence. Retain the 64-character head separately to compare an export later. Recent sessions survive process restarts. History rows are previews until opened and rechecked. Local sessions live in `~/.rta-local/runs` by default. Set `RTA_HOME` to a private folder before setup to use a different location. Remove an unwanted session folder and its downloaded files after stopping the app.

### Carry a revision to another computer

Choose **Offline note file** on a note result. Give that file to a receiver who has the exact earlier UTF-8 bytes. A missing final newline matters. The portable format carries either the full bytes or the common prefix and suffix lengths with the new middle, whichever makes the smaller packet. Its wrapper includes a result checksum. It has no SETU protection or proof of origin. It is a separate export whose size can differ from the in-app measurement.

~~~sh
python -B -m rta pack request.json update.json
python -B -m rta unpack update.json earlier.txt > recovered.txt
~~~

The receiver needs only this checkout and NumPy for unpacking. Use a byte-preserving shell for redirection. Packing refuses to overwrite existing files. A sample request is `{"mode":"note","before":"Meet at 08:30","after":"Meet at 09:15"}`. A short note can be cheaper to send in full.

## What actually runs

* [Native calculator](../native_relational_qc/relational_quantum_calculator.py) executes eight ideal three-site GHZ cases. [codec.py](codec.py) builds the local observation sets and transmits fixed-width pair colors. Every receiver uses the same axis across a pair. The common word is sent separately to each endpoint. For notes the sender measures raw UTF-8, zlib, a prefix/suffix edit and zlib with a shared dictionary, including the base reference when used.
* [SETU Mobile](https://github.com/Parveen117/Publications/tree/0a462cc3fb64910e3ffffdbee50d237378517faf/setu/mobile) runs the actual client, in-memory vault adapter, pairing, test HTTP relay, message path and RNKE receipts. [The bridge](setu.mjs) compares the pairing codes programmatically, checks duplicate suppression and sends an acknowledgement back through the paired clients. No production service or existing contact is touched.
* [Receiver worker](worker.py) runs in a separate Python process. Each call to the decoder takes only its own cache, session identifier and delivered packet. It has no raw comparison copy. The worker processes the four inputs in a batch. This is functional separation on a single host. Fresh comparison sessions start only after all replies.
* [IEL-1](https://github.com/Parveen117/IEL-Information-Entropy-Ledger/tree/a58fb09bb07cd12552864bb65b62baac616a16c5) stores a request, encoding, one event per receiver and a result. [Typed replay](ledger.py) checks the native chain and snapshot, reconstruction, reply, event order, SETU receipt chain and path commitment. An internally consistent journal with a false derived answer fails replay. This is a local consistency check. Byte counters are recorded measurements. Independent identities, trusted timestamps and original ciphertext are outside that check.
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
python -B -m unittest -v rta.integration_test
python -B -m rta.benchmark
python -B -m rta send request.json
python -B -m rta replay proof.json --head YOUR_SEPARATELY_RETAINED_HEAD
~~~

A phase request is `{"mode":"phase","phases":"17062435","tolerance":14}`. Use 2–128 digits in pairs and integer tolerance 0–100. Each note is limited to 32,000 UTF-8 bytes. The benchmark writes to a temporary history and prints the measurements. The mathematical replay compares all 14,112 unordered pair checks at seven algebraic boundaries with the frozen certificate. The integration suite exercises real local delivery, duplicate rejection, tampered records, incorrect external heads, malformed origins and a fresh internally valid journal over an incorrect result.
