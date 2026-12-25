"""Defects found by recomputing blind, from the law, the calculators never tried before (25/12/2026)."""

import importlib

import pytest


def _call(modulo, nome, **kw):
    f = getattr(importlib.import_module(f"mcp_legal_it.tools.{modulo}"), nome)
    return getattr(f, "fn", f)(**kw)


# --- note_iscrizione_ruolo: an unknown rite was read as an ordinary case -------------------------

def test_sfratto_pays_half_the_contributo():
    r = _call("atti_giudiziari", "note_iscrizione_ruolo", tipo_procedimento="sfratto", valore_causa=12000)
    assert r["contributo_unificato"] == 118.5  # art. 13 co. 1 c) and co. 3 DPR 115/2002


def test_unknown_rite_is_refused():
    r = _call("atti_giudiziari", "note_iscrizione_ruolo", tipo_procedimento="tar", valore_causa=12000)
    assert "errore" in r and "cognizione_ordinaria" in r["valori_ammessi"]


def test_missing_value_warns_about_the_presumption():
    r = _call("atti_giudiziari", "note_iscrizione_ruolo", tipo_procedimento="cognizione")
    assert r["contributo_unificato"] is None and "art. 13 co. 6" in r["note"]


# --- letters and claims that depend on facts not asked ------------------------------------------

def test_sollecito_says_when_the_commercial_rate_is_not_due():
    kw = dict(creditore="A", debitore="B", importo=3000, data_scadenza="2026-06-30", data_sollecito="2026-09-30")
    assert "NON inviare" in _call("atti_giudiziari", "sollecito_pagamento", **kw)["da_verificare_prima_dell_invio"][0]
    con_tasso = _call("atti_giudiziari", "sollecito_pagamento", tasso_mora=30, **kw)
    assert "usura" in con_tasso["da_verificare_prima_dell_invio"][0]


def test_sfratto_states_the_twenty_days():
    r = _call("atti_giudiziari", "sfratto_morosita", locatore="A", conduttore="B", immobile="x",
              canone_mensile=800, mensilita_insolute=1, data_contratto="2023-01-01")
    assert "venti giorni" in r["da_verificare_prima_della_notifica"][0]


def test_short_letting_shows_the_21_per_cent_of_the_identified_unit():
    r = _call("proprieta_successioni", "cedolare_secca", canone_annuo=10000, tipo_contratto="brevi")
    assert r["cedolare_secca"]["imposta"] == 2600
    assert r["cedolare_unita_individuata"]["imposta"] == 2100  # art. 4 co. 2 D.L. 50/2017


def test_travel_allowance_is_declared_an_estimate():
    r = _call("fatturazione_avvocati", "spese_trasferta_avvocati", km_distanza=10, ore_assenza=5)
    assert "STIMA" in r["voci"][0]["voce"] and "STIMA" in r["note"][0]


# --- quorum -------------------------------------------------------------------------------------

def test_closed_spa_present_majority_with_exactly_half_in_favour():
    r = _call("diritto_societario", "quorum_assembleari", tipo_societa="spa", tipo_delibera="straordinaria",
              capitale_totale=100000, capitale_presente=60000, voti_favorevoli=50000)
    assert (r["raggiunto_costitutivo"], r["raggiunto_deliberativo"], r["delibera_valida"]) == (True, False, False)


# --- look-ups that answered "no" to valid input ---------------------------------------------------

def test_tax_code_search_matches_every_word():
    assert "4001" in _call("dichiarazione_redditi", "cerca_codice_tributo", query="IRPEF saldo")


@pytest.mark.parametrize("scritta", ["00743110157", "IT00743110157", "IT 007 4311 0157", "it-00743110157"])
def test_vat_number_prefix_and_separators(scritta):
    assert _call("varie", "verifica_partita_iva", partita_iva=scritta)["valido"] is True


def test_cohabitant_follows_the_spouse():
    r = _call("risarcimento_danni", "danno_parentale", vittima="convivente", superstite="convivente")
    sposi = _call("risarcimento_danni", "danno_parentale", vittima="coniuge", superstite="coniuge")
    assert r["importo_massimo"] == sposi["importo_massimo"] and "co. 49" in r["avvertenza"]


# --- decoded tax code -----------------------------------------------------------------------------

def test_two_possible_centuries_and_wrong_check_character(monkeypatch):
    monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
    r = _call("varie", "decodifica_codice_fiscale", codice_fiscale="RSSMRA20A41H501V")
    assert "2020 o del 1920" in r["nota"] and "NON VALIDO" in r["nota"]
    certo = _call("varie", "decodifica_codice_fiscale", codice_fiscale="RSSMRA80A01H501U")
    assert "ATTENZIONE" not in certo["nota"] and "NON VALIDO" not in certo["nota"]


# --- bonds: a quote per 100 read as an amount ------------------------------------------------------

def test_quote_instead_of_amount_is_refused_with_the_amount():
    r = _call("investimenti", "rendimento_bot", valore_nominale=10000, prezzo_acquisto=97.5, giorni_scadenza=365)
    assert "9.750,00" in r["errore"]
    b = _call("investimenti", "rendimento_btp", valore_nominale=10000, prezzo_acquisto=95, cedola_annua_pct=3, anni_scadenza=10)
    assert "9.500,00" in b["errore"]
    assert "errore" not in _call("investimenti", "rendimento_bot", valore_nominale=100, prezzo_acquisto=97.5, giorni_scadenza=365)
