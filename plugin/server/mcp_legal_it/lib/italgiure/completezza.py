"""Does the text of a Cassazione decision reach its end?

The public archive serves many decisions cut: on 523 civil texts kept at home (25 December 2026) 377 stop
before the closing formula, usually a few hundred characters from the end, and 58 of them before the outcome.
The ``ocrdis`` field is no remedy: it is the tail of the same text, cut at the same point.

A text is complete only when its end is recognised (closing formula or signature). Measured on the 537
decisions read from the court's own PDF: 532 are recognised as whole, and the five others do stop halfway.
When in doubt the reader is told that the end is missing: a needless warning costs less than an outcome made up.
"""

from __future__ import annotations

import re
from typing import Literal

StatoTesto = Literal["completo", "senza_fine", "senza_esito", "assente"]

_PQM = re.compile(
    r"\bP\s*\.\s*Q\s*\.\s*M|\bP\s?Q\s?M(?![a-z])"
    r"|\bP\s?[Ee]\s?[Rr]\s+(?:[Qq]\s?[Uu]\s?[Ee]\s?[Ss]\s?[Tt]\s?[IiEe]|[Tt][Aa][Ll][Ii])\s*"
    r"(?:[Mm]\s?[Oo]\s?[Tt]\s?[Ii]\s?[Vv]\s?[Ii]|[Rr][Aa][Gg][Ii][Oo][Nn][Ii])"
)
_ESITO = re.compile(
    r"rigett|respin|accogli|inammissibil|improcedibil|improseguibil|inefficac|estint|estinzion|cassa\s|annulla"
    r"|corregge|revoca|enunci|rimett|rinvia|solleva|sospend|competen|cessat|qualific"
    r"|difetto\s+(?:assoluto\s+)?(?:di\s+)?giurisdizion",
    re.IGNORECASE,
)
_CHIUSA = re.compile(
    r"\bC\s?os[iìíÌI][’'`´]?\s*(?:è\s+)?(?:stato\s+)?(?:deciso|decisa|decide|provveduto|deliberato|statuito|disposto)"
    r"|\bCOS[IÌ][’'`´]?\s+(?:DECISO|PROVVEDUTO|DELIBERATO)"
    r"|(?:^|[.;:)]\s*)(?:Deciso|Decisa|DECISO)\s+(?:in|a|il|nella)\b"
    r"|\bDepositat[oa]\s+in\s+[Cc]ancelleria"
)
_FIRMA = re.compile(
    r"(?:Il|La|IL|LA)\s*(?:Presidente|PRESIDENTE|Consiglier[ea]|CONSIGLIER[EA])\b"
    r"|\bRoma\s*,\s*(?:l[iì][’']?\s*|il\s+|addì\s+|così\s+deciso\s+il\s+)?\d"
)
#: The closing formula is looked for here, the signature nearer to the end.
_CODA_CHIUSA, _CODA_FIRMA = 1500, 300
#: A «P.Q.M.» further than this from the end is one quoted from an earlier judgment.
_DISPOSITIVO_MAX = 6000


def stato_testo(testo: str | None) -> StatoTesto:
    """``completo``; ``senza_fine``: the outcome starts but its end is cut; ``senza_esito``: no outcome; ``assente``."""
    t = (testo or "").rstrip()
    if not t:
        return "assente"
    pqm = [m.end() for m in _PQM.finditer(t)]
    coda = t[pqm[-1]:] if pqm else ""
    esito = bool(coda) and len(coda) <= _DISPOSITIVO_MAX and bool(_ESITO.search(coda))
    if _CHIUSA.search(t[-_CODA_CHIUSA:]) or (esito and _FIRMA.search(coda[-_CODA_FIRMA:])):
        return "completo"
    return "senza_fine" if esito else "senza_esito"


_ATTACH = "https://www.italgiure.giustizia.it/xway/application/nif/clean/hc.dll"
_NOME_PDF = re.compile(r"\./[0-9]{8}/(snciv|snpen)@[A-Za-z0-9_@]+\.pdf")


def url_pdf(filename: str, kind: str, numero: str, anno: str) -> str | None:
    """Address of the court's PDF from the record's ``filename``; None unless the name is this decision's own."""
    m = _NOME_PDF.fullmatch(filename or "")
    if not m or m.group(1) != kind:
        return None
    for lettera, valore in (("n", numero), ("a", anno)):
        nel_nome = re.search(rf"@{lettera}([0-9]+)(?=@|\.)", filename)
        if nel_nome and (not str(valore).isdecimal() or int(nel_nome.group(1)) != int(valore)):
            return None
    return f"{_ATTACH}?verbo=attach&db={kind}&id={filename[:-4]}.clean.pdf"


def avviso_incompleto(stato: StatoTesto, pdf: str | None) -> str | None:
    """The warning, for the lawyer and for the model, that opens and closes an incomplete text."""
    if stato == "completo":
        return None
    dove = (
        f"apri il PDF ufficiale: {pdf} (se non si apre, cerca la decisione su " if pdf
        else "apri il PDF ufficiale (cerca la decisione su "
    ) + "https://www.italgiure.giustizia.it/sncass/)"
    if stato == "assente":
        return (
            f"**Testo non disponibile alla fonte**: {dove}. Non indicare contenuto né esito della decisione: qui non ci sono."
        )
    if stato == "senza_esito":
        cosa = (
            "manca la fine e l'esito non risulta dal testo ricevuto. NON dedurre l'esito (rigetto, accoglimento, cassazione, "
            "spese) dalla motivazione: dillo all'utente"
        )
    else:
        cosa = (
            "manca la fine. Il dispositivo comincia ma è tagliato: riporta solo le parole che si leggono e NON completarlo né "
            "dedurre il resto (rinvio, spese, altre statuizioni): dillo all'utente"
        )
    return f"**Testo incompleto alla fonte**: {cosa}; {dove}."
