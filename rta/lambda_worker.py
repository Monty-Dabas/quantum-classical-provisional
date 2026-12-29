"""Receiver process: only its own cache and delivered SETU envelope."""
import sys
from .codec import canonical, loads
from .lambda_transport import receive

if __name__ == "__main__":
    job = loads(sys.stdin.buffer.read())
    sys.stdout.write(canonical(receive(job["packet"], job["id"], job["cache"])))
