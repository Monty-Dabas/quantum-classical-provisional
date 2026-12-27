"""Receiver boundary. Input contains only local side information and delivered packets."""
import sys

from .codec import canonical, decode, digest, loads, require


def receive(item):
    require(set(item) == {"packet","id","cache"}, "Receiver boundary")
    value = decode(item["packet"],item["id"],item["cache"])
    return {"decoded":value, "ack":"ACK1:"+item["id"]+":"+digest(value.encode())}


if __name__ == "__main__":
    batch = loads(sys.stdin.buffer.read())
    sys.stdout.buffer.write(canonical([receive(item) for item in batch]).encode())
