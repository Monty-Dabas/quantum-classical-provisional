"""Prepare pinned sibling modules outside the source tree, without modifying them."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
from tempfile import TemporaryDirectory
import json
import os
import shutil
import subprocess
from time import sleep

HERE = Path(__file__).resolve().parent
MOBILE = "0a462cc3fb64910e3ffffdbee50d237378517faf"
IEL = "343299ca7ecaa84d58caf1017660dc7ba11ac415"
PIN = {"mobile":f"Publications/{MOBILE}/setu/mobile", "iel":f"IEL-Information-Entropy-Ledger/{IEL}"}
FILES = json.loads((HERE/"deps/sources.json").read_text())
HOME = Path(os.environ.get("RTA_HOME", Path.home()/".rta-local")).expanduser().resolve()
DEPS = HOME/"deps-v2"


def validate(name, data):
    if sha256(data).hexdigest() != FILES[name]:
        raise ValueError(f"Unexpected source digest for {name}. Use the pinned checkout with LF endings.")


def fetch(root, name, sources):
    family, rel = name.split("/",1)
    if sources[family]:
        data = (Path(sources[family])/rel).read_bytes()
    else:
        url = f"https://raw.githubusercontent.com/Parveen117/{PIN[family]}/{rel}"
        for attempt in range(3):
            try:
                with urlopen(url, timeout=45) as res:
                    data = res.read()
                break
            except OSError:
                if attempt == 2:
                    raise
                sleep(1 + attempt)
    validate(name,data)
    target = root/name
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(data)


def verify(root=DEPS):
    if not root.is_dir():
        raise ValueError("First run python -m rta setup")
    for name in FILES:
        validate(name,(root/name).read_bytes())
    for f in ("package.json","package-lock.json"):
        if (root/"mobile"/f).read_bytes() != (HERE/"deps"/f).read_bytes():
            raise ValueError("Dependency lock mismatch")
    for name in ("rnke","setu-pq"):
        for key in FILES:
            if key.startswith("mobile/lib/"+name+"/"):
                validate(key,(root/"mobile/node_modules/@workspace"/key[11:]).read_bytes())


def setup(publications=None, iel=None):
    if DEPS.exists():
        verify()
        print(f"Already prepared {DEPS}")
        return
    npm = shutil.which("npm")
    if not npm or not shutil.which("node"):
        raise ValueError("Node 24.8+ and npm are required")
    sources = {"mobile": Path(publications)/"setu/mobile" if publications else None,
               "iel":iel}
    HOME.mkdir(mode=0o700,parents=True,exist_ok=True)
    with TemporaryDirectory(dir=HOME) as tmp:
        root = Path(tmp)/"deps"
        print("Checking pinned SETU and IEL sources...",flush=True)
        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(lambda name: fetch(root,name,sources),FILES))
        mobile = root/"mobile"
        for f in ("package.json","package-lock.json"):
            shutil.copyfile(HERE/"deps"/f,mobile/f)
        subprocess.run([npm,"ci","--ignore-scripts","--no-audit","--no-fund"],
                       cwd=mobile,check=True,timeout=240)
        for name in ("rnke","setu-pq"):
            shutil.copytree(mobile/"lib"/name,mobile/"node_modules/@workspace"/name)
        verify(root)
        subprocess.run(["node","--import","tsx","--test","tests/local-relay.test.ts"],
                       cwd=mobile,check=True,timeout=90)
        root.rename(DEPS)
    print(f"Ready at {DEPS}")
