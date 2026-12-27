"""A Cassazione text cut at the source says so, first and last, and its outcome is never to be inferred."""

import asyncio

import pytest

from mcp_legal_it.lib.italgiure.client import build_lookup_params, format_full_text, format_summary
from mcp_legal_it.lib.italgiure.completezza import segni_di_oscuramento, stato_testo, url_pdf

MOTIVI = "1. Il primo motivo è fondato, perché la Corte d'appello ha omesso di pronunciare sulla domanda. " * 30
CHIUSA = " Così deciso in Roma, nella camera di consiglio della Seconda Sezione Civile, il 7 novembre 2025. Il Presidente"


@pytest.mark.parametrize("testo, stato", [
    (MOTIVI + "P.Q.M. La Corte rigetta il ricorso e condanna il ricorrente alle spese." + CHIUSA, "completo"),
    (MOTIVI + "P.Q.MLa Corte rigetta il ricorso.Così deciso in Roma il 22 maggio 2026Il PresidentePag. 19 di 19", "completo"),
    (MOTIVI + "PER QUESTI MOTIVI Annulla la sentenza impugnata con rinvio. Così è deciso, 12/03/2024", "completo"),
    (MOTIVI + "P. Q. M. Dichiara inammissibile il ricorso. Roma, 5 maggio 2024", "completo"),
    (MOTIVI + "p.q.m. rigetta il ricorso. Così deciso in Roma, il 3 marzo 2024. Il Presidente", "completo"),
    (MOTIVI + "La Corte rigettail ricorso.\n\n2026Così deciso in Roma, nella camera di consiglio", "completo"),
    # a page missing before the closing formula: the end is there, the outcome is not
    (MOTIVI + "avendo il ripristino carattere parziale, essendo\n\nCosì deciso in Roma, il 12/02/2026.", "senza_esito"),
    (MOTIVI + "impugna l'ordinanza del tribunale ordinario, essendo\n\nCosì deciso in Roma, il 12/02/2026.", "senza_esito"),
    (MOTIVI + "la somma in favore della Cassa delle ammende\n\nCosì deciso in Roma, il 12/02/2026.", "senza_esito"),
    (MOTIVI + "P.Q.M. La Corte, pronunciando sul ricorso avverso l'ordinanza in epigrafe,", "senza_esito"),
    # turns of phrase of the reasoning
    (MOTIVI + "Così decidendo, la Corte territoriale si è attenuta al principio. Il ricorrente deduce poi che", "senza_esito"),
    (MOTIVI + "Per tali ragioni, allora, il primo motivo di ricorso deve essere disatteso. Con il secondo mot", "senza_esito"),
    (MOTIVI + "Per questi motivi il ricorso va accolto e la sentenza impugnata va cass", "senza_esito"),
    # cut inside the outcome, or in the formula on the court fee
    (MOTIVI + "P.Q.M. accoglie il ricorso, cassa la sentenza impugnata e rinvia alla Corte d'appello di Roma, in div", "senza_fine"),
    (MOTIVI + "P.Q.M. La Corte rigetta il ricorso. Dà atto dei presupposti per il versamento, pari a quello, ove dov", "senza_fine"),
    (MOTIVI + "P.Q.M. La Corte rigetta il ricorso.", "senza_fine"),
    # cut before it
    (MOTIVI + "P.Q.M La Corte Suprema di Cassazio", "senza_esito"),
    (MOTIVI + "P . Q . M . la Corte a", "senza_esito"),
    (MOTIVI + "In conclusione il ricorso va accolto e la sentenza va cassata con rinvio alla Corte d'appello di Catan", "senza_esito"),
    # a P.Q.M. quoted from the judgment below, and a president named in the reasoning
    ("Il Tribunale così provvedeva: «P.Q.M. rigetta la domanda». " + MOTIVI * 4 + "il Presidente del Tribunale ha rile", "senza_esito"),
    ("", "assente"), (None, "assente"),
])
def test_stato_del_testo(testo, stato):
    assert stato_testo(testo) == stato


NOME = "./20251107/snciv@s20@a2025@n29482@tO.pdf"


def test_url_del_pdf_solo_se_il_nome_e_di_questa_decisione():
    url = url_pdf(NOME, "snciv", "29482", "2025")
    assert url.endswith("db=snciv&id=./20251107/snciv@s20@a2025@n29482@tO.clean.pdf")
    assert url_pdf(NOME, "snciv", "29483", "2025") is None and url_pdf(NOME, "snciv", "29482", "2024") is None
    assert url_pdf(NOME, "snpen", "29482", "2025") is None
    assert url_pdf("./20251107/snciv@s20@a2025@tO.pdf", "snciv", "29482", "2025") is None  # no number: not proved ours
    assert url_pdf("../../etc/passwd.pdf", "snciv", "1", "2025") is None and url_pdf("", "snciv", "1", "2025") is None
    assert build_lookup_params(1, 2025)["fl"].endswith(",filename")


def _doc(ocr, ocrdis="", **extra):
    return {"kind": "snciv", "numdec": "29482", "anno": "2025", "szdec": "2", "datdep": ["20251107"], "ocr": [ocr],
            "ocrdis": [ocrdis], "filename": [NOME], **extra}


TAGLIO = "P.Q.M La Corte Suprema di Cassazio"


def test_il_testo_senza_esito_avvisa_in_testa_e_in_fondo():
    r = format_full_text(_doc(MOTIVI + TAGLIO, TAGLIO))
    prima, dopo = r.split("## Testo della decisione")
    for parte in (prima, dopo.split("## Dispositivo (tagliato alla fonte)")[1]):
        assert "Testo incompleto alla fonte" in parte and "NON dedurre l'esito" in parte and "n29482@tO.clean.pdf" in parte


def test_il_dispositivo_tagliato_non_va_completato():
    r = format_full_text(_doc(MOTIVI + "P.Q.M. accoglie il ricorso, cassa la sentenza e rin"))
    assert r.count("NON completarlo") == 2 and "è nella parte finale del testo" not in r


def test_il_testo_intero_resta_senza_avviso():
    r = format_full_text(_doc(MOTIVI + "P.Q.M. La Corte rigetta il ricorso." + CHIUSA))
    assert "incompleto" not in r and "tagliato" not in r


def test_testo_lungo_e_finestre_portano_l_avviso():
    lungo = _doc(MOTIVI * 12 + TAGLIO)
    prima = format_full_text(lungo)
    assert prima.count("Testo incompleto alla fonte") == 2 and "sta in genere in coda" not in prima
    assert format_full_text(lungo, da_carattere=12001).count("Testo incompleto alla fonte") == 2


def test_senza_testo_e_senza_nome_del_pdf():
    r = format_full_text(_doc("", filename=[""]))
    assert "Testo non disponibile alla fonte" in r and "/sncass/" in r and "clean.pdf" not in r


def test_la_scheda_dei_risultati_non_da_per_intero_un_dispositivo_tagliato():
    lungo = "P.Q.M. La Corte rigetta il ricorso e condanna il ricorrente alle spese, " + "che liquida in euro mille, " * 9
    assert all("tagliato alla fonte" in format_summary(_doc("x", d)) for d in (TAGLIO, lungo))
    assert "tagliato" not in format_summary(_doc("x", "P.Q.M. Rigetta il ricorso. Così deciso in Roma il 3 marzo 2026."))


@pytest.mark.parametrize("fine, atteso", [(TAGLIO, True), ("P.Q.M. La Corte rigetta il ricorso e cond", False)])
def test_la_libreria_da_l_avviso(monkeypatch, fine, atteso):
    from mcp_legal_it import api
    from mcp_legal_it.core import cassazione

    async def finto(*_a, **_k):
        return [_doc(MOTIVI + fine, id="x")], False

    monkeypatch.setattr(cassazione, "lookup_decisione", finto)
    d = asyncio.run(api.leggi_decisione(api.RiferimentoDecisione(corte="cassazione", numero=29482, anno=2025, archivio="civile")))
    avviso = next(a for a in d.avvisi if a.tipo == "testo_incompleto")
    assert avviso.dettagli["manca_esito"] is atteso and avviso.dettagli["url_pdf"].endswith(".clean.pdf")
    assert d.testo_grezzo.testo.endswith(fine)


def test_solo_il_dispositivo_senza_motivazione():
    r = format_full_text(_doc("", "P.Q.M. Rigetta il ricorso. Così deciso in Roma il 3 marzo 2026."))
    assert r.count("c'è solo il dispositivo, manca la motivazione") == 2 and "né esito" not in r and "(tagliato" not in r


AVVISO_CORTE = "La sentenza richiesta è in fase di oscuramento"


@pytest.mark.parametrize("notizia", [AVVISO_CORTE, "La sentenza richiesta è in fase di valutazione oscuramento",
                                     "Oscuramento disposto Numero registro generale 1/2024",
                                     "Testo oscurato", "Provvedimento in corso di anonimizzazione", AVVISO_CORTE + " per disposizione. " * 20])
def test_un_testo_trattenuto_non_da_ne_pdf_ne_dispositivo(notizia):
    r = format_full_text(_doc(notizia, "P.Q.M. Rigetta il ricorso di Mario Rossi."))
    assert "la fonte dà solo un avviso" in r and "/sncass/" in r
    assert "clean.pdf" not in r and "Rossi" not in r
    scheda = format_summary(_doc(notizia, "P.Q.M. Rigetta il ricorso di Mario Rossi."), {"ocrdis": ["ricorso di Mario Rossi"]})
    assert "Rossi" not in scheda and "Testo non disponibile alla fonte" in scheda


@pytest.mark.parametrize("segno", [
    "ricorso proposto da A.A., rappresentata", "sul ricorso proposto da M.R., elettivamente domiciliata", "il minore (OMISSIS)",
    "proposto da * * rappresentata", "Oscuramento disposto Numero registro generale 1/2024", AVVISO_CORTE + "* disposto d ufficio",
    "in caso di diffusione del presente provvedimento omettere le generalità", "sentenza contro XXXX per",
    "contro S.P. S.L. P.S. S.I. rappresentati", "proposto da M.R. e L.B., elettivamente", "proposto da M. R. elettivamente",
    "contro [...], nata a [...]", "proposto da (…) rappresentata", "si dispone l'oscuramento dei nomi", "oscurare i nomi",
    "siano omessi i nominativi", "ai sensi dell'art. 52 del Codice della privacy",
    "siano omessi generalità ed altri dati identificativi", "ai sensi dell'art. 52 d.lgs. 196 del 2003",
])
def test_con_un_segno_di_oscuramento_solo_la_ricerca_ufficiale(segno):
    r = format_full_text(_doc(segno + " " + MOTIVI + TAGLIO, TAGLIO))
    assert r.count("Testo incompleto alla fonte") == 2 and "/sncass/" in r and "clean.pdf" not in r


def test_un_segno_nel_solo_dispositivo_basta():
    assert "clean.pdf" not in format_full_text(_doc(MOTIVI + TAGLIO, "P.Q.M. rigetta. Omettere le generalità delle parti"))


def test_la_libreria_non_da_il_pdf_di_un_testo_trattenuto(monkeypatch):
    from mcp_legal_it import api
    from mcp_legal_it.core import cassazione

    async def finto(*_a, **_k):
        return [_doc(AVVISO_CORTE, "P.Q.M. Rigetta il ricorso di Mario Rossi.", id="x")], False

    monkeypatch.setattr(cassazione, "lookup_decisione", finto)
    d = asyncio.run(api.leggi_decisione(api.RiferimentoDecisione(corte="cassazione", numero=29482, anno=2025, archivio="civile")))
    assert [(a.tipo, a.dettagli) for a in d.avvisi] == [("testo_non_disponibile", {"motivo": "oscuramento"})]
    assert d.testo_grezzo.dispositivo is None


def test_un_testo_troppo_breve_per_essere_una_decisione_non_da_il_pdf():
    assert "clean.pdf" not in format_full_text(_doc("Documento del 3 marzo."))


def test_un_dispositivo_tagliato_non_nasconde_una_sentenza_vera():
    taglio = "P.Q.M. La Corte, nel procedimento in corso di"
    r = format_full_text(_doc(MOTIVI + taglio, taglio))
    assert "Il primo motivo è fondato" in r and "Testo incompleto alla fonte" in r
    assert "Testo non disponibile" in format_summary(_doc("", AVVISO_CORTE))


@pytest.mark.parametrize("pezzo", [
    "omett", "omess", "oscur", "generalit", "identificativ", "art. 52 ", "da ", "da:", "A.B.", "[...] ", "* ", "P.", "P . Q . ", "p. q. m. ",
    "per questi motivi ", "PER QUESTI ", "Così ", "Così è stato ", "Roma, ", "Il Presidente ", "cassa ", "rigetta", " ", "_", "X", ". Deciso ",
])
@pytest.mark.parametrize("prima", ["", "da", "[...]", "Così deciso", "Roma,", "P.Q.M. rigetta "])
def test_tempi_lineari_su_testi_ripetitivi(prima, pezzo):
    # The text comes from outside: no expression may take quadratic time on it (it took 31 s on 10,000 characters).
    import time

    testo = prima + pezzo * (60000 // len(pezzo)) + "x"
    inizio = time.perf_counter()
    segni_di_oscuramento(testo)
    stato_testo(testo)
    assert time.perf_counter() - inizio < 5
