"""A yearly figure never outlives its year in silence.

On 1 January 2027 five calculators would have gone on answering with the amounts of 2026, because the
amounts were written in the code, where nothing knows when they end; `calcolo_irpef` and `calcolo_tfr`
took the brackets of 2026 for any later year they were asked about. Three checks hold for every tool,
present and future:

1. once every periodic table has ended, each tool that reads one refuses or says so;
2. a year named by the caller and not in the table is refused, or answered with a warning, whatever
   day it is; a year the table covers carries no warning;
3. a yearly figure lives in a table with `copre_fino_a`, not in the code.
"""

from __future__ import annotations

import ast
import json
import pathlib
import re
import tempfile
from datetime import date, timedelta

import pytest

from mcp_legal_it.lib import _data
from mcp_legal_it.table_bindings import TOOL_TABLES

from .mcp_harness import REPO, answer_text, arguments_for, call_tools, server_env, tools

TOOLS_DIR = REPO / "plugin/server/mcp_legal_it/tools"
PERIODICHE = {n: v for n in _data.all_datasets() if (v := _data.vintage(n)).copre_fino_a}
ANNUALI = sorted(t for t, tabelle in TOOL_TABLES.items() if set(tabelle) & set(PERIODICHE))
#: The day after the last periodic table has ended, tolerance included.
OLTRE = max(v.copre_fino_a + timedelta(days=v.tolleranza_giorni) for v in PERIODICHE.values()) + timedelta(days=1)

#: Arguments that make the call depend on the yearly figure, where the generated ones do not.
ARGOMENTI = {
    "pensione_reversibilita": {"pensione_de_cuius": 20000.0, "beneficiari": {"coniuge": True},
                               "reddito_beneficiario": 30000.0},
    "pignoramento_stipendio": {"stipendio_netto_mensile": 1500.0, "pensione": True},
}


def _chiama(giorno: str, chiamate: dict[str, dict]) -> dict[str, dict | str]:
    env = server_env(
        pathlib.Path(tempfile.mkdtemp(prefix="annuali-")), pathlib.Path(tempfile.mkdtemp(prefix="annuali-")),
        extra={"LEGAL_TODAY": giorno, "LEGAL_NOW": f"{giorno}T12:00:00", "LEGAL_CACHE": "off", "TZ": "UTC"},
    )
    out: dict[str, dict | str] = {}
    for nome, risposta in call_tools(env, list(chiamate), chiamate, timeout=300).items():
        testo = answer_text(risposta)
        try:
            out[nome] = json.loads(testo)
        except ValueError:
            out[nome] = testo
    return out


#: Tools whose year argument defaults to a fixed year: the warning is about that year, not the table.
ANNO_PREDEFINITO = ("fattura_enasarco", "ricevuta_prestazione_occasionale")


def _segnala(nome: str, risposta: dict | str) -> bool:
    """A refusal or a flagged table. An `avvertenza` counts only for the two tools above: others
    carry one whatever the date, and it would hide a stale figure."""
    if isinstance(risposta, str):
        return "PERIODO SCADUTO" in risposta
    return (
        risposta.get("errore") in ("dati_non_affidabili", "disciplina_non_applicabile")
        or bool(risposta.get("avvisi_dati"))
        or (nome in ANNO_PREDEFINITO and bool(risposta.get("avvertenza")))
    )


def test_every_yearly_tool_refuses_or_warns_once_its_table_has_ended():
    per_nome = {t["name"]: t for t in tools()}
    chiamate = {n: ARGOMENTI.get(n) or arguments_for(per_nome[n]) for n in ANNUALI}
    risposte = _chiama(OLTRE.isoformat(), chiamate)
    muti = {n: str(risposte.get(n))[:200] for n in ANNUALI if not _segnala(n, risposte.get(n, {}))}
    assert not muti, f"answer after {OLTRE} with no refusal and no warning: {muti}"


#: The tables waiting for the act of the new year, and every tool that reads one.
IN_ATTESA = {n: v for n in _data.all_datasets() if (v := _data.vintage(n)).atteso_entro}
#: The first year the waiting tables do not cover.
_ANNO_ATTESO = max((v.copre_fino_a.year for v in IN_ATTESA.values()), default=2026) + 1
#: Calls whose answer depends on the waiting table: (tool, arguments, refused or only flagged).
CHIAMATE_IN_ATTESA = {
    "inps_parametri": [("calcolo_naspi", {"retribuzione_media_mensile": 2500.0, "settimane_contributive": 104, "eta_anni": 40}, True),
                       ("costo_lavoro", {"retribuzione_lorda_annua": 30000.0}, True)],
    "assegno_unico": [("assegno_unico", {"isee": 20000, "n_figli": 1}, True)],
    "inps_occasionali": [("ricevuta_prestazione_occasionale",
                          {"compenso_lordo": 6000, "committente": "x", "prestatore": "y", "descrizione": "z", **anno}, False)
                         for anno in ({}, {"anno": _ANNO_ATTESO})],
    "enasarco_limiti": [("fattura_enasarco", {"provvigioni": 60000, **anno}, False) for anno in ({}, {"anno": _ANNO_ATTESO})],
}


def test_a_table_may_wait_only_if_its_tools_refuse_or_warn_the_user():
    """The CI gate lets an ended table wait for its act. The user must never meet it in silence."""
    assert set(IN_ATTESA) <= set(CHIAMATE_IN_ATTESA), "add the calls of the new waiting table"
    for tabella, attesa in IN_ATTESA.items():
        casi = CHIAMATE_IN_ATTESA[tabella]
        assert {n for n, *_ in casi} == {t for t, tab in TOOL_TABLES.items() if tabella in tab}, tabella
        for giorno in (attesa.copre_fino_a + timedelta(days=1), attesa.atteso_entro):
            for nome, argomenti, rifiuta in casi:
                r = _chiama(giorno.isoformat(), {nome: argomenti})[nome]
                assert (r.get("errore") == "dati_non_affidabili") is rifiuta, (giorno, nome, r)
                if rifiuta:  # because of this table, not of another one the tool reads
                    assert tabella in {a["tabella"] for a in r["avvisi_dati"]}, (giorno, nome, r)
                else:
                    anno = str(attesa.copre_fino_a.year)
                    detto = r.get("avvertenza") if "anno" not in argomenti else str(r.get("avvisi_dati"))
                    assert detto and (anno in detto or "periodo_non_coperto" in detto), (giorno, nome, r)


@pytest.mark.parametrize("tabella, chiave", [
    ("assegno_unico", "anni"), ("enasarco_limiti", "anni"), ("inps_occasionali", "anni"),
    ("inps_pensioni", "anni"), ("inps_parametri", "anni"), ("usufrutto_coefficienti", "anni"),
    ("irpef_scaglioni", "scaglioni_per_anno")])
def test_the_covered_period_is_the_last_year_of_the_table(tabella, chiave):
    """Moving `copre_fino_a` without adding the year would bring the old amounts back in silence."""
    anni = _data._read(tabella)[chiave]
    assert PERIODICHE[tabella].copre_fino_a.isoformat() == f"{max(anni, key=int)}-12-31"
    if tabella == "inps_pensioni":
        assert {"trattamento_minimo_annuo", "assegno_sociale_mensile"} <= set(anni[max(anni)])


def test_the_micropermanenti_expire_with_the_next_decree():
    """Art. 139 CAP: amounts from April to March, decree by July. Silent until 31 August, then flagged."""
    anno = _data._read("tabella_danno_bio")["micropermanenti"]["anno_ultimo_dm"]
    info = PERIODICHE["tabella_danno_bio"]
    assert info.copre_fino_a.isoformat() == f"{anno + 1}-03-31"
    assert not info.scaduto(date(anno + 1, 8, 31)) and info.scaduto(date(anno + 1, 9, 1))


def test_every_table_with_yearly_rows_is_checked_above():
    con_anni = {n for n in _data.all_datasets()
                if isinstance(t := _data._read(n), dict) and ("anni" in t or "scaglioni_per_anno" in t)}
    assert con_anni == {"assegno_unico", "enasarco_limiti", "inps_occasionali", "inps_pensioni",
                        "inps_parametri", "irpef_scaglioni", "usufrutto_coefficienti"}


#: tool -> (table, year argument, other arguments, whether it refuses).
ANNO_INDICATO = {
    "calcolo_irpef": ("irpef_scaglioni", "anno_fiscale", {"reddito_complessivo": 52000}, True),
    "calcolo_tfr": ("irpef_scaglioni", "anno_cessazione",
                    {"retribuzione_annua_lorda": 30000, "anni_servizio": 5}, True),
    "regime_forfettario": ("irpef_scaglioni", "anno", {"ricavi": 50000}, True),
    "assegno_unico": ("assegno_unico", "anno", {"isee": 20000, "n_figli": 1}, True),
    "pensione_reversibilita": ("inps_pensioni", "anno", ARGOMENTI["pensione_reversibilita"], True),
    "calcolo_usufrutto": ("usufrutto_coefficienti", "anno",
                          {"valore_piena_proprieta": 100000, "eta_usufruttuario": 70}, True),
    "fattura_enasarco": ("enasarco_limiti", "anno", {"provvigioni": 60000}, False),
    "ricevuta_prestazione_occasionale": (
        "inps_occasionali", "anno",
        {"compenso_lordo": 6000, "committente": "x", "prestatore": "y", "descrizione": "z"}, False),
}


def test_every_year_argument_of_a_yearly_tool_is_listed_above():
    per_nome = {t["name"]: t for t in tools()}
    con_anno = {n for n in ANNUALI
                if {"anno", "anno_fiscale", "anno_cessazione"} & set(per_nome[n]["inputSchema"]["properties"])}
    # rivalutazione_tfr reads the ISTAT series, which answers an uncovered year with its own error.
    assert con_anno - {"rivalutazione_tfr"} == set(ANNO_INDICATO)


def test_a_year_outside_the_table_is_refused_or_flagged_and_a_covered_one_is_not():
    ultimo = {n: PERIODICHE[tabella].copre_fino_a.year for n, (tabella, *_) in ANNO_INDICATO.items()}
    # The day does not matter: next year asked today, last year asked once the table has ended.
    prima = f"{min(ultimo.values())}-12-15"
    fuori = _chiama(prima, {n: {**a, p: ultimo[n] + 1} for n, (_, p, a, _r) in ANNO_INDICATO.items()})
    dentro = _chiama(OLTRE.isoformat(), {n: {**a, p: ultimo[n]} for n, (_, p, a, _r) in ANNO_INDICATO.items()})
    for nome, (tabella, _p, _a, rifiuta) in ANNO_INDICATO.items():
        stati = {a["tabella"]: a["stato"] for a in fuori[nome]["avvisi_dati"]}
        assert stati == {tabella: "periodo_non_coperto"}, nome
        assert (fuori[nome].get("errore") == "dati_non_affidabili") is rifiuta, nome
        assert "errore" not in dentro[nome] and "avvisi_dati" not in dentro[nome], (nome, dentro[nome])
        assert "PERIODO SCADUTO" not in str(dentro[nome]["dati_applicati"]), nome


def test_the_meta_says_what_the_body_says():
    """A host reading only `_meta` must not see «scaduta» on a year the table covers."""
    ultimo = PERIODICHE["irpef_scaglioni"].copre_fino_a.year
    env = server_env(
        pathlib.Path(tempfile.mkdtemp(prefix="annuali-")), pathlib.Path(tempfile.mkdtemp(prefix="annuali-")),
        extra={"LEGAL_TODAY": OLTRE.isoformat(), "LEGAL_NOW": f"{OLTRE}T12:00:00", "TZ": "UTC"})
    chiamate = {"calcolo_irpef": {"reddito_complessivo": 52000, "anno_fiscale": ultimo},
                "calcolo_tfr": {"retribuzione_annua_lorda": 30000, "anni_servizio": 5}}
    meta = {n: (r["result"].get("_meta") or {}).get("mcp-legal-it/data_warnings")
            for n, r in call_tools(env, list(chiamate), chiamate, timeout=60).items()}
    assert not meta["calcolo_irpef"]
    assert [a["stato"] for a in meta["calcolo_tfr"]] == ["scaduta"]


def test_no_acceptance_unlocks_a_year_the_table_does_not_have():
    anno = PERIODICHE["irpef_scaglioni"].copre_fino_a.year + 1
    r = _chiama(f"{anno}-02-01", {"calcolo_irpef": {
        "reddito_complessivo": 52000, "anno_fiscale": anno, "accetta_precisione": "STIMATO"}})["calcolo_irpef"]
    assert r["errore"] == "dati_non_affidabili"


@pytest.mark.parametrize("nome, argomenti", [
    ("calcolo_irpef", {"reddito_complessivo": 52000}),            # expired table
    ("interessi_legali", {"capitale": 1000, "data_inizio": "2024-01-01", "data_fine": "2024-12-31"}),  # in order
    ("ricerca_codici_ateco", {"keyword": "avvocato"}),            # unverified table
])
def test_an_invented_grade_is_refused_and_never_reported_as_accepted(nome, argomenti):
    r = _chiama("2027-02-01", {nome: {**argomenti, "accetta_precisione": "BOH"}})[nome]
    assert "«BOH»" in r["errore"] and r["valori_ammessi"] == ["ESATTO", "INDICATIVO", "STIMATO"]
    assert "accettata" not in str(r)


def test_a_grade_in_lower_case_counts_and_a_blank_one_is_absent():
    dati = {"keyword": "avvocato"}
    minuscolo = _chiama("2026-12-15", {"ricerca_codici_ateco": {**dati, "accetta_precisione": "stimato"}})
    assert "«" not in str(minuscolo["ricerca_codici_ateco"])[:200]
    vuoto = _chiama("2026-12-15", {"ricerca_codici_ateco": {**dati, "accetta_precisione": ""}})
    assert vuoto == _chiama("2026-12-15", {"ricerca_codici_ateco": dati})


def test_the_default_year_says_it_is_no_longer_the_running_one():
    """`anno` defaults to 2026 for the whole 3.x series: from 2027 the answer has to say so."""
    chiamate = {n: ANNO_INDICATO[n][2] for n in ANNO_PREDEFINITO}
    assert all("avvertenza" not in r for r in _chiama("2026-12-31", chiamate).values())
    for nome, r in _chiama("2027-01-01", chiamate).items():
        assert "2026" in r["avvertenza"] and "anno: 2027" in r["avvertenza"], nome


def test_a_result_that_does_not_read_the_yearly_figure_is_not_withheld():
    chiamate = {"pignoramento_stipendio": {"stipendio_netto_mensile": 1500},
                "pensione_reversibilita": {"pensione_de_cuius": 20000, "beneficiari": {"coniuge": True}}}
    for nome, r in _chiama(OLTRE.isoformat(), chiamate).items():
        assert "errore" not in r and "avvisi_dati" not in r, nome


def test_a_pension_garnishment_is_refused_only_when_the_amount_matters():
    base = ARGOMENTI["pignoramento_stipendio"]

    def prova(**extra):
        return _chiama(OLTRE.isoformat(), {"pignoramento_stipendio": {**base, **extra}})["pignoramento_stipendio"]

    assert prova()["errore"] == "dati_non_affidabili"
    assert prova(stipendio_netto_mensile=900.0)["importo_pignorabile"] == 0
    assert "tipo_credito non riconosciuto" in prova(tipo_credito="x")["errore"]
    # The salary's quota stands; the old assegno sociale shown next to it is named as such.
    stipendio = prova(pensione=False)
    ultimo = max(_data._read("inps_pensioni")["anni"])
    assert stipendio["importo_pignorabile"] == 300.0 and ultimo in stipendio["avvertenza"]


def test_a_clock_before_the_first_assegno_sociale_does_not_crash():
    r = _chiama("2025-06-10", {"pignoramento_stipendio": {"stipendio_netto_mensile": 1500}})
    assert r["pignoramento_stipendio"]["importo_pignorabile"] == 300.0


def test_the_callers_own_assegno_sociale_unlocks_the_pension_garnishment():
    chiamata = {**ARGOMENTI["pignoramento_stipendio"], "assegno_sociale_mensile": 600.0}
    r = _chiama(OLTRE.isoformat(), {"pignoramento_stipendio": chiamata})["pignoramento_stipendio"]
    assert r["minimo_impignorabile_pensioni"] == 1200.0 and "avvisi_dati" not in r


#: Year-bound values allowed in the code, each with its reason.
AMMESSI = {
    ("parcelle_professionisti.py", "_ENASARCO_ALIQUOTE"): "statutory scale, closed in 2020",
    ("parcelle_professionisti.py", "fattura_enasarco"): "default kept by the 3.x promise, flagged above",
    ("parcelle_professionisti.py", "ricevuta_prestazione_occasionale"): "same",
    ("proprieta_successioni.py", "_ANNO_CONTRATTI_AGEVOLATI"): "the year of the contract is the rule itself (art. 360-quinquies)",
}


def _anno(nodo: ast.AST | None) -> bool:
    return isinstance(nodo, ast.Constant) and isinstance(nodo.value, int) and 2015 <= nodo.value <= 2100


def _valori_annuali(sorgente: str) -> set[str]:
    """Names of assignments holding a year or a year-keyed dict, and of functions defaulting to a year."""
    out = set()
    for n in ast.walk(ast.parse(sorgente)):
        if isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None:
            if _anno(n.value) or any(isinstance(d, ast.Dict) and any(_anno(k) for k in d.keys)
                                     for d in ast.walk(n.value)):
                bersagli = n.targets if isinstance(n, ast.Assign) else [n.target]
                out |= {ast.unparse(t) for t in bersagli}
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if any(_anno(d) for d in [*n.args.defaults, *n.args.kw_defaults]):
                out.add(n.name)
    return out


def test_no_yearly_figure_is_written_in_the_code():
    trovati = {(f.name, nome) for f in TOOLS_DIR.glob("*.py")
               for nome in _valori_annuali(f.read_text(encoding="utf-8"))}
    assert trovati == set(AMMESSI), "move the value to a table with `copre_fino_a`"


@pytest.mark.parametrize("sorgente", ["_X = {2026: 1.0}", "_ANNO: int = 2026", "def f(anno=2026): ..."])
def test_the_scan_sees_each_shape(sorgente):
    assert _valori_annuali(sorgente)


#: How a docstring names a source that is renewed every year.
FONTE_ANNUALE = re.compile(r"(?i)\bcirc(?:\.|olare) +INPS|INPS +circ|\b(?:importi|valori|massimal[ei]|aliquota) +20\d\d")
#: Its yearly items are minor in an estimate that asks for a notary's quote.
STIME = {"costi_costituzione"}


def test_a_tool_citing_a_yearly_source_reads_a_periodic_table():
    citano = {t["name"] for t in tools() if FONTE_ANNUALE.search(t.get("description") or "")}
    assert "assegno_unico" in citano
    assert not citano - set(ANNUALI) - STIME
