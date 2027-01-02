"""The guard on the pinned day works in any order (tests/guardia_orologio.py)."""

import os
import subprocess
import sys

import pytest

from .mcp_harness import REPO

ONESTO = """
import os
def test_vede_la_data_vera(): assert os.environ.get("LEGAL_TODAY") is None
def test_la_fissa_per_se(monkeypatch):
    monkeypatch.setenv("LEGAL_TODAY", "2026-09-25")
def test_la_vede_ancora_vera(): assert os.environ.get("LEGAL_TODAY") is None
"""
ALL_IMPORT = 'import os\nos.environ["LEGAL_TODAY"] = "2026-09-25"\ndef test_x(): pass\n'
ALL_IMPORT_SETDEFAULT = 'import os\nos.environ.setdefault("LEGAL_TODAY", "2026-09-25")\ndef test_x(): pass\n'
NEL_TEST = 'import os\ndef test_x(): os.environ["LEGAL_NOW"] = "2026-09-25T10:00:00"\n'
XFAIL = 'import os, pytest\n@pytest.mark.xfail(strict=True)\ndef test_x():\n    os.environ["LEGAL_TODAY"] = "2026-09-25"\n    assert False\n'
ROTTO = ALL_IMPORT + "import modulo_che_non_esiste\n"
TOGLIE = 'import os\ndef test_x(): os.environ.pop("LEGAL_TODAY", None)\n'


def _lancia(cartella, file: dict, **ambiente):
    for nome, testo in file.items():
        (cartella / nome).write_text(testo, encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k not in ("LEGAL_TODAY", "LEGAL_NOW")}
    env |= {"PYTHONPATH": str(REPO), **ambiente}
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "tests.guardia_orologio", "-p", "no:cacheprovider", *file],
        cwd=cartella, env=env, capture_output=True, text=True, timeout=120)


@pytest.mark.parametrize("colpevole", [ALL_IMPORT, ALL_IMPORT_SETDEFAULT, NEL_TEST, XFAIL],
                         ids=["import", "setdefault", "test", "xfail"])
@pytest.mark.parametrize("nomi", [("test_a.py", "test_b.py"), ("test_b.py", "test_a.py")], ids=["prima", "dopo"])
def test_the_culprit_fails_and_the_others_see_the_real_day(tmp_path, colpevole, nomi):
    r = _lancia(tmp_path, dict(sorted({nomi[0]: colpevole, nomi[1]: ONESTO}.items())))
    assert r.returncode != 0 and "left pinned" in r.stdout and nomi[0] in r.stdout, r.stdout
    assert "test_vede_la_data_vera" not in r.stdout and "test_la_vede_ancora_vera" not in r.stdout, r.stdout


def test_a_broken_import_is_still_named(tmp_path):
    r = _lancia(tmp_path, {"test_a.py": ROTTO})
    assert "left pinned" in r.stdout and "modulo_che_non_esiste" in r.stdout


def test_an_honest_file_passes(tmp_path):
    assert _lancia(tmp_path, {"test_a.py": ONESTO}).returncode == 0


def test_a_day_pinned_from_outside_is_kept_and_removing_it_is_a_leak_too(tmp_path):
    r = _lancia(tmp_path, {"test_a.py": TOGLIE}, LEGAL_TODAY="2027-03-01")
    assert r.returncode != 0 and "LEGAL_TODAY: 2027-03-01 -> None" in r.stdout
