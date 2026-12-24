"""The Giustizia Amministrativa portal is suspended (24 December 2026): nothing may reach it.

The portal answers 403 to automated searches and its robots.txt excludes the search form's
addresses. Every way in is called through an httpx.MockTransport that records what is sent.
"""

import httpx
import pytest

from mcp_legal_it import api
from mcp_legal_it.lib.dpa_probe.client import motivo_rifiuto_dominio
from mcp_legal_it.lib.giustizia_amm import client
from mcp_legal_it.tools import giustizia_amm as tools
from mcp_legal_it.tools.giurisprudenza_unificata import _cerca_giurisprudenza_unificata_impl

RICERCA = "https://www.giustizia-amministrativa.it/it/web/guest/decisione-e-pareri"
RIFERIMENTI = {"sede": "cds", "nrg": "202105584", "nome_file": "202100017_11.html"}


@pytest.fixture
def inviate():
    sent: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(str(request.url))
        return httpx.Response(403)

    def factory(fonte, **kwargs):
        return httpx.AsyncClient(transport=httpx.MockTransport(handler), **kwargs)

    with api.configurazione(client_factory=factory):
        yield sent


def test_the_source_is_suspended():
    assert client.SOSPESA is True


@pytest.mark.parametrize("nome, argomenti", [
    ("cerca_giurisprudenza_amministrativa", {"query": "appalto"}),
    ("cerca_giurisprudenza_amministrativa", {"query": '"accesso agli atti" "silenzio assenso"'}),
    ("giurisprudenza_amm_su_norma", {"riferimento": "art. 21-nonies L. 241/1990"}),
    ("ultimi_provvedimenti_amm", {}),
    ("leggi_provvedimento_amm", RIFERIMENTI),
])
async def test_a_tool_sends_nothing_and_gives_the_official_search(inviate, nome, argomenti):
    tool = getattr(tools, nome)
    testo = await getattr(tool, "fn", tool)(**argomenti)
    assert inviate == []
    assert testo.startswith("**Fonte sospesa**") and RICERCA in testo
    assert "nel proprio browser" in testo and "robots.txt" in testo
    # neither an outage nor an empty result, and no advice to insist
    for frase in ("non raggiungibile", "Nessun provvedimento", "tra qualche minuto", "Riformulare la ricerca"):
        assert frase not in testo


async def test_reading_a_document_gives_its_own_address(inviate):
    testo = (await tools._leggi_provvedimento_amm_impl(**RIFERIMENTI)).to_str()
    assert client.build_document_url(**RIFERIMENTI) in testo
    assert "ricerca non è stata inviata" not in testo


@pytest.mark.parametrize("anni", [{}, {"anno_da": "2024", "anno_a": "2026"}])
async def test_the_unified_search_says_the_source_was_not_consulted(inviate, anni):
    testo = await _cerca_giurisprudenza_unificata_impl("appalto", fonti="amministrativa", **anni)
    assert inviate == []
    assert RICERCA in testo and "non consultata: fonte sospesa" in testo
    assert "0 risultati" not in testo


async def test_the_library_answers_a_source_error(inviate):
    ricerca = await api.cerca_decisioni_amministrative("appalto")
    lettura = await api.leggi_provvedimento_amministrativo(**RIFERIMENTI)
    assert inviate == []
    for esito in (ricerca, lettura):
        assert esito.esito == "errore_fonte" and RICERCA in esito.errore and not esito.fonti


async def test_the_session_itself_is_closed(inviate):
    with pytest.raises(client.PortaleSospeso):
        async with client.GASession():
            pass
    assert inviate == []


def test_the_client_never_poses_as_a_browser():
    agente = client._HEADERS["User-Agent"]
    assert "mcp-legal-it" in agente and "Chrome" not in agente and "Safari" not in agente


@pytest.mark.parametrize("host", ["giustizia-amministrativa.it", "www.giustizia-amministrativa.it",
                                  "mdp.giustizia-amministrativa.it"])
def test_the_supplier_probe_does_not_reach_it_either(host):
    assert "sospesa" in motivo_rifiuto_dominio(host)
