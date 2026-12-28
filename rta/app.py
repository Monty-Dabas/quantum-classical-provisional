"""Local application server. No site publication or LAN listener."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import BoundedSemaphore
import re
import subprocess
import webbrowser
import zlib

from . import bootstrap, ledger, portable, evidence
from .codec import canonical, loads, require

WEB = bootstrap.HERE/"web/index.html"
RUN = re.compile(r"/api/(run|proof|replay|portable)/([a-f0-9]{32})")
LIMIT = BoundedSemaphore(2)


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def reply(self,status,body,mime="application/json",filename=None):
        if type(body) is not bytes:
            body = canonical(body).encode()
        self.send_response(status)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                         "img-src 'self' data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Length",str(len(body)))
        if filename:
            self.send_header("Content-Disposition",f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def handle_api(self):
        authority = "127.0.0.1:"+str(self.server.server_port)
        if self.headers.get("Host") != authority or self.headers.get("Sec-Fetch-Site") == "cross-site":
            return self.reply(403,{"error":"Use the local application URL."})
        if self.command == "POST":
            if self.headers.get("Origin") != "http://"+authority:
                return self.reply(403,{"error":"Use the local application form."})
            require(self.headers.get_content_type()=="application/json","Expected JSON")
            size = int(self.headers.get("Content-Length","0"))
            require(0<size<=(2000000 if self.path == "/api/proof/verify" else 400000),"Invalid request size")
            request = loads(self.rfile.read(size))
            if self.path == "/api/send":
                return self.reply(200,ledger.run(request))
            if self.path == "/api/evidence/evaluate":
                return self.reply(200,evidence.evaluate(request))
            if self.path == "/api/evidence/replay":
                evidence.replay(request)
                return self.reply(200,{"ok":True})
            if self.path == "/api/proof/verify":
                require(type(request) is dict and set(request)=={"proof","head"}
                        and type(request["head"]) is str and ledger.HEAD.fullmatch(request["head"]),
                        "Expected proof and independently retained head")
                result = ledger.replay_proof(request["proof"],request["head"])
                return self.reply(200,{"ok":True,"events":result["events"],"head":result["head"]})
            require(request=={},"Unexpected fields")
        elif self.path == "/":
            return self.reply(200,WEB.read_bytes(),"text/html")
        elif self.path == "/evidence":
            return self.reply(200,(WEB.parent/"evidence.html").read_bytes(),"text/html")
        elif self.path == "/receive":
            return self.reply(200,(WEB.parent/"receive.html").read_bytes(),"text/html")
        elif self.path == "/receive/download":
            return self.reply(200,(WEB.parent/"receive.html").read_bytes(),"text/html",filename="Relational_Internet_Receiver.html")
        elif self.path == "/api/evidence/cases":
            return self.reply(200,{"cases":evidence.cases()})
        elif self.path == "/api/history":
            return self.reply(200,{"runs":ledger.history()})
        elif self.path == "/favicon.ico":
            return self.reply(204,b"")
        match = RUN.fullmatch(self.path)
        if match and ((match[1]=="replay")== (self.command=="POST")):
            op,sid = match.groups()
            proof,report = ledger.get(sid)
            if op=="portable":
                req = proof["records"][0]["tau"]["payload"]["input"]
                return self.reply(200,portable.write_note(req,sid),filename=f"Note-{sid}.json")
            if op=="proof":
                return self.reply(200,proof,filename=f"RTA-{sid}.json")
            if op=="replay":
                return self.reply(200,{"ok":True,"head":report["head"],"events":report["events"]})
            return self.reply(200,report)
        self.reply(404,{"error":"Unknown request"})

    def do_GET(self):
        self.connection.settimeout(120)
        if not LIMIT.acquire(blocking=False):
            return self.reply(503,{"error":"Two sessions already running. Try again shortly."})
        try:
            self.handle_api()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (ValueError, KeyError, IndexError, TypeError, OverflowError, OSError,
                subprocess.SubprocessError, RecursionError, zlib.error) as e:
            message = str(e) if type(e) is ValueError else "Invalid or unavailable local evidence"
            self.reply(400,{"error":message[:180]})
        finally:
            LIMIT.release()

    do_POST = do_GET


def serve(port=0, open_browser=True):
    bootstrap.verify()
    with ThreadingHTTPServer(("127.0.0.1",port), Handler) as server:
        url=f"http://127.0.0.1:{server.server_port}"
        print(f"RTA listening at {url}\nPrivate test records (plaintext) in {ledger.ROOT}\nCtrl+C stops the server.",flush=True)
        if open_browser:
            webbrowser.open(url)
        server.serve_forever()
