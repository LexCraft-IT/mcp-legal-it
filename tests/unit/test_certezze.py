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
    for misura in ("dati non cifrati", "chiave compromessa", "archivio in chiaro", "dati non sono cifrati", "cifratura non attiva",
                   "chiave esposta"):
        r = _breach(["cifratura", misura], dati_incomprensibili=True)
        assert r["comunicazione_interessati"] is True and r["esito_comunicazione"].startswith("da verificare")
    for misura in ("cifratura, chiave non compromessa", "tutti i dati cifrati con AES-256", "backup giornaliero", "MFA",
                   "cifratura AES-256, chiave custodita in HSM", "dischi cifrati con BitLocker",
                   "cifratura del database, chiavi non compromesse"):
        assert _breach(["cifratura AES-256", misura], dati_incomprensibili=True)["comunicazione_interessati"] is False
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
    altro = _call(privacy_gdpr, "genera_notifica_data_breach", titolare="X", dpo=dpo,
                  punto_contatto="DPO non nominato; scrivere a privacy@studio.it",
                  **{**base, "misure_adottate": ["Non sono state riattivate le credenziali rubate", "nessuna"]})
    assert altro["elementi_art33_3"]["b_contatti_dpo"] is True and "credenziali rubate" in altro["testo"]


def _informativa_r(**kw):
    base = dict(titolare="X, info@x.it", finalita=["a"], basi_giuridiche=["contratto"], categorie_dati=["b"], destinatari=["c"],
                periodo_conservazione="1 anno")
    return _call(privacy_gdpr, "genera_informativa_privacy", **{**base, **kw})


def _informativa(**kw):
    return _informativa_r(**kw)["testo"]


DICHIARAZIONI = ("potranno essere trasferiti verso paesi terzi", "Il Titolare adotta un processo", "Il titolare ha designato",
                 "Il titolare ha nominato", "[DA VERIFICARE")


@pytest.mark.parametrize("valore", ["nessuno", "non previsto", "no", "n/d", "-", "DPO: non nominato"])
def test_a_plain_denial_is_an_empty_field_and_the_answer_says_so(valore):
    r = _informativa_r(trasferimento_extra_ue=valore, decisioni_automatizzate=valore, dpo=valore)
    assert not any(d in r["testo"] for d in DICHIARAZIONI) and "PAESI TERZI" not in r["testo"]
    assert sum("letto come campo vuoto" in a for a in r["avvertenze"]) == 3


@pytest.mark.parametrize("campo,valori", [
    ("trasferimento_extra_ue", [
        "Nessun trasferimento salvo Stati Uniti (Google)", "Non previsto, ma il fornitore ha sede in USA", "i dati restano nell'UE",
        "Abbiamo dismesso i server negli Stati Uniti", "Google LLC, Mountain View, California", "U.S.A.", "niente server esteri",
        "Trasferimento previsto verso gli Stati Uniti per il servizio newsletter", "I dati restano sui server dello studio a Milano",
    ]),
    ("decisioni_automatizzate", [
        "Nessuna decisione automatizzata salvo lo scoring del credito", "l'algoritmo è stato dismesso a giugno",
        "Profilazione degli acquisti per offerte mirate; nessun effetto giuridico", "niente profilazione",
    ]),
    ("dpo", [
        "non abbiamo un DPO", "DPO non nominato; scrivere a privacy@studio.it", "l'ex DPO era dpo@alfa.it", "vacante",
        "DPO designato ex art. 37 GDPR: dpo@asl.it", "Studio Rossi, no-reply@studio.it",
    ]),
])
def test_a_notice_reports_the_text_and_states_nothing_of_its_own(campo, valori):
    for valore in valori:
        r = _informativa_r(garanzia_trasferimento="clausole standard", conferimento="facoltativo", **{campo: valore})
        assert valore in r["testo"], valore
        assert not any(d in r["testo"] for d in DICHIARAZIONI), valore
        assert campo != "decisioni_automatizzate" or "non adotta alcun processo" not in r["testo"]
        assert any(a.startswith(f"{campo}: riportato com'è") for a in r["avvertenze"])
        if campo == "dpo":
            dipendenti = _call(privacy_gdpr, "genera_informativa_dipendenti", titolare="X", dpo=valore)["testo"]
            assert valore in dipendenti and "ha nominato un DPO" not in dipendenti


@pytest.mark.parametrize("valore", ["da verificare", "TBD", "da definire", "non so", "da valutare"])
@pytest.mark.parametrize("campo", ["dpo", "trasferimento_extra_ue", "decisioni_automatizzate"])
def test_an_open_question_is_neither_a_content_nor_a_denial(campo, valore):
    r = _informativa_r(garanzia_trasferimento="clausole standard", conferimento="facoltativo", **{campo: valore})
    assert "[DA COMPLETARE" in r["testo"] and campo in r["campi_da_completare"] and r["tutti_elementi_presenti"] is False
    assert campo != "decisioni_automatizzate" or "non adotta alcun" not in r["testo"]


@pytest.mark.parametrize("tipo,finalita,vietata", [
    ("gestione clienti", "invio ordini, senza marketing", "B2C_marketing"),
    ("studio", "nessuna ricerca scientifica", "ricerca_scientifica"),
    ("gestione clienti", "marketing escluso", "B2C_marketing"),
    ("gestione clienti", "newsletter: no", "B2C_marketing"),
    ("gestione clienti", "mai per marketing", "B2C_marketing"),
])
def test_a_denied_purpose_does_not_choose_the_legal_basis(tipo, finalita, vietata):
    r = _call(privacy_gdpr, "analisi_base_giuridica", tipo_trattamento=tipo, contesto="B2C", finalita=finalita)
    assert r["voce_matrice"] != vietata


@pytest.mark.parametrize("finalita", [
    "newsletter ai clienti (esclusi i minori)", "non solo assistenza ma anche marketing", "clienti senza account: newsletter",
])
def test_a_denial_of_something_else_keeps_the_legal_basis(finalita):
    r = _call(privacy_gdpr, "analisi_base_giuridica", tipo_trattamento="clienti", contesto="B2C", finalita=finalita)
    assert r["base_consigliata"] == "consenso" and "negazione" in r["selezione_voce"]


@pytest.mark.parametrize("lista,voce,conta", [
    ("fattori_attenuanti", "nessuna cooperazione con il Garante", False),
    ("fattori_attenuanti", "Cooperazione piena con l'autorità", True),
    ("fattori_attenuanti", "Assenza di profitto dalla violazione", True),
    ("fattori_aggravanti", "non doloso", False),
    ("fattori_aggravanti", "Mancata cooperazione con il Garante", True),
    ("fattori_attenuanti", "cooperazione assente", False),
    ("fattori_attenuanti", "misure correttive non adottate", False),
    ("fattori_attenuanti", "adottate senza indugio misure correttive", False),  # not an entry of the table: to be checked
    ("fattori_attenuanti", "Misure correttive immediate", True),
    ("fattori_attenuanti", "cooperazione scarsa", False),
    ("fattori_attenuanti", "omessa notifica", False),
    ("fattori_attenuanti", "nessun precedente, ma cooperazione assente", False),
    ("fattori_aggravanti", "Non dolosa ma gravemente negligente", True),
    ("fattori_attenuanti", "assenza di precedenti", True),
    ("fattori_aggravanti", "Trattamento senza consenso di dati particolari", True),
    ("fattori_aggravanti", "non solo negligenza ma dolo", True),
    ("fattori_aggravanti", "precedenti: nessuno", False),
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
    ("The Data Processing Agreement is not available.", False),
    ("Un accordo sul trattamento dei dati non è al momento disponibile.", False),
    ("Data Processing Agreement: not available", False),
    ("Our Data Processing Agreement has not been published yet.", False),
    ("L'accordo sul trattamento dei dati non è ancora pronto.", False),
    ("Data Processing Agreement: coming soon", False),
    ("No-code Platform Data Processing Agreement.", True),
    ("This Data Processing Agreement does not apply to services provided free of charge.", True),
    ("Il presente accordo sul trattamento dei dati non modifica il contratto di fornitura.", True),
    ("Per quanto non previsto dal presente accordo sul trattamento dei dati si applica il contratto.", True),
    ("Ai sensi dell'art. 28 GDPR il Responsabile non comunica i dati salvo quanto previsto dalla legge.", True),
    ("Do Not Sell My Info | Data Processing Addendum applies to art. 28 GDPR.", True),
    ("Non offriamo un Data Processing Agreement né un accordo ai sensi dell'art. 28 GDPR.", False),
])
def test_a_page_that_denies_the_dpa_is_not_a_dpa(frase, trovato):
    from mcp_legal_it.lib.dpa_probe.judge import giudica_html
    titolo = "Data Processing Agreement"  # even a page with that title may say that there is none
    html = f"<html><head><title>{titolo}</title></head><body><p>{frase}</p><p>Le istruzioni documentate e i sub-responsabili sono spiegati a parte.</p></body></html>"
    assert (giudica_html(html, "https://esempio.it/dpa").verdetto != "non_trovato") is trovato


@pytest.mark.parametrize("cookie", [
    "_fbp (Meta, attivo mai prima del consenso)", "Matomo senza cookie di terze parti", "_ga (IP non anonimizzato)",
])
def test_a_real_cookie_described_with_a_denial_stays(cookie):
    r = _call(privacy_gdpr, "genera_informativa_cookie", titolare="X", cookie_tecnici=["PHPSESSID (non persistente)"],
              sito_web="x.it", cookie_profilazione=[cookie])
    assert cookie in str(r["tabella_cookie"]) and "PHPSESSID" in str(r["tabella_cookie"])
    assert "Non utilizziamo cookie di profilazione" not in str(r) and len(r["avvertenze"]) == 2


@pytest.mark.parametrize("voce", ["nessun cookie", "non utilizzati", "nessuno", "nessun cookie di profilazione"])
def test_a_denied_cookie_is_not_declared(voce):
    r = _call(privacy_gdpr, "genera_informativa_cookie", titolare="X", cookie_tecnici=["sessione"], sito_web="x.it",
              cookie_profilazione=[voce])
    assert len(r["tabella_cookie"]) == 1 and "assenza" in r["avvertenze"][0]


def test_a_list_that_holds_only_a_denial_is_empty():
    r = _call(privacy_gdpr, "genera_informativa_cookie", titolare="X", cookie_tecnici=["sessione"], sito_web="x.it",
              cookie_analytics=["nessuno"], cookie_profilazione=["nessuno"])
    assert len(r["tabella_cookie"]) == 1


def _dpa(**kw):
    import inspect

    fn = getattr(privacy_gdpr.genera_dpa, "fn", privacy_gdpr.genera_dpa)
    obbligatori = {k: ["x"] if "list" in str(v.annotation) else "x"
                   for k, v in inspect.signature(fn).parameters.items() if v.default is v.empty}
    return fn(**{**obbligatori, "misure_sicurezza": ["cifratura"], **kw})


def test_an_empty_list_said_in_words_is_empty_in_the_agreement():
    r = _dpa(sub_responsabili=["nessun sub-responsabile"], misure_sicurezza=["nessuna"])
    assert "nessun sub-responsabile" not in r["testo"] and len(r["avvertenze"]) == 2
    assert r["tutte_clausole_presenti"] is False and "[DA COMPLETARE: indicare le misure" in r["testo"]


def test_only_named_sub_processors_are_authorised():
    r = _dpa(sub_responsabili=["Solo personale interno", "aruba", "AWS Irlanda (nessun accesso in chiaro)"])
    for voce in ("Solo personale interno", "aruba", "AWS Irlanda (nessun accesso in chiaro)"):
        assert f"  - {voce}" in r["testo"]
    assert "ai soli sub-responsabili identificati per nome" in r["testo"] and "avvalersi dei seguenti" not in r["testo"]
    assert r["tutte_clausole_presenti"] is True and any("identificato per nome" in a for a in r["avvertenze"])


def _dpia(**misura):
    r = _call(privacy_gdpr, "genera_dpia", titolare="X", descrizione="d", finalita="f", necessita_proporzionalita="n",
              rischi=[{"desc": "accesso", "probabilita": "alta", "gravita": "alta"}],
              misure_mitigazione=[{"efficacia": "alta", **misura}])
    return r, r["matrice_rischi"][0]["livello_residuo"]


def test_a_measure_declared_as_not_adopted_does_not_lower_the_risk():
    assert _dpia(misura="backup", adottata=True)[1] == _dpia(misura="backup", adottata="sì")[1] == "medio"
    assert "adottata" in (getattr(privacy_gdpr.genera_dpia, "fn", privacy_gdpr.genera_dpia).__doc__ or "")
    for misura in (dict(misura="cifratura", adottata=False), dict(misura="backup", adottata="false"), dict(misura="backup", adottata="no"),
                   dict(misura="backup", adottata=0), dict(misura="backup", adottata="forse"), dict(misura="n/d"), dict(misura="nessuna")):
        r, livello = _dpia(**misura)
        assert livello == "molto_alto" and "non adottata, o è vuota" in r["matrice_rischi"][0]["avvisi"][0]


@pytest.mark.parametrize("misura", ["Blocco degli accessi non autorizzati", "Divieto di uso di chiavette USB", "Cifratura sospesa"])
def test_the_words_of_a_measure_do_not_decide_and_the_document_says_what_it_assumes(misura):
    r, livello = _dpia(misura=misura)
    assert livello == "medio" and "solo se le misure di mitigazione indicate sono già adottate" in r["rischio_residuo"]
    assert "presuppone che le misure indicate siano già adottate" in r["testo"] and "MITIGAZIONE ADOTTATE" not in r["testo"]


@pytest.mark.parametrize("misura", [
    "i dati non erano stati cifrati", "la cifratura non era stata attivata", "dati nn cifrati", "crittografia: no",
    "il database non risultava affatto cifrato", "backup cifrato, archivio paghe no", "cifrato il 40% dei record",
    "chiave copiata dall'attaccante", "chiave trafugata", "la chiave è finita in mano a terzi", "AES-256, but the key was stolen",
    "cifratura AES-256 ma chiave nota all'ex dipendente", "non è vero che la chiave non è stata sottratta",
    "dati leggibili da chiunque", "cifratura dei soli backup", "cifratura dei backup", "passphrase scritta su un post-it", "BitLocker sospeso per aggiornamento",
    "protezione tolta la settimana prima", "tabelle visibili a tutti sul web", "password hash MD5 già forzati", "file zip con password 1234",
])
def test_an_unrecognised_measure_blocks_the_exemption(misura):
    r = _breach([misura], dati_incomprensibili=True)
    assert r["comunicazione_interessati"] is True and misura in r["esito_comunicazione"]
    assert _breach(["cifratura AES-256", misura], dati_incomprensibili=True)["comunicazione_interessati"] is True
    assert _breach([misura])["cifratura_attiva"] is False


@pytest.mark.parametrize("campo,valore", [
    ("garanzia_trasferimento", "SCC non ancora firmate"), ("periodo_conservazione", "n/d"), ("periodo_conservazione", "da definire"),
    ("conferimento", "non so"),
])
def test_an_announced_text_does_not_complete_the_notice(campo, valore):
    r = _informativa_r(**{**dict(trasferimento_extra_ue="Stati Uniti", garanzia_trasferimento="clausole standard",
                                 conferimento="obbligo legale; senza i dati non si può dare il servizio"), campo: valore})
    assert r["tutti_elementi_presenti"] is False
    pieno = _informativa_r(trasferimento_extra_ue="Stati Uniti", garanzia_trasferimento="clausole standard",
                           conferimento="obbligo legale; senza i dati non si può dare il servizio")
    assert pieno["tutti_elementi_presenti"] is True


@pytest.mark.parametrize("cookie", ["non tecnici", "non analitici"])
def test_cookies_that_are_not_technical_stay(cookie):
    r = _call(privacy_gdpr, "genera_informativa_cookie", titolare="X", cookie_tecnici=["PHPSESSID"], sito_web="x.it",
              cookie_profilazione=[cookie])
    assert cookie in str(r["tabella_cookie"]) and r["avvertenze"]


@pytest.mark.parametrize("tipo,finalita", [
    ("marketing escluso", "evasione ordini"), ("ordini", "niente newsletter"), ("ordini", "zero marketing"),
    ("ordini", "marketing vietato"), ("ordini", "newsletter disattivata"), ("ordini", "non facciamo marketing"),
])
def test_an_excluded_marketing_is_not_the_legal_basis(tipo, finalita):
    r = _call(privacy_gdpr, "analisi_base_giuridica", tipo_trattamento=tipo, contesto="B2C", finalita=finalita)
    assert r["voce_matrice"] != "B2C_marketing" and "negazione" in r["selezione_voce"]


@pytest.mark.parametrize("voce", ["no", "", "nessun danno risarcito", "senza danni riparati", "nessun precedente sanato",
                                  "rifiutata cooperazione piena con l'autorità"])
def test_a_short_or_denied_mitigating_factor_does_not_lower_the_fine(voce):
    r = _call(privacy_gdpr, "calcolo_sanzione_gdpr", tipo_violazione="art83_5", fatturato_annuo=1e7, gravita="media",
              accetta_precisione="STIMATO", fattori_attenuanti=[voce])["fattori_analisi"]
    assert r["moltiplicatore_applicato"] == 1.0


@pytest.mark.parametrize("misure,contatto", [(["nessuna misura"], "a@b.it"), (["nesuna"], "a@b.it"), (["non ancora adottate"], "a@b.it"),
                                             (["reset password"], "nessuno, P.IVA 01234567890"), (["reset password"], "vacante"), (["reset password"], "nominato il 12/03/2025"),
                                             (["reset password"], "P.IVA IT01234567890")])
def test_a_notification_is_complete_only_with_a_measure_and_a_contact(misure, contatto):
    r = _call(privacy_gdpr, "genera_notifica_data_breach", titolare="X", data_violazione="2026-12-24", data_scoperta="2026-12-24",
              descrizione="d", categorie_dati=["e"], n_interessati=1, conseguenze="c", misure_adottate=misure, punto_contatto=contatto)
    assert r["tutti_elementi_presenti"] is False


@pytest.mark.parametrize("titolo,frase", [
    ("Data Processing Agreement", "We have no Data Processing Agreement. Our sub-processors are listed below."),
    ("Data Processing Agreement (coming soon)", "Documented instructions apply."),
    ("Data Processing Agreement", "Our Data Processing Agreement has been withdrawn."),
    ("Data Processing Agreement", "Data Processing Agreement: TBD."),
    ("Data Processing Agreement", "Il nostro Data Processing Agreement non esiste ancora."),
    ("Accordo sul trattamento dei dati", "L'accordo sul trattamento dei dati sarà pubblicato a breve."),
    ("Accordo sul trattamento dei dati", "Non sottoscriviamo alcun accordo sul trattamento dei dati."),
])
def test_an_agreement_that_does_not_exist_is_not_found(titolo, frase):
    from mcp_legal_it.lib.dpa_probe.judge import giudica_html

    html = (f"<html><head><title>{titolo}</title></head><body><p>{frase}</p>"
            "<p>Le istruzioni documentate e i sub-responsabili sono spiegati a parte.</p></body></html>")
    assert giudica_html(html, "https://esempio.it/dpa").verdetto == "non_trovato"


def test_one_duty_in_passing_is_not_an_agreement_and_the_answer_says_to_read_it():
    from mcp_legal_it.lib.dpa_probe.judge import giudica_html
    from mcp_legal_it.tools.analisi_fornitori import _avvertenza_dpa

    html = "<html><head><title>Data Processing Agreement</title></head><body><p>Pagina in manutenzione. Sub-responsabili: elenco.</p></body></html>"
    assert giudica_html(html, "https://esempio.it/dpa").verdetto == "non_trovato"
    assert "leggerlo prima di" in _avvertenza_dpa("dpa_dedicato") and _avvertenza_dpa("non_trovato") is None


@pytest.mark.parametrize("contatto,vero", [("333 1234567", True), ("0612345678", True), ("rpd@comune.it (atto n. 12 del 2025)", True)])
def test_a_phone_is_a_contact_and_the_notes_stay_out_of_the_form(contatto, vero):
    r = _call(privacy_gdpr, "genera_notifica_data_breach", titolare="X", data_violazione="2026-12-24", data_scoperta="2026-12-24",
              descrizione="d", categorie_dati=["e"], n_interessati=1, conseguenze="c", misure_adottate=["reset password"], dpo="n/d",
              punto_contatto=contatto)
    assert r["elementi_art33_3"]["b_contatti_dpo"] is vero and "letto come campo vuoto" not in r["testo"]
    assert any("letto come campo vuoto" in a for a in r["avvisi"])
