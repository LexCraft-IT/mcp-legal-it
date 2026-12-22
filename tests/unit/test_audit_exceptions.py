"""The pip-audit exceptions end by themselves (scripts/audit_exceptions.py)."""

import importlib.util
from datetime import date, timedelta
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "audit_exceptions", Path(__file__).parents[2] / "scripts" / "audit_exceptions.py")
ae = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(ae)
PILLOW = next(e for e in ae.ECCEZIONI if e.package == "pillow")


def test_ignored_until_the_last_day_and_never_after():
    assert ae.attive(PILLOW.until - timedelta(days=1), lambda p: PILLOW.latest) == [PILLOW.id]
    assert ae.attive(PILLOW.until, lambda p: PILLOW.latest) == []
    assert PILLOW.until == date(2027, 1, 31)


def test_a_newer_release_ends_the_exception():
    assert ae.attive(date(2026, 12, 23), lambda p: "13.0.1") == []
