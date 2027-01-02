"""The pip-audit exceptions end by themselves (scripts/audit_exceptions.py)."""

import importlib.util
from datetime import date, timedelta
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "audit_exceptions", Path(__file__).parents[2] / "scripts" / "audit_exceptions.py")
ae = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(ae)
ESEMPIO = ae.Eccezione("GHSA-xxxx-xxxx-xxxx", "pacchetto", "1.0.0", date(2027, 1, 31), "an example")


@pytest.fixture(autouse=True)
def _una_eccezione(monkeypatch):
    monkeypatch.setattr(ae, "ECCEZIONI", (ESEMPIO,))


def test_ignored_until_the_last_day_and_never_after():
    assert ae.attive(ESEMPIO.until - timedelta(days=1), lambda p: ESEMPIO.latest) == [ESEMPIO.id]
    assert ae.attive(ESEMPIO.until, lambda p: ESEMPIO.latest) == []


def test_a_newer_release_ends_the_exception():
    assert ae.attive(date(2026, 12, 23), lambda p: "1.0.1") == []
