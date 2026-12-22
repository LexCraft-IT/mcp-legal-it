"""Amendments Normattiva shows as in force although their entry into force is deferred (#172, #177)."""

import json

import pytest

from src.lib.visualex import scraper
from src.lib.visualex.models import Norma, NormaVisitata
from src.tools import legal_citations as lc


def _nota(numero, anno, modifica=""):
    return (f"\n---------------\nAGGIORNAMENTO ({numero})\n Il D.Lgs. 13 luglio 2017, n. 116{modifica}, ha disposto (con "
            f"l'art. 32, comma 3) che \"Le disposizioni dell'articolo 27 entrano in vigore il 31 ottobre {anno}\".")


APERTA = "Art. 7. Testo con trentamila euro." + _nota(179, 2026) + _nota(
    183, 2027, ", come modificato dal D.L. 12 giugno 2026, n. 100")
FERMA = "Art. 765. Testo." + _nota(1, 2025) + _nota(2, 2026)


@pytest.fixture(autouse=True)
def _oggi(monkeypatch):
    monkeypatch.setenv("LEGAL_TODAY", "2026-12-22")


def _serve(monkeypatch, testo, disposizione=("ignoto", None)):
    async def articolo(nv):
        return {"text": testo, "url": "https://x/~art7", "source": "normattiva-akn", "data_atto": nv.norma.data}

    async def stato(s, oggi):
        return disposizione

    monkeypatch.setattr(scraper, "_fetch_article", articolo)
    monkeypatch.setattr(scraper, "_stato_disposizione", stato)


async def test_the_deferral_is_said_before_the_text(monkeypatch):
    _serve(monkeypatch, APERTA)
    out = await lc._cite_law_impl("art. 7 c.p.c.")
    prima = out.split("Art. 7.")[0]
    assert "**Attenzione**: la nota (183) di Normattiva rinvia al 2027-10-31" in prima
    assert "verificarlo prima di citarlo" in prima
    body = json.loads(await lc._cite_law_impl("art. 7 c.p.c.", formato="json"))
    assert len(body["avvisi"]) == 1 and "2027-10-31" in body["avvisi"][0]


@pytest.mark.parametrize("disposizione, atteso", [
    (("rinvio", "2027-10-31"), "2027-10-31"), (("ignoto", None), "non è stato possibile"), (("in_vigore", None), None)])
async def test_notes_that_stopped_are_checked_on_the_provision(monkeypatch, disposizione, atteso):
    _serve(monkeypatch, FERMA, disposizione)
    out = await lc._cite_law_impl("art. 765 c.p.c.")
    assert ("**Attenzione**" in out) is (atteso is not None)
    assert atteso is None or atteso in out


async def test_nothing_is_said_without_a_deferral_or_once_it_is_over(monkeypatch):
    _serve(monkeypatch, "Art. 2043. Qualunque fatto doloso o colposo.")
    assert "Attenzione" not in await lc._cite_law_impl("art. 2043 c.c.")
    assert json.loads(await lc._cite_law_impl("art. 2043 c.c.", formato="json"))["avvisi"] == []
    monkeypatch.setenv("LEGAL_TODAY", "2027-11-01")
    _serve(monkeypatch, APERTA, ("in_vigore", None))
    assert "Attenzione" not in await lc._cite_law_impl("art. 7 c.p.c.")


@pytest.mark.live
@pytest.mark.parametrize("articolo", ["7", "765"])
async def test_live_the_reform_is_announced(articolo):
    r = await scraper.fetch_article(NormaVisitata(norma=Norma(tipo_atto="codice di procedura civile"),
                                                  numero_articolo=articolo))
    assert r["rinvio"]["data"] == "2027-10-31", r.get("rinvio")
