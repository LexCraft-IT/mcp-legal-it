"""Drafts read against the law by someone who did not see the code (25/12/2026): what they must not lose."""

import importlib

import pytest


def _call(modulo, nome, **kw):
    f = getattr(importlib.import_module(f"mcp_legal_it.tools.{modulo}"), nome)
    return getattr(f, "fn", f)(**kw)


def _atto(nome, **kw):
    return _call("atti_giudiziari", nome, **kw)


def _privacy(nome, **kw):
    return _call("privacy_gdpr", nome, **kw)


# --- court documents ------------------------------------------------------------------------------

def test_precetto_without_a_sum_is_refused():
    r = _atto("atto_di_precetto", creditore="A", debitore="B", titolo_esecutivo="ordinanza di rilascio", importo_capitale=0)
    assert "605" in r["errore"]


def test_precetto_asks_for_the_transcription_of_the_title():
    r = _atto("atto_di_precetto", creditore="A", debitore="B", titolo_esecutivo="cambiale", importo_capitale=100)
    assert "TRASCRIZIONE INTEGRALE" in r["testo"] and any("trascritti per intero" in v for v in r["da_verificare_prima_della_notifica"])
    assert "non è soggetta a termine" not in r["testo"]


def test_procura_excludes_the_cassazione_and_does_not_state_what_was_not_said():
    r = _atto("procura_alle_liti", parte="Alfa S.r.l.", avvocato="X", cf_avvocato="C", foro="Roma", oggetto_causa="o")
    assert "escluso il ricorso per cassazione" in r["testo"] and "365" in r["da_verificare"][0]
    assert "SOLO SE CONSEGNATA" in r["testo"] and "legale rappresentante" in r["testo"]


_RELATA = dict(avvocato="X", destinatario="Comune", pec_destinatario="c@pec.it", atto_notificato="ricorso", data_invio="2026-07-01")


@pytest.mark.parametrize("elenco", ["sito del Comune", "carta intestata", "INI-PEC o sito", "contratto", "nessuno"])
def test_relata_refuses_to_certify_a_source_that_is_not_a_public_register(elenco):
    r = _atto("relata_notifica_pec", elenco_pubblico=elenco, **_RELATA)
    assert "NON È UN PUBBLICO ELENCO" in r["testo"] and elenco in r["da_verificare"][0]


@pytest.mark.parametrize("elenco", ["INI-PEC", "inipec", "ReGIndE", "Registro Imprese", "registro delle imprese", "IPA", "INAD", "Registro PP.AA."])
def test_relata_accepts_the_public_registers(elenco):
    r = _atto("relata_notifica_pec", elenco_pubblico=elenco, **_RELATA)
    assert f"estratto dall'elenco: {elenco} (" in r["testo"]


def test_relata_does_not_certify_receipts_that_do_not_exist_yet():
    assert "sono conservate agli atti" not in _atto("relata_notifica_pec", **_RELATA)["testo"]


@pytest.mark.parametrize("termine, avvisa", [("2026-10-15", True), ("2026-10-16", False)])
def test_note_flag_a_term_shorter_than_fifteen_days(monkeypatch, termine, avvisa):
    monkeypatch.setenv("LEGAL_TODAY", "2026-10-02")
    r = _atto("note_trattazione_scritta", avvocato="X", parte="A", tribunale="T", rg_numero="1/2026", giudice="G",
              conclusioni="c", data_provvedimento="2026-10-01", termine_deposito=termine)
    assert ("quindici giorni dal provvedimento" in r["da_verificare"][0]) is avvisa
    assert f"{termine[8:]}/10/2026" in r["testo"]


def test_note_flag_a_term_already_over(monkeypatch):
    monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
    r = _atto("note_trattazione_scritta", avvocato="X", parte="A", tribunale="T", rg_numero="1/2026", giudice="G",
              conclusioni="c", termine_deposito="2026-12-01")
    assert "già scaduto" in r["da_verificare"][0]


def test_injunction_asks_for_the_reasons_and_warns_about_mediation():
    r = _atto("decreto_ingiuntivo", creditore="Condominio X", debitore="B", importo=3000, tipo_credito="condominiale")
    assert "[INDICARE i fatti" in r["bozza_ricorso"] and any("5-bis" in a for a in r["avvertenze"])


def test_sfratto_declares_the_value_and_invents_no_reminder():
    r = _atto("sfratto_morosita", locatore="A", conduttore="B", immobile="x", canone_mensile=800, mensilita_insolute=2,
              data_contratto="2023-01-01")
    assert "valore della controversia è di Euro 1.600,00" in r["testo"]
    assert "nonostante i solleciti" not in r["testo"] and "[SOLO LOCAZIONE ABITATIVA]" in r["testo"]


def test_precisazione_warns_about_the_deed_of_art_569():
    r = _atto("nota_precisazione_credito", creditore="A", debitore="B", procedura_esecutiva="1", capitale=1, interessi=1,
              spese_legali=1, spese_esecuzione=1)
    assert "569" in r["da_verificare"][0] and "al tasso legale vigente" not in r["testo"]


# --- privacy documents ----------------------------------------------------------------------------

def _video(finalita, aree):
    return _privacy("genera_informativa_videosorveglianza", titolare="Alfa, via Roma 1", finalita=finalita,
                    tempo_conservazione="24 ore", aree_riprese=aree)


@pytest.mark.parametrize("finalita, aree", [
    (["controllo dei dipendenti"], ["ingresso"]), (["sicurezza"], ["spogliatoi"]), (["sicurezza"], ["bagni clienti"]),
    (["verifica della produttività del personale"], ["magazzino"]),
])
def test_video_of_workers_or_private_places_is_stopped(finalita, aree):
    assert _video(finalita, aree)["verifiche_prima_dell_installazione"][0].startswith("NON INSTALLARE")


def test_video_notice_always_says_the_two_limits_and_asks_no_reason_for_access():
    r = _video(["sicurezza"], ["ingresso"])
    assert "171" in r["verifiche_prima_dell_installazione"][0]
    assert "non va motivata" in r["informativa_estesa"]
    assert "Non sono riprese aree" not in r["informativa_estesa"]


def test_cookie_table_invents_no_duration_and_no_supplier():
    r = _privacy("genera_informativa_cookie", titolare="Alfa", cookie_tecnici=["s"], sito_web="x.it", cookie_analytics=["_ga"],
                 cookie_profilazione=["_fbp"])
    assert "13 mesi" not in str(r) and "Google Analytics, Matomo" not in str(r)
    assert str(r).count("DA COMPLETARE: durata") >= 3


def test_employee_notice_leaves_open_what_was_not_told():
    r = _privacy("genera_informativa_dipendenti", titolare="Alfa S.r.l.", videosorveglianza=True, geolocalizzazione=True)
    assert "previa stipula" not in r["testo"] and len(r["campi_da_completare"]) >= 8
    for voce in ("NATURA DEL CONFERIMENTO", "DECISIONI AUTOMATIZZATE", "Recapiti: [DA COMPLETARE"):
        assert voce in r["testo"]


def test_notice_without_contact_details_is_not_complete():
    kw = dict(finalita=["a"], basi_giuridiche=["contratto"], categorie_dati=["b"], destinatari=["c"],
              periodo_conservazione="10 anni", conferimento="necessario per il contratto")
    senza = _privacy("genera_informativa_privacy", titolare="Alfa S.r.l.", **kw)
    con = _privacy("genera_informativa_privacy", titolare="Alfa S.r.l., info@alfa.it", **kw)
    assert not senza["elementi_obbligatori_verificati"]["recapiti_titolare"] and not senza["tutti_elementi_presenti"]
    assert con["elementi_obbligatori_verificati"]["recapiti_titolare"]
    assert "DIRITTO DI OPPOSIZIONE (art. 21 GDPR)" in con["testo"]


def test_dpia_never_drops_the_risk():
    kw = dict(titolare="A", descrizione="d", finalita="f", necessita_proporzionalita="n", misure_mitigazione=[])
    r = _privacy("genera_dpia", rischi=[dict(descrizione="furto dei template", probabilita="media", gravita="media")], **kw)
    assert "furto dei template" in r["testo"] and "nessuna misura indicata" in r["rischio_residuo"]
    assert "desc" in _privacy("genera_dpia", rischi=[dict(probabilita="alta", gravita="alta")], **kw)["errore"]


# --- the catalogue: what a type must say before the deed is written ---------------------------------

@pytest.mark.parametrize("tipo, attesi", [
    ("opposizione_decreto_ingiuntivo", ["COSTITUIRSI entro dieci giorni", "art. 647"]),
    ("atto_appello", ["INAMMISSIBILITÀ", "art. 342", "IMPROCEDIBILE"]),
    ("pignoramento_presso_terzi", ["TRENTA giorni", "AVVISO DI ISCRIZIONE", "art. 497"]),
    ("pignoramento_immobiliare", ["QUINDICI giorni", "QUARANTACINQUE giorni"]),
    ("vendita_mobili", ["QUARANTACINQUE", "art. 497"]),
    ("citazione_ordinaria", ["NULLITÀ", "art. 163 n. 7"]),
    ("relata_pec_sentenza_giudicato", ["PROCURATORE COSTITUITO"]),
    ("lettera_adeguamento_istat", ["cedolare secca", "TETTO"]),
])
def test_catalogue_says_what_is_lost_for_good(tipo, attesi):
    r = _call("modelli_atti", "genera_modello_atto", tipo_atto=tipo)
    assert all(a in str(r) for a in attesi), r


def test_catalogue_invents_no_term_for_the_enforceability_of_the_decree():
    assert "40 giorni + 10" not in str(_call("modelli_atti", "genera_modello_atto", tipo_atto="istanza_esecutorieta"))
