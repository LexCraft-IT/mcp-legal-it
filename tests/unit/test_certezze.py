"""Answers must not state as certain what depends on something the tool was not told (25 December 2026)."""

from mcp_legal_it.tools import crisi_impresa, dichiarazione_redditi, diritto_penale, diritto_societario, privacy_gdpr, varie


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
    assert pena(31)["sospendibile"] is None and "70 anni" not in pena(31)["nota_sospensione"]
    assert pena(37)["sospendibile"] is False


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


def test_liquidating_composition_needs_the_external_contribution():
    r = _call(crisi_impresa, "concordato_preventivo", creditori_privilegiati=200000, creditori_chirografari=500000,
              proposta_pct_chirografari=20, tipo="liquidatorio")
    assert r["esito"].startswith("da verificare") and any("10%" in c for c in r["condizioni_da_verificare"])


def test_one_year_below_the_limits_does_not_end_an_obligation():
    r = _call(diritto_societario, "soglie_organo_controllo_srl", ricavi=1e6, attivo=1e6, dipendenti=5)
    assert r["obbligo_nomina"] is None and r["esito"] == "da verificare"


def test_encrypted_data_breach_depends_on_the_key():
    r = _call(privacy_gdpr, "valutazione_data_breach", tipo_violazione="confidenzialita", categorie_dati=["email"],
              n_interessati=500, misure_protezione=["cifratura AES-256"])
    assert r["esito_comunicazione"].startswith("da verificare")


def test_child_allowance_from_18_to_21_has_conditions():
    r = _call(dichiarazione_redditi, "assegno_unico", isee=20000, n_figli=1, eta_figli=[20], anno=2026)
    assert "studia" in r["dettaglio_figli"][0]["nota"] and r["condizioni_da_verificare"]
