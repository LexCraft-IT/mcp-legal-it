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
    for misura in ("cifratura, chiave non compromessa", "tutti i dati cifrati con AES-256", "accessi senza MFA", "backup"):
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
    base = dict(titolare="X", finalita=["a"], basi_giuridiche=["contratto"], categorie_dati=["b"], destinatari=["c"],
                periodo_conservazione="1 anno")
    return _call(privacy_gdpr, "genera_informativa_privacy", **{**base, **kw})


def _informativa(**kw):
    return _informativa_r(**kw)["testo"]


DICHIARAZIONI = ("potranno essere trasferiti verso paesi terzi", "Il Titolare adotta un processo", "Il titolare ha designato")


@pytest.mark.parametrize("valore", ["nessuno", "non previsto", "no", "n/d", "-", "DPO: non nominato", "in corso di nomina"])
def test_a_plain_denial_is_an_empty_field_and_the_answer_says_so(valore):
    r = _informativa_r(trasferimento_extra_ue=valore, decisioni_automatizzate=valore, dpo=valore)
    assert not any(d in r["testo"] for d in DICHIARAZIONI) and "PAESI TERZI" not in r["testo"]
    assert sum("letto come campo vuoto" in a for a in r["avvertenze"]) == 3


@pytest.mark.parametrize("campo,valore", [
    ("trasferimento_extra_ue", "Nessun trasferimento salvo Stati Uniti (Google)"),
    ("trasferimento_extra_ue", "Non previsto, ma il fornitore ha sede in USA"),
    ("trasferimento_extra_ue", "i dati restano nell'UE"),
    ("trasferimento_extra_ue", "non vengono trasferiti dati"),
    ("decisioni_automatizzate", "Nessuna decisione automatizzata salvo lo scoring del credito"),
    ("decisioni_automatizzate", "il titolare non adotta decisioni automatizzate"),
    ("dpo", "non abbiamo un DPO"),
    ("dpo", "DPO non nominato; scrivere a privacy@studio.it"),
    ("dpo", "vacante"),
    ("trasferimento_extra_ue", "server in Germania"),
    ("decisioni_automatizzate", "solo decisioni umane"),
])
def test_an_ambiguous_text_stays_visible_and_decides_nothing(campo, valore):
    r = _informativa_r(garanzia_trasferimento="clausole standard", conferimento="facoltativo", **{campo: valore})
    assert f"{valore}]" in r["testo"] and "[DA VERIFICARE" in r["testo"]
    assert campo in r["campi_da_completare"] and r["tutti_elementi_presenti"] is False
    assert not any(d in r["testo"] for d in DICHIARAZIONI)
    assert campo != "decisioni_automatizzate" or "non adotta alcun processo" not in r["testo"]


def test_a_notice_keeps_what_the_field_states():
    assert "PAESI TERZI" in _informativa(trasferimento_extra_ue="Stati Uniti (fornitore cloud)")
    assert "Non solo UE: anche India" in _informativa(trasferimento_extra_ue="Non solo UE: anche India")
    assert "Il titolare ha designato" in _informativa(dpo="Studio Rossi, no-reply@studio.it")
    dipendenti = _call(privacy_gdpr, "genera_informativa_dipendenti", titolare="X", dpo="non abbiamo un DPO")["testo"]
    assert "ha nominato un DPO" not in dipendenti and "[DA VERIFICARE: non abbiamo un DPO]" in dipendenti
    assert "adotta un processo decisionale" in _informativa(decisioni_automatizzate="punteggio di credito")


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


def test_a_denied_sub_processor_is_not_authorised():
    import inspect

    fn = getattr(privacy_gdpr.genera_dpa, "fn", privacy_gdpr.genera_dpa)
    obbligatori = {k: ["x"] if "list" in str(v.annotation) else "x"
                   for k, v in inspect.signature(fn).parameters.items() if v.default is v.empty}
    r = fn(**{**obbligatori, "sub_responsabili": ["nessun sub-responsabile"], "misure_sicurezza": ["nessuna"]})
    assert "nessun sub-responsabile" not in r["testo"] and r["avvertenze"]
    vero = fn(**{**obbligatori, "sub_responsabili": ["AWS Irlanda (nessun accesso in chiaro)"]})
    assert "[DA VERIFICARE: AWS Irlanda" in vero["testo"] and vero["tutte_clausole_presenti"] is False
    assert r["tutte_clausole_presenti"] is False and "[DA COMPLETARE: indicare le misure" in r["testo"]


def test_a_measure_not_yet_adopted_does_not_lower_the_risk():
    base = dict(titolare="X", descrizione="d", finalita="f", necessita_proporzionalita="n",
                rischi=[{"desc": "accesso", "probabilita": "alta", "gravita": "alta"}])
    si = _call(privacy_gdpr, "genera_dpia", misure_mitigazione=[{"misura": "cifratura", "efficacia": "alta"}], **base)
    no = _call(privacy_gdpr, "genera_dpia", misure_mitigazione=[{"misura": "cifratura non ancora adottata", "efficacia": "alta"}], **base)
    assert si["matrice_rischi"][0]["livello_residuo"] != no["matrice_rischi"][0]["livello_residuo"]
    assert any("non risulta adottata" in a for a in no["matrice_rischi"][0]["avvisi"])


# --- wordings of the last independent reader: the tool declares only what is written in a recognisable positive way

@pytest.mark.parametrize("misura", [
    "i dati non erano stati cifrati", "la cifratura non era stata attivata", "dati nn cifrati", "crittografia: no",
    "il database non risultava affatto cifrato", "backup cifrato, archivio paghe no", "cifrato il 40% dei record",
    "chiave copiata dall'attaccante", "chiave trafugata", "la chiave è finita in mano a terzi", "AES-256, but the key was stolen",
    "cifratura AES-256 ma chiave nota all'ex dipendente", "non è vero che la chiave non è stata sottratta",
    "dati leggibili da chiunque", "cifratura dei soli backup",
])
def test_an_unrecognised_measure_blocks_the_exemption(misura):
    r = _breach([misura], dati_incomprensibili=True)
    assert r["comunicazione_interessati"] is True and r["esito_comunicazione"].startswith("da verificare")
    assert _breach([misura])["cifratura_attiva"] is False


@pytest.mark.parametrize("campo,valori", [
    ("trasferimento_extra_ue", ["assenza di trasferimenti", "niente server esteri", "Escludiamo ogni invio all'estero",
                                "trasferimento vietato dal contratto", "ne' USA ne' Asia", "nn previsto", "privo di trasferimenti",
                                "I dati restano sui server dello studio a Milano", "trasferimenti USA cessati nel 2025"]),
    ("decisioni_automatizzate", ["niente profilazione", "assenza di processi automatizzati", "si esclude la profilazione",
                                 "decide sempre l'avvocato", "profilazione disattivata", "da valutare", "nesuna"]),
    ("dpo", ["l'ex DPO era dpo@alfa.it", "dpo@alfa.it (dimissionario, cessato il 1/12)", "revocato, dpo@alfa.it",
             "assenza di DPO: info@alfa.it", "da nominare; scrivere a info@alfa.it", "P.IVA 01234567890"]),
])
def test_a_notice_declares_only_what_is_positively_written(campo, valori):
    for valore in valori:
        r = _informativa_r(garanzia_trasferimento="clausole standard", conferimento="facoltativo", **{campo: valore})
        assert not any(d in r["testo"] for d in DICHIARAZIONI), valore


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


@pytest.mark.parametrize("sub", ["subappalto vietato", "divieto assoluto", "si esclude il ricorso a terzi", "nesuno",
                                 "niente sub-responsabili", "assenza di sub-responsabili"])
def test_a_forbidden_sub_processor_is_never_authorised(sub):
    import inspect

    fn = getattr(privacy_gdpr.genera_dpa, "fn", privacy_gdpr.genera_dpa)
    obbligatori = {k: ["x"] if "list" in str(v.annotation) else "x"
                   for k, v in inspect.signature(fn).parameters.items() if v.default is v.empty}
    r = fn(**{**obbligatori, "misure_sicurezza": ["cifratura"], "sub_responsabili": [sub]})
    assert f"  - {sub}" not in r["testo"] and r["avvertenze"]
    buono = fn(**{**obbligatori, "misure_sicurezza": ["cifratura"], "sub_responsabili": ["Aruba S.p.A.", "AWS"]})
    assert "  - Aruba S.p.A.\n  - AWS" in buono["testo"] and not buono["avvertenze"]


@pytest.mark.parametrize("misura", [
    "MFA non è stata attivata", "MFA disattivata", "cifratura da installare", "cifratura (assente)", "cifratura: no",
    "firewall previsto a marzo", "n/d", "in fase di adozione",
])
def test_a_measure_that_is_not_there_never_lowers_the_risk(misura):
    r = _call(privacy_gdpr, "genera_dpia", titolare="X", descrizione="d", finalita="f", necessita_proporzionalita="n",
              rischi=[{"desc": "accesso", "probabilita": "alta", "gravita": "alta"}],
              misure_mitigazione=[{"misura": misura, "efficacia": "alta"}])["matrice_rischi"][0]
    assert r["livello_residuo"] == r["livello_rischio"]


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
                                             (["reset password"], "nessuno, P.IVA 01234567890")])
def test_a_notification_is_complete_only_with_a_measure_and_a_contact(misure, contatto):
    r = _call(privacy_gdpr, "genera_notifica_data_breach", titolare="X", data_violazione="2026-12-24", data_scoperta="2026-12-24",
              descrizione="d", categorie_dati=["e"], n_interessati=1, conseguenze="c", misure_adottate=misure, punto_contatto=contatto)
    assert r["tutti_elementi_presenti"] is False


@pytest.mark.parametrize("titolo,frase", [
    ("Data Processing Agreement", "We have no Data Processing Agreement. Our sub-processors are listed below."),
    ("Data Processing Agreement (coming soon)", "Documented instructions apply."),
    ("Data Processing Agreement", "Il nostro Data Processing Agreement non esiste ancora."),
    ("Accordo sul trattamento dei dati", "L'accordo sul trattamento dei dati sarà pubblicato a breve."),
    ("Accordo sul trattamento dei dati", "Non sottoscriviamo alcun accordo sul trattamento dei dati."),
])
def test_an_agreement_that_does_not_exist_is_not_found(titolo, frase):
    from mcp_legal_it.lib.dpa_probe.judge import giudica_html

    html = (f"<html><head><title>{titolo}</title></head><body><p>{frase}</p>"
            "<p>Le istruzioni documentate e i sub-responsabili sono spiegati a parte.</p></body></html>")
    assert giudica_html(html, "https://esempio.it/dpa").verdetto == "non_trovato"
