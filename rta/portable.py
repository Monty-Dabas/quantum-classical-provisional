"""Portable note handoff for independent receivers. No relay or ledger implied."""
from base64 import b64encode
from uuid import uuid4

from .codec import canonical, decode, digest, loads, note_choices, require, validate


def write_note(req, sid=None):
    validate(req)
    require(req["mode"] == "note", "Select a note")
    before, after = req["before"].encode(), req["after"].encode()
    sid = sid or uuid4().hex
    choices = []
    for name, ref, data in note_choices(before, after):
        if name in ("cut", "raw"):
            choices.append(["RTA1", sid, name, len(after), ref, b64encode(data).decode()])
    packet = min(choices, key=lambda p: len(canonical(p)))
    return canonical(["RTA-NOTE-1", packet, digest(after)]).encode()


def read_note(data, base):
    require(len(data) <= 45000, "Portable file too large")
    obj = loads(data)
    require(type(obj) is list and len(obj) == 3 and obj[0] == "RTA-NOTE-1" and
            canonical(obj).encode() == data, "Noncanonical portable file")
    _, packet, check = obj
    require(type(packet) is list and len(packet) == 6 and packet[2] in ("cut", "raw"),
            "Unsupported portable packet")
    import re
    require(type(packet[1]) is str and re.fullmatch("[a-f0-9]{32}", packet[1]), "Bad session ID")
    value = decode(canonical(packet), packet[1], {"note": base})
    require(digest(value.encode()) == check, "Revision digest mismatch")
    return value
