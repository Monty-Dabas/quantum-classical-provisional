"""Local SETU / IEL / NRQC application."""
from pathlib import Path
import argparse
import subprocess
import sys
import zlib

from . import bootstrap, ledger, portable
from .codec import canonical, loads


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="cmd",required=True)
    setup=commands.add_parser("setup",help="Prepare pinned sibling sources and JS dependencies")
    setup.add_argument("--publications")
    setup.add_argument("--iel")
    app=commands.add_parser("serve",help="Start the local app")
    app.add_argument("--port",type=int,default=0)
    app.add_argument("--no-browser",action="store_true")
    send=commands.add_parser("send",help="Send a local test request")
    send.add_argument("request",type=Path)
    replay=commands.add_parser("replay",help="Recheck a downloaded proof against a retained head")
    replay.add_argument("file",type=Path)
    replay.add_argument("--head",required=True)
    pack=commands.add_parser("pack",help="Write an offline note file")
    pack.add_argument("request",type=Path)
    pack.add_argument("file",type=Path)
    unpack=commands.add_parser("unpack",help="Recover a note from a portable file and prior text")
    unpack.add_argument("file",type=Path)
    unpack.add_argument("before",type=Path)
    commands.add_parser("check",help="Rebuild the mathematical certificate")
    args=parser.parse_args()
    if args.cmd=="setup":
        return bootstrap.setup(args.publications,args.iel)
    if args.cmd=="serve":
        from .app import serve
        return serve(args.port,not args.no_browser)
    if args.cmd=="pack":
        data = portable.write_note(loads(args.request.read_bytes()))
        with args.file.open("xb") as out:
            out.write(data)
        return
    if args.cmd=="unpack":
        base=args.before.read_bytes()
        if len(base)>32000:
            raise ValueError("Prior note too large")
        text=portable.read_note(args.file.read_bytes(),base.decode())
        sys.stdout.buffer.write(text.encode())
        return
    if args.cmd=="send":
        result=ledger.run(loads(args.request.read_bytes()))
    elif args.cmd=="replay":
        report=ledger.replay_proof(loads(args.file.read_bytes()),args.head)
        result={"ok":True,"events":report["events"],"head":report["head"]}
    else:
        from .certificate import check
        result=check()
    print(canonical(result))


if __name__=="__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError,ValueError,TypeError,KeyError,IndexError,ArithmeticError,RecursionError,zlib.error,
            subprocess.SubprocessError) as e:
        sys.exit("FAIL: "+str(e))
