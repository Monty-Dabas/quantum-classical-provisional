"""Use the published Covariant IEL source without modifying the frozen RTA runs."""
from pathlib import Path
from . import bootstrap, ledger
from .codec import require


def gate():
    ledger.iel()  # verifies every pinned file and adds the IEL checkout to sys.path
    from covariant import application_gate
    require(application_gate.__file__ and
            Path(application_gate.__file__).resolve().parent ==
            (bootstrap.DEPS / "iel/covariant").resolve(), "Unexpected covariant import")
    return application_gate


def registry():
    api = gate()
    return api.read(bootstrap.DEPS / "iel/covariant/examples/applications/registry.json")


def cases():
    return registry()["cases"]


def evaluate(request):
    api = gate()
    return api.evaluate(registry(), request)


def replay(request):
    require(type(request) is dict and set(request) == {"certificate", "head"}, "Expected certificate and external head")
    api = gate()
    return api.replay(registry(), request["certificate"], request["head"])
