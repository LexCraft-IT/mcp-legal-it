"""The imposta di registro calculators and the switch to the testo unico (LI-061).

The D.P.R. 131/1986 applies until 31/12/2026; from 1 January 2027 the testo unico
of D.Lgs. 123/2025 applies (art. 205, as amended by art. 4 co. 5 d.l. 200/2025).
Up to that day every calculator applies the D.P.R. and adds one fixed notice; from
that day it applies the testo unico, cites it and says so. The figures do not change,
except where they follow the legal rate: the usufrutto coefficients of the year, and
the discount on a lease taxed for its whole term. A rule nobody implements still
refuses, whatever grade the caller accepts. The date is the calculation date read through `_clock`, so the
tests move it with `LEGAL_TODAY` on both sides of the boundary.

The tools are called through the registered object (`.fn`), with every wrapper the
server applies, because the guard is one of them.
"""

from __future__ import annotations

import asyncio
import importlib
import inspect
from datetime import date

import pytest

from mcp_legal_it.lib import _data, _transizione
from mcp_legal_it.lib._transizione import CAMPO_AVVISO, DPR_131_1986, ERRORE, transitoria

from .mcp_harness import tool_body

CORRETTIVO = (
    "Un decreto legislativo correttivo dei decreti della delega fiscale è stato approvato "
    "in esame definitivo dal Consiglio dei ministri il 3/12/2026 (comunicato n. 201) e al "
    "22/12/2026 non risulta in Gazzetta Ufficiale: potrebbe toccare questa disciplina."
)
AVVISO = (
    "Calcolo secondo il D.P.R. 131/1986, applicabile fino al 31/12/2026. "
    "Dal 1° gennaio 2027 si applica il testo unico di cui al D.Lgs. 123/2025 "
    "(art. 205, come modificato dall'art. 4, comma 5, del d.l. 200/2025): "
    "per atti con effetti da quella data il calcolo va rifatto. "
    + CORRETTIVO
)

#: (module, tool, arguments, a key that only a computed answer carries)
TOOLS = [
    ("proprieta_successioni", "imposta_registro_locazioni",
     {"canone_annuo": 10000, "durata_anni": 4, "tipo_contratto": "libero"}, "totale_durata_contratto"),
    ("proprieta_successioni", "imposte_compravendita",
     {"prezzo": 200000, "prima_casa": True}, "imposta_registro"),
    ("proprieta_successioni", "calcolo_usufrutto",
     {"valore_piena_proprieta": 100000, "eta_usufruttuario": 70}, "valore_usufrutto"),
    ("atti_giudiziari", "tassazione_atti",
     {"tipo_atto": "sentenza_condanna", "valore": 50000}, "imposta_registro"),
    ("diritto_societario", "costi_costituzione",
     {"tipo_societa": "srl"}, "voci_costo"),
    ("proprieta_successioni", "imposte_successione",
     {"valore_beni": 1500000, "parentela": "coniuge_linea_retta", "immobili": True}, "imposta_successione"),
]

#: A rule that ends and whose successor no tool implements.
NON_ATTUATA = _transizione.Disciplina("D.P.R. X", date(2026, 12, 31), "la regola Y")

IDS = [t[1] for t in TOOLS]


def _registered(module: str, name: str):
    mod = importlib.import_module(f"mcp_legal_it.tools.{module}")
    tool = getattr(mod, name)
    return getattr(tool, "fn", tool)


def _run(fn, **kwargs):
    result = fn(**kwargs)
    if inspect.isawaitable(result):
        result = asyncio.run(result)
    return result


@pytest.mark.parametrize("module,name,kwargs,computed", TOOLS, ids=IDS)
def test_last_day_of_the_dpr_computes_with_the_notice(monkeypatch, module, name, kwargs, computed):
    monkeypatch.setenv("LEGAL_TODAY", "2026-12-31")
    result = _run(_registered(module, name), **kwargs)
    assert "errore" not in result
    assert computed in result
    atteso = AVVISO.replace("D.P.R. 131/1986", "D.Lgs. 346/1990") if name == "imposte_successione" else AVVISO
    assert result[CAMPO_AVVISO] == atteso
    assert "123/2025" not in result["riferimento_normativo"]


@pytest.mark.parametrize("module,name,kwargs,computed", TOOLS, ids=IDS)
def test_first_day_of_the_testo_unico_applies_it(monkeypatch, module, name, kwargs, computed):
    if name == "calcolo_usufrutto":
        pytest.skip("follows the coefficients of the year: see below")
    monkeypatch.setenv("LEGAL_TODAY", "2026-12-31")
    prima = _run(_registered(module, name), **kwargs)
    monkeypatch.setenv("LEGAL_TODAY", "2027-01-01")
    dopo = _run(_registered(module, name), **kwargs)
    assert dopo[CAMPO_AVVISO].startswith(
        "Calcolo secondo il testo unico di cui al D.Lgs. 123/2025 (art. 205, come modificato dall'art. 4, "
        "comma 5, del d.l. 200/2025), applicabile dal 1° gennaio 2027.")
    assert dopo[CAMPO_AVVISO].endswith(CORRETTIVO)
    testo = str({k: v for k, v in dopo.items() if k not in (CAMPO_AVVISO, "dati_applicati")})
    assert "D.Lgs. 123/2025" in testo
    for vecchia in ("131/1986", "346/1990", "347/1990", "642/1972", "28/2010", "633/1972"):
        assert vecchia not in testo, vecchia
    assert dopo[computed] == prima[computed] or name == "costi_costituzione"
    if name == "costi_costituzione":
        assert dopo["totale_stimato_min"] == prima["totale_stimato_min"]


def test_the_lease_discount_follows_the_rate_of_2027(monkeypatch):
    # 12.000 x 2% x 4 = 960; 3,40% / 2 x 4 = 6,8%: 65,28 less (nota I, art. 5 Tariffa I, allegato 1)
    monkeypatch.setenv("LEGAL_TODAY", "2027-01-01")
    r = _run(_registered("proprieta_successioni", "imposta_registro_locazioni"), canone_annuo=12000)
    assert (r["sconto_intera_durata_pct"], r["opzione_intera_durata"]) == (6.8, 894.72)
    assert "saggio legale della data del calcolo" in r[CAMPO_AVVISO]


def test_a_sale_with_vat_cites_the_fixed_amounts(monkeypatch):
    # art. 44 co. 1 and art. 12 Tariffa I; art. 79 co. 2; note to art. 1 of the tariffa in allegato 2: 200 each
    monkeypatch.setenv("LEGAL_TODAY", "2027-01-01")
    r = _run(_registered("proprieta_successioni", "imposte_compravendita"), prezzo=200000, da_costruttore=True)
    assert (r["imposta_registro"], r["imposta_ipotecaria"], r["imposta_catastale"]) == (200, 200, 200)
    rif = r["riferimento_normativo"]
    assert "D.Lgs. 10/2026" in rif and "art. 44 co. 1" in rif and "633/1972" not in rif and "nota I" not in rif


def test_the_usufrutto_follows_the_year_of_the_deed(monkeypatch):
    fn = _registered("proprieta_successioni", "calcolo_usufrutto")
    argomenti = {"valore_piena_proprieta": 100000, "eta_usufruttuario": 70}
    # A deed or a succession of 2026, valued in 2027: the coefficients and the rule of 2026.
    monkeypatch.setenv("LEGAL_TODAY", "2027-03-01")
    r = _run(fn, **argomenti, anno=2026)
    assert r["valore_usufrutto"] == 40000.0  # 100.000 x 2,5% x 16
    assert r[CAMPO_AVVISO] == AVVISO and "avvisi_dati" not in r
    assert _run(lambda **_: fn(100000, 70, 2026)) == r  # by position too
    # 2027 asked before or after New Year: the prospetto of the decree of 17/12/2026.
    for oggi in ("2027-03-01", "2026-12-31"):
        monkeypatch.setenv("LEGAL_TODAY", oggi)
        assert _run(fn, **argomenti, anno=2027)["valore_usufrutto"] == 39984.0  # 100.000 x 3,4% x 11,76
    # A year whose decree is not in the table yet is refused.
    assert _run(fn, **argomenti, anno=2028)["errore"] == "dati_non_affidabili"
    assert "errore" in _run(fn, **argomenti, anno=2020)


def test_from_2027_the_usufrutto_cites_the_testo_unico(monkeypatch):
    prospetto = _data._read("usufrutto_coefficienti")
    finto = {"anni": {**prospetto["anni"], "2027": prospetto["anni"]["2026"]}}
    monkeypatch.setattr(_data, "load", lambda nome: finto)
    monkeypatch.setenv("LEGAL_TODAY", "2027-03-01")
    r = tool_body(_registered("proprieta_successioni", "calcolo_usufrutto"))(100000, 70)
    assert r["anno_coefficienti"] == 2027 and r["riferimento_normativo"].startswith("D.Lgs. 123/2025, artt. 50 e 52")


@pytest.mark.parametrize("module,name,kwargs,computed", TOOLS, ids=IDS)
def test_figures_are_the_same_as_without_the_guard(monkeypatch, module, name, kwargs, computed):
    """The guard adds one field and changes no number."""
    monkeypatch.setenv("LEGAL_TODAY", "2026-11-02")
    guarded = _run(_registered(module, name), **kwargs)
    bare = _run(tool_body(_registered(module, name)), **kwargs)
    without_notice = {k: v for k, v in guarded.items() if k != CAMPO_AVVISO}
    for key, value in bare.items():
        assert without_notice[key] == value


def test_acceptance_cannot_buy_the_old_rule(monkeypatch):
    """`accetta_precisione` is about how well a table is known, not which law applies."""

    @transitoria(NON_ATTUATA)
    @_data.sourced("festivita")
    def tool() -> dict:
        """Precisione: ESATTO"""
        return {"importo": 1}

    monkeypatch.setenv("LEGAL_TODAY", "2027-03-15")
    result = tool(accetta_precisione="STIMATO")
    assert result["errore"] == ERRORE and "importo" not in result
    assert result["data_calcolo"] == "2027-03-15"
    assert result["disciplina"]["applicabile_fino_al"] == "2026-12-31"
    assert result["precisione"] == {"dichiarata": "ESATTO", "effettiva": "nessuna",
                                    "motivo": "il D.P.R. X non si applica alla data del calcolo"}


def test_an_input_error_carries_no_notice(monkeypatch):
    monkeypatch.setenv("LEGAL_TODAY", "2026-11-02")
    fn = _registered("proprieta_successioni", "imposta_registro_locazioni")
    result = _run(fn, canone_annuo=10000, durata_anni=0)
    assert "errore" in result
    assert CAMPO_AVVISO not in result


def test_schema_and_markers_survive_the_wrapper():
    """`accetta_precisione` and the table declaration stay visible to the server and the audit."""
    fn = _registered("proprieta_successioni", "imposta_registro_locazioni")
    assert "accetta_precisione" in inspect.signature(fn).parameters
    assert fn.__sourced_datasets__ == ("tassi_legali",)
    assert fn.__disciplina_transitoria__ is _transizione.DPR_131_1986_LOCAZIONI


def test_tool_body_reaches_the_arithmetic():
    """Computation tests stay independent of the calendar: they skip the guard."""
    fn = _registered("proprieta_successioni", "imposta_registro_locazioni")
    assert not hasattr(tool_body(fn), "__disciplina_transitoria__")
    assert not hasattr(tool_body(fn), "__sourced_datasets__")


def test_the_valore_catastale_tool_is_not_guarded():
    """Art. 52 D.P.R. 131/1986 is not among those art. 204 D.Lgs. 123/2025 abrogates."""
    fn = _registered("proprieta_successioni", "calcolo_valore_catastale")
    assert not hasattr(fn, "__disciplina_transitoria__")


def test_notice_text_is_built_from_the_dates():
    assert DPR_131_1986.avviso == AVVISO
    assert _transizione._giorno_esteso(date(2027, 1, 1)) == "1° gennaio 2027"
    assert _transizione._giorno_esteso(date(2027, 3, 15)) == "15 marzo 2027"
    bare = _transizione.Disciplina("D.P.R. X", date(2026, 12, 31), "la regola Y")
    assert bare.avviso.endswith("il calcolo va rifatto.")


def test_string_answers_and_async_tools_are_covered(monkeypatch):
    disciplina = _transizione.Disciplina("D.P.R. X", date(2026, 12, 31), "la regola Y")

    @transitoria(disciplina)
    async def tool_async() -> str:
        """Precisione: INDICATIVO"""
        return "risultato"

    monkeypatch.setenv("LEGAL_TODAY", "2026-06-01")
    assert asyncio.run(tool_async()).endswith(disciplina.avviso)
    monkeypatch.setenv("LEGAL_TODAY", "2027-06-01")
    refused = asyncio.run(tool_async())
    assert refused["errore"] == ERRORE
    assert refused["precisione"]["dichiarata"] == "INDICATIVO"


def test_the_date_is_the_clock_s(monkeypatch):
    """No `date.today()` here: an unpinned run follows the real clock through `_clock`."""
    seen = []
    monkeypatch.setattr(_transizione._clock, "today", lambda: seen.append(1) or date(2026, 1, 1))
    _run(_registered("atti_giudiziari", "tassazione_atti"), tipo_atto="ordinanza", valore=0)
    assert seen


def test_the_refusal_is_stamped_in_meta_over_the_wire(monkeypatch):
    """A host that reads only `_meta` sees the refusal and its reason, not a table's."""
    import json

    from fastmcp import Client, FastMCP

    from mcp_legal_it.lib._ledger import PRECISION_KEY, TableLedgerMiddleware

    server = FastMCP("prova")
    server.add_middleware(TableLedgerMiddleware())

    @server.tool()
    @transitoria(NON_ATTUATA)
    @_data.sourced("festivita")
    def calcolo() -> dict:
        """Precisione: ESATTO"""
        return {"importo": 1}

    async def run(day: str):
        monkeypatch.setenv("LEGAL_TODAY", day)
        async with Client(server) as client:
            return await client.call_tool("calcolo", {})

    refused = asyncio.run(run("2027-01-01"))
    body = refused.structured_content or json.loads(refused.content[0].text)
    assert body["errore"] == ERRORE
    assert refused.meta[PRECISION_KEY] == body["precisione"]
    assert "D.P.R. X" in refused.meta[PRECISION_KEY]["motivo"]

    computed = asyncio.run(run("2026-12-31"))
    assert PRECISION_KEY not in (computed.meta or {})


def test_transitoria_over_sourced_keeps_every_hint_when_wraps_copies_none(monkeypatch):
    """Python 3.14's `functools.wraps` no longer copies `__annotations__` (PEP 649): the
    hints `@sourced` extends by hand must still reach `@transitoria`'s wrapper, or FastMCP
    stops the server at import with a `KeyError` on a parameter (as #49 for `@previgente`).
    That `wraps` is reproduced here on any Python."""
    import functools

    from fastmcp import FastMCP
    from mcp_legal_it.lib._data import sourced

    assigned = tuple(a for a in functools.WRAPPER_ASSIGNMENTS if a != "__annotations__")
    monkeypatch.setattr(_transizione, "wraps", functools.partial(functools.wraps, assigned=assigned))

    @transitoria(DPR_131_1986)
    @sourced("festivita")
    def calcolo_prova(valore_piena_proprieta: float, eta: int = 60) -> dict:
        """Calcolo di prova.

        Precisione: ESATTO (prova).
        """
        return {}

    hints = calcolo_prova.__annotations__
    assert set(inspect.signature(calcolo_prova).parameters) <= set(hints)
    FastMCP("prova").tool(calcolo_prova)  # the schema is built here, as at import
