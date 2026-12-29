"""Replayable loopback measurements. No simulated byte counts."""
import argparse
import lzma
from base64 import b64encode, b64decode
from pathlib import Path
from tempfile import TemporaryDirectory
from random import Random
from .codec import canonical, loads, require
from . import ledger


def fixture():
    rng = Random(2829)
    target = "".join(chr(rng.randrange(33, 127)) for _ in range(32000))
    def stale(text, count, seed):
        r = Random(seed)
        buf = list(text)
        for pos in r.sample([i for i, c in enumerate(buf) if ord(c)<128], count):
            buf[pos] = "!" if buf[pos] != "!" else "?"
        return "".join(buf)
    source = Path(__file__).with_name("lambda_reconcile_fixture.txt").read_text(encoding="utf8")
    return [
        ("32KB ASCII sparse", dict(mode="lambda", after=target, budget=16,
                                 caches=[stale(target, 16, 1), stale(target, 12, 2)])),
        ("32KB ASCII fallback", dict(mode="lambda", after=target, budget=16,
                                    caches=[stale(target, 16, 1), target[:-1]])),
        ("RTA source sparse", dict(mode="lambda", after=source, budget=16,
                                  caches=[stale(source, 12, 3)])),
        ("compressible control", dict(mode="lambda", after="abcde"*200, budget=2,
                                     caches=["X"+("abcde"*200)[1:]])),
    ]


def measure(directory):
    directory.mkdir(parents=True, exist_ok=True)
    summary = {}
    with TemporaryDirectory() as d:
        root = Path(d)
        for name, req in fixture():
            report = ledger.run(req, root)
            proof, replayed = ledger.get(report["id"], root)
            require(report == replayed, "Replay mismatch")
            file = name.replace(" ", "_") + ".json.xz.b64"
            (directory/file).write_text(b64encode(lzma.compress(canonical(proof).encode(), preset=6)).decode()+"\n", encoding="ascii")
            summary[name] = {"proof": file, "head": report["head"],
                             "packets": report["candidates"], "network": report["network"]}
    (directory/"summary.json").write_text(canonical(summary)+"\n", encoding="utf8")
    return summary


def verify(directory):
    summary = loads((directory/"summary.json").read_bytes())
    require(set(summary) == {name for name, _ in fixture()}, "Unexpected benchmark cases")
    for name, req in fixture():
        row = summary[name]
        require(row["proof"] == name.replace(" ", "_")+".json.xz.b64", "Unexpected proof path")
        proof = loads(lzma.decompress(b64decode((directory/row["proof"]).read_bytes().strip(), validate=True)))
        require(proof["records"][0]["tau"]["payload"]["input"] == req, "Benchmark fixture mismatch")
        report = ledger.replay_proof(proof, row["head"])
        require(report["network"] == row["network"] and report["candidates"] == row["packets"],
                "Recorded measurements disagree")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    print(canonical(verify(args.directory) if args.verify else measure(args.directory)))
