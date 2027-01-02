"""The pinned day of a test never reaches the next one.

`LEGAL_TODAY` and `LEGAL_NOW` replace the clock of the server. Until January 2027 some modules set
them while they were imported, so every test of the full suite ran on 25 September 2026: the check
on ended tables (`test_data_vintage.py`) was green on GitHub and red on its own. A module that
changes them on import, or a test that leaves them changed, now fails itself, whatever the order,
and the day is put back for the others. Use `monkeypatch.setenv`.
"""

import os

import pytest

CHIAVI = ("LEGAL_TODAY", "LEGAL_NOW")
_PRIMA = pytest.StashKey[dict]()
_PERDITA = pytest.StashKey[str]()


def _leggi() -> dict:
    return {k: os.environ.get(k) for k in CHIAVI}


def _rimetti(valori: dict) -> None:
    for chiave, valore in valori.items():
        if valore is None:
            os.environ.pop(chiave, None)
        else:
            os.environ[chiave] = valore


def _detto(prima: dict, dopo: dict) -> str:
    cambi = ", ".join(f"{k}: {prima[k]} -> {dopo[k]}" for k in CHIAVI if prima[k] != dopo[k])
    return f"the day is left pinned for the tests that follow ({cambi}): use monkeypatch.setenv"


@pytest.hookimpl(wrapper=True)
def pytest_make_collect_report(collector):
    prima = _leggi()
    rapporto = yield
    dopo = _leggi()
    if dopo != prima:
        _rimetti(prima)
        errore = f"\n\n{rapporto.longrepr}" if rapporto.outcome == "failed" else ""
        rapporto.longrepr = f"{collector.nodeid}: {_detto(prima, dopo)}{errore}"
        rapporto.outcome = "failed"
        rapporto.result = []
    return rapporto


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_setup(item):
    item.stash[_PRIMA] = _leggi()
    return (yield)


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_teardown(item):
    """Outermost: it looks once every fixture of the test, `monkeypatch` included, is undone."""
    try:
        return (yield)
    finally:
        prima, dopo = item.stash[_PRIMA], _leggi()
        if dopo != prima:
            _rimetti(prima)
            item.stash[_PERDITA] = f"{item.nodeid}: {_detto(prima, dopo)}"
            pytest.fail(item.stash[_PERDITA], pytrace=False)


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    """An `xfail` expects its own failure, not this one."""
    rapporto = yield
    if call.when == "teardown" and _PERDITA in item.stash:
        rapporto.outcome = "failed"
        rapporto.longrepr = item.stash[_PERDITA]
        vars(rapporto).pop("wasxfail", None)
    return rapporto
