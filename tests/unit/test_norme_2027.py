"""Norms that change on 1 January 2027 without changing a figure: what the answer cites and warns about.

Sources read on 2 January 2027: L. 242/2026 (GU n. 302 of 30/12/2026, S.O. 48), d.l. 244/2026 (GU n. 303 of
31/12/2026), and the testi unici on Normattiva (D.Lgs. 173/2024, 33/2025, 117/2026).
"""

import importlib

import pytest

from .mcp_harness import tool_body

CASI = [
    ("dichiarazione_redditi", "detrazione_figli", {"reddito_complessivo": 30000, "n_figli_over21": 1}, "917/1986", "art. 12"),
    ("dichiarazione_redditi", "detrazione_coniuge", {"reddito_complessivo": 30000}, "917/1986", "art. 12"),
    ("dichiarazione_redditi", "detrazione_altri_familiari", {"reddito_complessivo": 30000, "n_familiari": 1}, "917/1986", "art. 12"),
    ("dichiarazione_redditi", "detrazione_lavoro_dipendente", {"reddito_complessivo": 30000}, "917/1986", "art. 13"),
    ("dichiarazione_redditi", "detrazione_pensione", {"reddito_complessivo": 30000}, "917/1986", "art. 13"),
    ("dichiarazione_redditi", "detrazione_assegno_coniuge", {"reddito_complessivo": 30000}, "TUIR", "art. 13"),
    ("dichiarazione_redditi", "detrazione_canone_locazione", {"reddito_complessivo": 12000, "canone_annuo": 6000}, "917/1986", "art. 16"),
    ("dichiarazione_redditi", "ravvedimento_operoso", {"imposta_dovuta": 1000, "giorni_ritardo": 20, "data_scadenza": "2026-06-30"}, "472/1997", "artt. 14 e 38 D.Lgs. 173/2024"),
    ("dichiarazione_redditi", "acconto_irpef", {"imposta_anno_precedente": 3000}, "69/1989", "art. 72 D.Lgs. 33/2025"),
    ("dichiarazione_redditi", "acconto_cedolare_secca", {"imposta_anno_precedente": 3000}, "23/2011", "art. 203, comma 4, D.Lgs. 117/2026"),
]


def _chiama(modulo, nome, oggi, monkeypatch, **argomenti):
    monkeypatch.setenv("LEGAL_TODAY", oggi)
    return tool_body(getattr(importlib.import_module(f"mcp_legal_it.tools.{modulo}"), nome))(**argomenti)


@pytest.mark.parametrize("modulo,nome,argomenti,prima,dopo", CASI, ids=[c[1] for c in CASI])
def test_the_norm_follows_the_year_and_the_figures_do_not(monkeypatch, modulo, nome, argomenti, prima, dopo):
    vecchia = _chiama(modulo, nome, "2026-12-31", monkeypatch, **argomenti)
    nuova = _chiama(modulo, nome, "2027-01-01", monkeypatch, **argomenti)
    campo = "riferimento_normativo"
    assert prima in vecchia[campo] and "117/2026" not in vecchia[campo] and "173/2024" not in vecchia[campo]
    assert dopo.lower() in nuova[campo].lower()
    senza = [{k: v for k, v in r.items() if k not in (campo, "dati_applicati", "avvisi_dati")} for r in (vecchia, nuova)]
    assert senza[0] == senza[1]


@pytest.mark.parametrize("oggi,norma", [("2026-12-31", "art. 3 co. 11 D.Lgs. 23/2011"), ("2027-01-01", "art. 206 co. 3 D.Lgs. 117/2026")])
def test_no_istat_update_under_cedolare_secca(monkeypatch, oggi, norma):
    r = _chiama("rivalutazioni_istat", "adeguamento_canone_locazione", oggi, monkeypatch, canone_annuo=6000,
                data_stipula="2024-01-01", data_adeguamento="2025-01-01", cedolare_secca=True)
    assert norma in r["errore"]


def test_legal_aid_application_of_2027(monkeypatch):
    # Art. 1 co. 871 L. 242/2026: arts. 78, 79 and 126 D.P.R. 115/2002. The thresholds do not change.
    prima = _chiama("procedura_civile", "gratuito_patrocinio", "2026-12-31", monkeypatch, reddito_richiedente=10000)
    dopo = _chiama("procedura_civile", "gratuito_patrocinio", "2027-01-01", monkeypatch, reddito_richiedente=10000)
    avvisi = " ".join(dopo.pop("istanza_dal_2027"))
    assert dopo == prima and "autenticata dal difensore" in avvisi and "anticipata e provvisoria" in avvisi
    penale = _chiama("procedura_civile", "gratuito_patrocinio", "2027-01-01", monkeypatch, reddito_richiedente=10000, ambito="penale")
    assert "anticipata e provvisoria" not in " ".join(penale["istanza_dal_2027"])  # art. 126 is not for criminal cases


def test_first_home_terms_of_2027(monkeypatch):
    # Art. 1 co. 158-159 L. 242/2026: two years instead of eighteen months and of one year.
    argomenti = {"prezzo": 200000, "prima_casa": True}
    prima = _chiama("proprieta_successioni", "imposte_compravendita", "2026-12-31", monkeypatch, **argomenti)
    dopo = _chiama("proprieta_successioni", "imposte_compravendita", "2027-01-01", monkeypatch, **argomenti)
    assert "condizioni_prima_casa" not in prima and "due anni" in dopo["condizioni_prima_casa"]
    assert dopo["imposta_registro"] == prima["imposta_registro"]
    assert "condizioni_prima_casa" not in _chiama(
        "proprieta_successioni", "imposte_compravendita", "2027-01-01", monkeypatch, prezzo=200000)


def test_contributions_owed_by_public_bodies(monkeypatch):
    # Art. 1 co. 8 d.l. 244/2026: art. 3 co. 10-bis and 10-ter L. 335/1995, until 31/12/2027.
    argomenti = {"tipo_diritto": "contributi_previdenziali", "data_evento": "2020-03-01"}
    prima = _chiama("varie", "prescrizione_diritti", "2026-12-31", monkeypatch, **argomenti)
    dopo = _chiama("varie", "prescrizione_diritti", "2027-01-02", monkeypatch, **argomenti)
    assert not any("10-bis" in a for a in prima["avvertenze"]) and any("10-bis" in a for a in dopo["avvertenze"])
