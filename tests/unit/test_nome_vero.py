"""Every source is asked under the program's own name, never a browser's (24 December 2026)."""

import re
from pathlib import Path

import pytest

import mcp_legal_it
from mcp_legal_it.core import _http
from mcp_legal_it.core.identita import USER_AGENT
from mcp_legal_it.lib.consob import client as consob
from mcp_legal_it.lib.corte_cost import client as corte_cost
from mcp_legal_it.lib.gazzetta import client as gazzetta
from mcp_legal_it.lib.giustizia_amm import client as giustizia_amm
from mcp_legal_it.lib.gpdp import client as gpdp
from mcp_legal_it.lib.italgiure import client as italgiure
from mcp_legal_it.lib.tmview import client as tmview

PACCHETTO = Path(mcp_legal_it.__file__).parent
BROWSER = re.compile(r"AppleWebKit|Chrome/|Safari/|Firefox/|Gecko/|Windows NT|Macintosh|X11;")

#: Clients still to be moved, one source at a time, starting with Normattiva. This list only
#: gets shorter: a file that no longer poses as a browser must leave it.
DA_CORREGGERE = {
    "lib/anac/client.py",
    "lib/brocardi/client.py",
    "lib/cerdef/client.py",
    "lib/cgue/client.py",  # the texts; the search already carries our name
    "lib/dpa_probe/client.py",
    "lib/visualex/akn_fetch.py",
    "lib/visualex/scraper.py",  # Normattiva and EUR-Lex
}


def test_no_other_file_poses_as_a_browser():
    trovati = {
        str(f.relative_to(PACCHETTO).as_posix())
        for f in PACCHETTO.rglob("*.py") if BROWSER.search(f.read_text(encoding="utf-8"))
    }
    assert trovati == DA_CORREGGERE


@pytest.mark.parametrize("client", [consob, corte_cost, gazzetta, giustizia_amm, gpdp, italgiure, tmview])
def test_the_client_sends_our_name(client):
    assert client._HEADERS["User-Agent"] == USER_AGENT


def test_the_name_says_who_and_where_and_nothing_about_the_user():
    assert re.fullmatch(r"LegalIT/\S+ \(\+https://github\.com/LexCraft-IT/mcp-legal-it\)", USER_AGENT)
    assert not BROWSER.search(USER_AGENT) and "Mozilla" not in USER_AGENT


def test_consob_is_asked_no_faster_than_its_robots_txt_says(politiche_vere):
    regole = politiche_vere["consob"]
    assert regole.intervallo >= 3.0 and regole.concorrenza == 1
