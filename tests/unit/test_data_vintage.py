"""Every hand-maintained table has to say how current it is, and say it out loud.

A reader of this project put the risk plainly: the calculations rest on tables
typed by hand, and one of them will eventually be out of date. These tests hold
the two halves of the answer in place — the declaration on the table, and the
line the tool prints next to the number it derived from it.
"""
from __future__ import annotations

import json
from datetime import date, timedelta

import pytest

from mcp_legal_it.lib import _data
from mcp_legal_it.lib._data import (
    AUTOMATIC,
    MANUAL,
    UNVERIFIED,
    DATA_DIR,
    Vintage,
    all_datasets,
    footer,
    sourced,
    vintage,
)

VERIFICHE = {AUTOMATIC, MANUAL, UNVERIFIED}


@pytest.mark.parametrize("dataset", all_datasets())
def test_every_table_declares_a_vintage(dataset):
    payload = json.loads((DATA_DIR / f"{dataset}.json").read_text(encoding="utf-8"))
    assert isinstance(payload, dict), (
        f"{dataset}.json is a bare list and cannot carry `_vintage`; "
        "wrap it in an object as codici_ateco/codici_ruolo are"
    )
    assert "_vintage" in payload, f"{dataset}.json non dichiara `_vintage`"


@pytest.mark.parametrize("dataset", all_datasets())
def test_vintage_fields_are_well_formed(dataset):
    v = vintage(dataset)
    assert v.verifica in VERIFICHE, f"{dataset}: verifica '{v.verifica}' non riconosciuta"
    assert v.fonte and v.fonte != "fonte non dichiarata", f"{dataset}: fonte mancante"
    for campo in (v.aggiornato_al, v.copre_fino_a):
        assert campo is None or isinstance(campo, date)
    assert v.tolleranza_giorni >= 0


@pytest.mark.parametrize("dataset", all_datasets())
def test_declared_coverage_has_not_elapsed(dataset):
    """Mirrors the CI gate: a stated period must still be running.

    A table marked `da_verificare` is a known gap, tracked as a warning by
    `scripts/update-data.py`; it is not this test's business. A table that
    claims a period and has outlived it is a wrong answer waiting to happen.
    """
    v = vintage(dataset)
    if v.verifica == UNVERIFIED:
        pytest.skip("gap noto, sorvegliato da update-data.py come warning")
    if v.in_attesa():
        pytest.skip(f"atto ufficiale atteso entro il {v.atteso_entro}: gli strumenti rifiutano o avvisano")
    assert not v.scaduto(), (
        f"{dataset}: copre fino al {v.copre_fino_a} (tolleranza {v.tolleranza_giorni}gg) "
        "— riconciliare con la fonte"
    )


def _tabella(**extra) -> Vintage:
    return Vintage(dataset="x", aggiornato_al=None, copre_fino_a=date(2026, 12, 31), fonte="f", verifica="manuale",
                   **{"attesa_messa_da": "x, 2027-01-02", **extra})


def test_waiting_for_an_act_ends_on_its_day():
    v = _tabella(atteso_entro=date(2027, 2, 15))
    assert not v.in_attesa(date(2026, 12, 31))  # the table still covers the day: nothing to wait for
    assert v.in_attesa(date(2027, 1, 1)) and v.in_attesa(date(2027, 2, 15))
    assert not v.in_attesa(date(2027, 2, 16)) and v.scaduto(date(2027, 2, 16))
    assert not _tabella().in_attesa(date(2027, 1, 1))


@pytest.mark.parametrize("extra", [
    {"atteso_entro": date(2027, 3, 1)},  # one day past the limit
    {"atteso_entro": date(2028, 2, 28)},
    {"atteso_entro": date(2027, 2, 28), "attesa_messa_da": " "},
])
def test_a_wait_too_long_or_without_an_author_is_no_wait(extra):
    assert _tabella(atteso_entro=date(2027, 2, 28)).in_attesa(date(2027, 1, 2))
    assert not _tabella(**extra).in_attesa(date(2027, 1, 2))


def test_waiting_never_hides_an_ended_table_from_the_caller():
    senza, con = _tabella(), _tabella(atteso_entro=date(2027, 2, 28))
    giorno = date(2027, 1, 2)
    assert senza.scaduto(giorno) and con.scaduto(giorno)
    assert senza.to_line() == con.to_line()


@pytest.mark.parametrize("dataset", all_datasets())
def test_a_wait_names_its_act_its_last_day_and_its_author(dataset):
    """A wait belongs to one table, and ends by 28 February: it is not a way to leave it behind.

    That every tool reading the table refuses or warns meanwhile is in `test_dati_annuali.py`.
    """
    dichiarata = (json.loads((DATA_DIR / f"{dataset}.json").read_text(encoding="utf-8")).get("_vintage") or {}).get("attesa")
    v = vintage(dataset)
    if dichiarata is None:
        assert v.atteso_entro is None
        return
    assert set(dichiarata) == {"atto", "entro", "messa_da"} and all(x.strip() for x in dichiarata.values())
    assert v.verifica == MANUAL
    assert v.copre_fino_a < v.atteso_entro <= v.copre_fino_a + timedelta(days=59)


def test_unverified_table_says_so_instead_of_staying_silent():
    # The reconciliation run of 2026-09-20 (ISTAT catastal codes, DM 32/2012
    # role codes, the three CCNL notice tables) left only two hand-maintained
    # tables without an established source: this pin watches one of them.
    v = vintage("codici_ateco")
    assert v.verifica == UNVERIFIED
    assert "non verificate" in v.to_line()
    assert "prima dell'uso in un atto" in v.to_line()


def test_footer_renders_one_line_per_table():
    out = footer("tassi_legali", "tegm")
    assert out.startswith("\n\n> **Dati applicati**")
    assert out.count("\n> - ") == 2


def test_sourced_appends_to_a_string_return():
    @sourced("tassi_legali")
    def tool() -> str:
        return "Totale: 1.234,56 EUR"

    out = tool()
    assert out.startswith("Totale: 1.234,56 EUR")
    assert "Dati applicati" in out


def test_sourced_adds_a_key_to_a_dict_return_without_disturbing_it():
    @sourced("tegm")
    def tool() -> dict:
        return {"soglia": 12.5}

    out = tool()
    assert out["soglia"] == 12.5
    assert out["dati_applicati"] == [vintage("tegm").to_line()]


def test_sourced_keeps_the_signature_fastmcp_builds_its_schema_from():
    import inspect

    @sourced("tegm")
    def tool(capitale: float, tasso: float = 1.0) -> dict:
        """Docstring che l'LLM deve continuare a vedere."""
        return {}

    sig = inspect.signature(tool)
    assert list(sig.parameters) == ["capitale", "tasso", _data.CONSENT_PARAM], (
        "the tool's own parameters, in order, plus the one by which a caller can "
        "settle for a lower grade instead of being refused"
    )
    assert sig.parameters[_data.CONSENT_PARAM].default is None, (
        "it is optional: a call that says nothing gets the refusal it always got"
    )
    assert tool.__doc__.startswith("Docstring")
    assert f"{_data.CONSENT_PARAM}:" in tool.__doc__, (
        "and documented, because a model reads the schema this docstring builds"
    )
    assert tool.__sourced_datasets__ == ("tegm",)


def test_a_real_tool_carries_its_table_vintage():
    from mcp_legal_it.tools.tassi_interessi import interessi_legali

    out = interessi_legali(
        capitale=1000.0, data_inizio="2024-01-01", data_fine="2024-06-30"
    )
    assert "dati_applicati" in out, "il tool non espone la provenienza della tabella"
    assert any("tassi legali" in r for r in out["dati_applicati"])
