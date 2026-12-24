"""TMview is suspended (24 December 2026): it rejects the program under its own name.

Every way in is called through an httpx.MockTransport that records what is sent.
"""

import httpx
import pytest

from mcp_legal_it import api
from mcp_legal_it.lib.dpa_probe.client import motivo_rifiuto_dominio
from mcp_legal_it.lib.tmview import client
from mcp_legal_it.tools import tmview as tools

ST13 = "EM500000018203824"


@pytest.fixture
def inviate():
    sent: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(str(request.url))
        return httpx.Response(200, headers={"Set-Cookie": "a=b"}, json={"totalResults": 0, "tradeMarks": []})

    def factory(fonte, **kwargs):
        return httpx.AsyncClient(transport=httpx.MockTransport(handler), **kwargs)

    with api.configurazione(client_factory=factory):
        yield sent


def test_the_source_is_suspended():
    assert client.SOSPESA is True


@pytest.mark.parametrize("nome, argomenti, link", [
    ("cerca_marchi", {"query": "BARILLA"}, client.RICERCA_UFFICIALE),
    ("verifica_anteriorita_marchio", {"nome": "BARILLA", "classi_nizza": "30"}, client.RICERCA_UFFICIALE),
    ("leggi_marchio", {"st13": ST13}, client.public_detail_url(ST13)),
])
async def test_a_tool_sends_nothing_and_gives_the_official_page(inviate, nome, argomenti, link):
    tool = getattr(tools, nome)
    testo = await getattr(tool, "fn", tool)(**argomenti)
    assert inviate == []
    assert testo.startswith("**Fonte sospesa**") and link in testo and "nel proprio browser" in testo
    # an unsearched name is never reported as free, nor the source as down
    for frase in ("Nessun marchio", "nessun marchio anteriore", "non raggiungibile", "circa un minuto"):
        assert frase not in testo


async def test_the_fixture_would_see_a_request(inviate, monkeypatch):
    monkeypatch.setattr(client, "SOSPESA", False)
    await tools._cerca_marchi_impl("BARILLA")
    assert inviate


def test_the_client_never_poses_as_a_browser():
    agente = client._HEADERS["User-Agent"]
    assert "mcp-legal-it" in agente and "Chrome" not in agente
    assert "Origin" not in client._HEADERS and "Referer" not in client._HEADERS


def test_the_supplier_probe_does_not_reach_it_either():
    assert "sospesa" in motivo_rifiuto_dominio("www.tmdn.org")
