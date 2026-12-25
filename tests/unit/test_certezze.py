"""Answers must not state as certain what depends on something the tool was not told (25 December 2026)."""

import pytest

from mcp_legal_it.tools import crisi_impresa, dichiarazione_redditi, diritto_penale, diritto_societario, privacy_gdpr, scadenze_termini, varie


def _call(modulo, nome, **kw):
    fn = getattr(modulo, nome)
    return getattr(fn, "fn", fn)(**kw)


def test_plea_bargain_over_two_years_depends_on_offence_and_recidivism():
    r = _call(diritto_penale, "pena_concordata", pena_base_mesi=72)  # 32 months
    assert r["patteggiamento_possibile"] is True and r["esito_patteggiamento"].startswith("da verificare")
    assert any("1-bis" in c for c in r["condizioni_da_verificare"])
    breve = _call(diritto_penale, "pena_concordata", pena_base_mesi=36)
    assert not any("1-bis" in c for c in breve["condizioni_da_verificare"])
    assert _call(diritto_penale, "pena_concordata", pena_base_mesi=136)["esito_patteggiamento"].startswith("non ammissibile")


def test_suspended_sentence_depends_on_age_up_to_three_years():
    def pena(mesi):
        return _call(diritto_penale, "pena_concordata", pena_base_mesi=mesi, attenuanti_generiche=False, diminuente_rito=False)
    assert pena(24)["sospendibile"] is True
    assert pena(30)["sospendibile"] is None and "70 anni" in pena(30)["nota_sospensione"]
    # three years are for minors, and plea bargaining is excluded before the juvenile court
    assert pena(31)["sospendibile"] is False


def test_plea_bargain_without_the_reduction_is_not_refused_outright():
    r = _call(diritto_penale, "pena_concordata", pena_base_mesi=72, attenuanti_generiche=False, diminuente_rito=False)
    assert r["esito_patteggiamento"].startswith("da verificare") and "48" in r["esito_patteggiamento"]


def test_alcohol_below_the_limit_is_not_free_for_every_driver():
    r = _call(varie, "tasso_alcolemico", sesso="M", peso_kg=100, unita_alcoliche=1.75, ore_trascorse=0)
    assert r["tasso_attuale_g_l"] == 0.3 and "186-bis" in r["sanzione"] and r["non_verificato"]


def test_red_light_suspension_starts_from_the_second_violation():
    for chiave in ("semaforo_rosso", "cintura", "precedenza", "distanza_sicurezza_collisione"):
        r = _call(varie, "decurtazione_punti_patente", violazione=chiave)
        assert r["sanzione_accessoria"].startswith("Dalla seconda violazione in due anni")
        assert any("218-ter" in n for n in r["non_verificato"])


def test_civil_limitation_over_says_what_it_depends_on(monkeypatch):
    monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
    r = _call(varie, "prescrizione_diritti", tipo_diritto="risarcimento_rca", data_evento="2020-01-10")
    assert r["prescritto"] is True and "solo se" in r["esito"]
    assert any("2947 co. 3" in a for a in r["avvertenze"])


def test_professional_fees_are_presumed_paid_not_extinguished(monkeypatch):
    monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
    r = _call(varie, "prescrizione_diritti", tipo_diritto="crediti_professionisti", data_evento="2020-01-10")
    assert "non è estinto" in r["esito"]


def test_liquidating_composition_needs_the_external_contribution():
    r = _call(crisi_impresa, "concordato_preventivo", creditori_privilegiati=200000, creditori_chirografari=500000,
              proposta_pct_chirografari=20, tipo="liquidatorio")
    assert r["esito"].startswith("da verificare") and any("10%" in c for c in r["condizioni_da_verificare"])


def test_two_years_do_not_end_an_obligation():
    base = dict(ricavi=1e6, attivo=1e6, dipendenti=5)
    prima = dict(ricavi_precedente=9e6, attivo_precedente=9e6, dipendenti_precedente=50)
    for kw in (base, {**base, **prima}, {**base, "ricavi_precedente": 1e6, "attivo_precedente": 1e6, "dipendenti_precedente": 5}):
        r = _call(diritto_societario, "soglie_organo_controllo_srl", **kw)
        assert r["obbligo_nomina"] is None and r["esito"].startswith("da verificare")


def test_encrypted_data_breach_depends_on_the_key():
    r = _call(privacy_gdpr, "valutazione_data_breach", tipo_violazione="confidenzialita", categorie_dati=["email"],
              n_interessati=500, misure_protezione=["cifratura AES-256"])
    assert r["esito_comunicazione"].startswith("da verificare")
    assert not any("ha escluso" in a for a in r["azioni_consigliate"])


@pytest.mark.parametrize("misura", ["dati non cifrati", "nessuna cifratura", "senza crittografia", "cifratura assente",
                                    "not encrypted", "archivio decifrato", "cifratura parziale"])
def test_a_measure_that_denies_encryption_never_opens_the_exemption(misura):
    r = _call(privacy_gdpr, "valutazione_data_breach", tipo_violazione="confidenzialita", categorie_dati=["dati sanitari"],
              n_interessati=2000, dati_particolari=True, impatto="alto", misure_protezione=[misura])
    assert r["cifratura_attiva"] is False and r["comunicazione_interessati"] is True


def test_divorce_needs_more_than_the_time():
    r = _call(scadenze_termini, "termini_separazione_divorzio", data_evento="2026-01-10", tipo="separazione_giudiziale")
    assert "giudicato" in r["nota"] and "473-bis.49" in r["nota"]


def test_child_allowance_from_18_to_21_has_conditions():
    r = _call(dichiarazione_redditi, "assegno_unico", isee=20000, n_figli=1, eta_figli=[20], anno=2026)
    assert "studia" in r["dettaglio_figli"][0]["nota"] and r["condizioni_da_verificare"]
