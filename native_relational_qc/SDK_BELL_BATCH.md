# SDK migration audit: fixed-word ideal Bell batch (1 January 2027)

Monty. Existing quantum baseline `358636aacf890845ed991e21bc1bd4917180b0c3`;
merged SDK review release `dfcad07a65ca6045b7a597bc0ed83cd7b76f12c7`
(1.0.0rc1). The existing pinned canonical core bytes remain unchanged.
This is an application optimization, not a theorem, certificate, QPU
acquisition, new simulator, or a general quantum speed advantage.

## Admission policy

The old single-record `native_relational_qc.adaptive_bell_memory.recognize`,
legacy CLI, archived replays and each acquisition callback stay unchanged.
Use the following **opt-in** batch interface when the requested fixed future
word and seed bank repeat across preparations:

```python
from native_relational_qc.sdk_bell_readout import recognize_batch
from native_relational_qc.bell_memory import signatures

preps = ["" if p=="id" else p for p in signatures()]
result = recognize_batch(["XX","ZZ"], preps, "hs"*16,
                         rkf_checkout="/path/to/merged-sdk-checkout")
print(result["backend"], result["records"][0])
```

The admitted performance class is explicitly restricted to ordered seed
`["XX","ZZ"]`, both H/S actions, 24–256 preparations and a fixed 32–64 action
word. The threshold is a conservative engineering policy from the measured
cases, not a speed guarantee for every word or preparation. Other batches
run the existing single-record PDRC path, with no SDK import. The interface
rejects malformed or undeclared gates and invalid preparations before
acquisition. A different word or seed requires recompilation.

A chosen bank is still the minimum **all-future** bank of the original PDRC
contract; the plan's order and cost are unchanged. That plan is compiled
once on the fixed catalog. Each preparation creates its own native ideal
circuit, and the original stabilizer expectation function is called for
each selected observation on every record. The network enforces exact typed
image consistency. No initial values or whole output records are cached.
The SDK then compiles a fixed-word readout on this actual acquired bank,
rather than rederiving and evolving the retained state per record. The full
legacy per-record output (including observations, expectation count,
retained rank and original engine revision) is preserved. The outer result
separately names the actual backend and SDK revision. No new read settings,
physical values, release authority or credentials.

The SDK facade and its manifest are source-byte pinned in the adapter in
addition to the existing ten-file canonical-engine manifest. Only a
trusted checkout of the merged SDK revision (or exact same source bytes)
is admitted; hashes are source consistency checks, not authentication.

## Matched benchmark

Five alternating repetitions per arm, warmup, setup/plan/import-source
checks, native ideal circuit preparation, all observation requests,
exact readout and returned records included. Three arms:

1. Existing production `recognize` called per record.
2. Strong matched batch baseline: existing core plans once; precompiles
   the same source-to-purpose transfer and evolves the state per word.
3. SDK fixed-word batch: same bank, same native acquisition, same complete
   exact report, no hidden work omitted.

Independent native preparation of each full future word validates the
requested expectations outside the timed region. This is a local ideal
calculation, no physical shots or quantum hardware. Values below are
milliseconds (median), not time thresholds for CI.

| Workload | Existing | Matched precompiled forward | SDK candidate | Decision |
| --- | ---: | ---: | ---: | --- |
| 1 record, 1 action, ZZ | 3.318 | 3.920 | 4.549 | keep existing |
| 24 records, 3 actions, ZZ | 116.262 | 43.925 | 43.677 | SDK/forward tie; no migration |
| 24 records, 32 actions, XX+ZZ | 301.248 | 67.943 | 54.354 | admit SDK batch |
| 48 records, 64 actions, XX+ZZ | 477.974 | 104.232 | 92.831 | admit SDK batch |

The 48-record case repeats the entire 24-state ideal orbit twice, with
288 separate exact stabilizer expectation requests in **each** timed arm.
SDK is 5.15x faster than the original repeated per-record interface and
1.12x faster (10.9% lower time) than the strong matched precompiled forward
batch in the confirming run. The first independent timing series was
676.894 / 155.786 / 139.170 ms, likewise about 4.86x versus legacy and 1.12x
versus matched forward. Most of the total gain is **reuse of compilation
and planning**; the additional speed versus the precompiled comparator
isolates use of the fixed-word query. The short one-record case loses and
the short batch ties; do not claim a universal speedup. Short candidate
timings are audit-only, and the published router falls back to the old
PDRC interface. See raw [initial](sdk_bell_benchmark_initial.json) and
[confirming](sdk_bell_benchmark.json) measurements (every sample).

Four focused test methods passed on Python 3.12 in normal and optimized
execution. Both noncommuting long words and all 24 states have complete
legacy report and independent native equality, plus forward comparator,
fall-back and refusal checks. Reproduce with:

```sh
NRQC_SDK_ROOT=/path/to/merged-sdk-checkout python3.12 -B -m unittest native_relational_qc.test_sdk_bell_readout
NRQC_SDK_ROOT=/path/to/merged-sdk-checkout python3.12 -OB -m unittest native_relational_qc.test_sdk_bell_readout
python3.12 -B -m native_relational_qc.sdk_bell_benchmark --rkf-checkout /path/to/merged-sdk-checkout --out benchmark-local.json
```

Original [adaptive Bell memory](ADAPTIVE_BELL_MEMORY.md) and its frozen
certificate are not modified; no new certificate or general-purpose
calculator migration. No hardware, RAM, QPU runtime, energy, or general
circuit performance claim. Existing repository patent and review notices
remain in force.
