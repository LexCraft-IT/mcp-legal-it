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
    r = _call(diritto_penale, "pena_concordata", pena_base_mesi=46.5, attenuanti_generiche=False)  # 31 months
    assert r["pena_finale_mesi"] == 31 and r["sospendibile"] is False


def test_plea_bargain_without_the_reduction_is_not_refused_outright():
    r = _call(diritto_penale, "pena_concordata", pena_base_mesi=72, attenuanti_generiche=False, diminuente_rito=False)
    assert r["esito_patteggiamento"].startswith("da verificare") and "48" in r["esito_patteggiamento"]
    r = _call(diritto_penale, "pena_concordata", pena_base_mesi=36, attenuanti_generiche=False, diminuente_rito=False)
    assert r["sospendibile"] is None and "24" in r["nota_sospensione"]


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
    assert "presunzione di pagamento" in r["esito"]
    vecchio = _call(varie, "prescrizione_diritti", tipo_diritto="crediti_professionisti", data_evento="2010-01-10")
    assert "termine ordinario" in vecchio["esito"]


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


def _breach(misure, **kw):
    dati = dict(tipo_violazione="confidenzialita", categorie_dati=["dati sanitari"], n_interessati=2000,
                dati_particolari=True, impatto="alto", misure_protezione=misure)
    return _call(privacy_gdpr, "valutazione_data_breach", **{**dati, **kw})


@pytest.mark.parametrize("misure", [
    ["cifratura AES-256"], ["dati non cifrati"], ["cifrati solo in parte"], ["dati cifrati, chiave sottratta anch'essa"],
    ["cifratura dischi", "chiave compromessa"], ["dati cifrati dal ransomware"], ["cifratura prevista per il 2027"],
    ["dati in chiaro", "backup cifrato"], ["encryption: none"], ["cifratura non violata"], ["pseudonimizzazione"],
])
def test_no_wording_of_a_measure_excludes_the_communication(misure):
    r = _breach(misure)
    assert r["comunicazione_interessati"] is True and r["notifica_garante"] is True


def test_only_the_declared_unintelligibility_excludes_it():
    r = _breach(["cifratura AES-256"], dati_incomprensibili=True)
    assert r["comunicazione_interessati"] is False and r["notifica_garante"] is True  # art. 33 stays separate
    assert _breach([], dati_incomprensibili=True, tipo_violazione="disponibilita")["comunicazione_interessati"] is True
    assert "dati_incomprensibili=True" in " ".join(_breach(["cifratura AES-256"])["azioni_consigliate"])


@pytest.mark.parametrize("dpo", ["non nominato", "nessuno", "N/D", "da nominare", "no", "non è stato nominato", "DPO non designato"])
def test_a_dpo_that_does_not_exist_is_not_a_contact(dpo):
    base = dict(data_violazione="2026-12-24", data_scoperta="2026-12-24", descrizione="d", categorie_dati=["e"],
                n_interessati=1, conseguenze="c", misure_adottate=["blocco account"])
    r = _call(privacy_gdpr, "genera_notifica_data_breach", titolare="X", dpo=dpo, **base)
    assert r["elementi_art33_3"]["b_contatti_dpo"] is False and r["tutti_elementi_presenti"] is False
    vero = _call(privacy_gdpr, "genera_notifica_data_breach", titolare="X", dpo="Nora Nonni, dpo@studio.it", **base)
    assert vero["elementi_art33_3"]["b_contatti_dpo"] is True


def _informativa(**kw):
    base = dict(titolare="X", finalita=["a"], basi_giuridiche=["contratto"], categorie_dati=["b"], destinatari=["c"],
                periodo_conservazione="1 anno")
    return _call(privacy_gdpr, "genera_informativa_privacy", **{**base, **kw})["testo"]


@pytest.mark.parametrize("valore", ["nessuno", "non previsto", "no", "Non sono previsti trasferimenti", "nessun trasferimento"])
def test_a_notice_never_declares_what_the_field_denies(valore):
    assert "PAESI TERZI" not in _informativa(trasferimento_extra_ue=valore)
    assert "adotta un processo decisionale" not in _informativa(decisioni_automatizzate=valore)
    assert "ha designato" not in _informativa(dpo=valore)


def test_a_notice_keeps_what_the_field_states():
    assert "PAESI TERZI" in _informativa(trasferimento_extra_ue="Stati Uniti (fornitore cloud)")
    assert "PAESI TERZI" in _informativa(trasferimento_extra_ue="Non solo UE: anche India")
    assert "adotta un processo decisionale" in _informativa(decisioni_automatizzate="punteggio di credito")


@pytest.mark.parametrize("tipo,finalita,vietata", [
    ("gestione clienti", "invio ordini, senza marketing", "B2C_marketing"),
    ("studio", "nessuna ricerca scientifica", "ricerca_scientifica"),
])
def test_a_denied_purpose_does_not_choose_the_legal_basis(tipo, finalita, vietata):
    r = _call(privacy_gdpr, "analisi_base_giuridica", tipo_trattamento=tipo, contesto="B2C", finalita=finalita)
    assert r["voce_matrice"] != vietata or "Nessuna parola chiave" in r["selezione_voce"]


@pytest.mark.parametrize("lista,voce,conta", [
    ("fattori_attenuanti", "nessuna cooperazione con il Garante", False),
    ("fattori_attenuanti", "Cooperazione piena con l'autorità", True),
    ("fattori_attenuanti", "Assenza di profitto dalla violazione", True),
    ("fattori_aggravanti", "non doloso", False),
    ("fattori_aggravanti", "Mancata cooperazione con il Garante", True),
])
def test_a_factor_that_says_the_opposite_does_not_move_the_fine(lista, voce, conta):
    r = _call(privacy_gdpr, "calcolo_sanzione_gdpr", tipo_violazione="art83_5", fatturato_annuo=1e7, gravita="media",
              accetta_precisione="STIMATO", **{lista: [voce]})["fattori_analisi"]
    assert (r["moltiplicatore_applicato"] != 1.0) is conta and (voce in r["non_contati"]) is not conta


def test_divorce_needs_more_than_the_time():
    r = _call(scadenze_termini, "termini_separazione_divorzio", data_evento="2026-01-10", tipo="separazione_giudiziale")
    assert "giudicato" in r["nota"] and "473-bis.49" in r["nota"]


def test_child_allowance_from_18_to_21_has_conditions():
    r = _call(dichiarazione_redditi, "assegno_unico", isee=20000, n_figli=1, eta_figli=[20], anno=2026)
    assert "studia" in r["dettaglio_figli"][0]["nota"] and r["condizioni_da_verificare"]


@pytest.mark.parametrize("frase,trovato", [
    ("Questo Data Processing Agreement ex art. 28 GDPR vincola le parti.", True),
    ("Questo documento non costituisce un accordo sul trattamento dei dati.", False),
    ("We do not provide a Data Processing Addendum.", False),
    ("Non offriamo un Data Processing Agreement né un accordo ai sensi dell'art. 28 GDPR.", False),
])
def test_a_page_that_denies_the_dpa_is_not_a_dpa(frase, trovato):
    from mcp_legal_it.lib.dpa_probe.judge import giudica_html
    titolo = "Data Processing Agreement" if trovato else "Assistenza"
    html = f"<html><head><title>{titolo}</title></head><body><p>{frase}</p><p>Le istruzioni documentate e i sub-responsabili sono spiegati a parte.</p></body></html>"
    assert (giudica_html(html, "https://esempio.it/dpa").verdetto != "non_trovato") is trovato
