"""Statutes and decisions of a reading copy, through the plugin's public library (mcp_legal_it.api)."""
from __future__ import annotations

import asyncio
import os
import re
import sys
from pathlib import Path

#: Shorter than this, what the archive serves is a notice ("in fase di oscuramento"), not a decision.
TESTO_MINIMO = 500


def carica_api():
    """mcp_legal_it.api of the plugin this skill ships in (or of the checkout it is developed in)."""
    base = Path(__file__).resolve().parents[3]  # plugin/ when installed, content/ in the repository
    for server in (base / "server", base.parent / "plugin" / "server"):
        if (server / "mcp_legal_it" / "api").is_dir():
            if str(server) not in sys.path:
                sys.path.insert(0, str(server))
            break
    try:
        from mcp_legal_it import api
    except ImportError as exc:
        raise SystemExit(f"Server del plugin non caricabile ({exc}): usare il comando «uv run … --project» di SKILL.md.")
    return api


# --- decisions ---------------------------------------------------------------------------------

async def _scarica(api, spec, key, archivio):
    numero, anno = (int(x) for x in key.split("/"))
    cass = archivio != "costituzionale"
    d = await api.leggi_decisione(api.RiferimentoDecisione(
        corte="cassazione" if cass else "corte_costituzionale", numero=numero, anno=anno,
        archivio=archivio if cass else None))
    if d.esito == "ambigua":
        return "AMBIGUA: " + "; ".join(str(c.attributi and c.attributi.estremi) for c in d.candidati)
    if d.esito != "trovata":
        dal = f", archivio dal {d.archivio_dal}" if d.archivio_dal else ""
        return f"NON LETTA ({d.motivo or d.esito}{dal})" + (f": {d.errore}" if d.errore else "")
    g = d.testo_grezzo
    if g is None or len(g.testo.strip()) < TESTO_MINIMO:
        return "SENZA TESTO" + (f": la fonte risponde «{g.testo.strip()}»" if g and g.testo.strip() else "")
    # the Cassazione's text is the whole decision; the Consulta's comes in three parts
    parti = [g.testo] if cass else [g.epigrafe, g.testo, g.dispositivo]
    estremi = (d.attributi and d.attributi.estremi) or f"{'Cass.' if cass else 'Corte cost.'}, n. {numero}/{anno}"
    testo = "\n\n".join(p.strip() for p in parti if p)
    fonte = d.fonte.nome if d.fonte else ("Italgiure" if cass else "Corte costituzionale")
    os.makedirs(spec.dsent, exist_ok=True)
    with open(spec.sentenza_txt(key), "w", encoding="utf-8") as fh:
        fh.write(f"{estremi} (fonte: {fonte})\n\n{testo}\n")
    print(f"{key}: {len(testo)} caratteri, {estremi}")
    return None


def scarica_sentenze(spec):
    """Download every decision of the spec; 1 when one of them has no text."""
    api = carica_api()

    async def tutte():
        mancanti = 0
        for key, titolo, archivio in spec.sent:
            try:
                errore = await _scarica(api, spec, key, archivio)
            except Exception as exc:  # one failure must not stop the others
                errore = f"ERRORE {exc}"
            if errore:
                mancanti += 1
                print(f"!! {key} ({titolo}): {errore}")
                if os.path.exists(spec.sentenza_txt(key)):
                    print(f"   resta il testo già scaricato: {spec.sentenza_txt(key)}")
        return mancanti

    n = asyncio.run(tutte())
    print(f"{len(spec.sent) - n} decisioni lette su {len(spec.sent)}")
    return 1 if n else 0


# --- statutes ----------------------------------------------------------------------------------

def collega_norme(riferimenti):
    """{citation: (url, error)} for the citations (or URLs) of the spec's u() calls.

    Parsing is offline; only an act cited by its year alone («D.Lgs. n. 231/2002») asks
    Normattiva for its date, without which the link would open nothing.
    """
    esiti = {r: (r, None) for r in riferimenti if r.startswith("http")}
    da_leggere = [r for r in dict.fromkeys(riferimenti) if r not in esiti]
    if not da_leggere:
        return esiti
    api = carica_api()

    async def uno(rif):
        letto = api.leggi_riferimento(rif)
        if letto.esito != "trovato":
            return None, letto.errore or letto.esito
        dati = letto.norma_data[0]
        if dati.data_risolta:
            return (dati.url, None) if dati.url else (None, "nessun indirizzo per questo atto")
        t = await api.testo_articolo(dati, canale="html")
        if t.esito == "trovato" and t.norma_data and t.norma_data.data_risolta:
            return t.url, None
        return None, f"data dell'atto non trovata ({t.errore or t.esito})"

    async def tutte():
        for rif in da_leggere:
            try:
                esiti[rif] = await uno(rif)
            except Exception as exc:  # reported like any other citation without a link
                esiti[rif] = (None, str(exc))

    asyncio.run(tutte())
    return esiti


_URN = re.compile(r"urn:nir:stato:([a-z.]+)(?::(\d{4}-\d\d-\d\d);(\d+))?(?::(\d+))?(?:~art([\w.]+))?(?:!vig=[\d-]+|@originale)?$")


def _senza_data(url):
    """The address without «!vig=…», which the API adds to acts that already have a future version."""
    return re.sub(r"!vig=[\d-]+$", "", url)


def verifica_norme(urls):
    """[(url, ok, message)]: whether each link's article exists, read through the plugin.

    ok is None for what cannot be checked from here (EUR-Lex refuses automatic requests).
    """
    if not urls:
        return []
    api = carica_api()

    async def uno(url):
        m = _URN.search(url)
        if not m:
            return None, "da aprire a mano"
        tipo, data, numero, parte, art = m.groups()
        if not art:
            return None, "atto intero: da aprire a mano"
        letto = api.riferimento_da_parametri(tipo.replace(".", " "), art, data or "", numero or "", allegato=parte)
        if not letto.norma_data:
            return False, letto.errore or letto.esito
        t = await api.testo_articolo(letto.norma_data[0], canale="html")
        if t.esito != "trovato":
            return False, f"{t.esito}: {t.errore or ''}"
        inizio = " ".join(t.article_text.split())[:75]
        if _senza_data(t.url) != _senza_data(url):
            return False, f"l'articolo si trova a un altro indirizzo: {t.url}"
        return True, inizio

    async def tutte():
        out = []
        for url in urls:
            try:
                ok, msg = await uno(url)
            except Exception as exc:
                ok, msg = False, f"ERRORE {exc}"
            out.append((url, ok, msg))
        return out

    return asyncio.run(tutte())
