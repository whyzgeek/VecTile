# app/engines/__init__.py
from .potrace_engine import PotraceEngine
from .vtracer_engine import VtracerEngine

ENGINES: dict = {
    "vtracer": VtracerEngine(),
    "potrace": PotraceEngine(),
}
