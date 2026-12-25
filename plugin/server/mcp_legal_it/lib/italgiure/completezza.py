"""Does the text of a Cassazione decision reach its end?

The public archive serves many decisions cut: of 523 civil texts kept at home (25 December 2026) 371 are not
recognised as whole. In 321 the outcome starts and is cut, in its first words or in the part on costs and fees;
in 50 it is not recognised (in a few its
first words can be read). The ``ocrdis`` field is no remedy: it is the tail of the same text, cut at the same point.

A text is complete only when both its end (closing formula or signature) and a decision before it are recognised.
A text cut inside the closing formula itself passes: only the date or the signatures are missing. Measured on 537
decisions read from the court's own PDF: 530 pass; of the other seven, five miss a part, one has an illegible
signature and one a misprint in its operative part. Cut by 300 characters or more, none of the 530 passes.
Known limit: when a page is missing BEFORE the closing formula, a verb of decision used in the reasoning («dispone
che») can still make the text pass (about one in ten of 501 texts tried with the operative part taken out).
When in doubt the reader is told that the end is missing: a needless warning costs less than an outcome made up.
"""

from __future__ import annotations

import re
from typing import Literal

StatoTesto = Literal["completo", "senza_fine", "senza_esito", "assente", "trattenuto"]

#: The heading of the operative part. In small letters it is also a turn of phrase of the reasoning («per questi
#: motivi il ricorso va accolto»), so there it counts only with a verb of decision right after it.
_PQM = re.compile(
    r"\bP\s*\.\s*Q\s*\.\s*M|\bP\s?Q\s?M(?![a-z])"
    r"|\bP\s?E\s?R\s+(?:Q\s?U\s?E\s?S\s?T\s?[IE]|T\s?A\s?L\s?I)\s*(?:M\s?O\s?T\s?I\s?V\s?I|R\s?A\s?G\s?I\s?O\s?N\s?I)"
)
_PQM_MINUSCOLO = re.compile(r"\bp\s*\.\s*q\s*\.\s*m|\bper\s+(?:questi|tali)\s+motivi", re.IGNORECASE)
_VICINO = 120
#: The verbs that decide, in the present tense: «va rigettato» belongs to the reasoning. No word boundary, because
#: the source often joins words («Corterigetta ilricorso»).
_NON_VERBO = r"(?!z|re\b|rsi\b|t[aoie]\b|t[aoie]\W|men|ndo|bil|tor|nt)"
_ESITO = re.compile(
    r"(?:r\s?igetta|(?<!in)cassa(?!\s*(?:delle|di|forense|edile)\b)|dichiara|annulla|rinvia|revoca|solleva|(?<!ri)(?<!sub)ordina(?![nr])|trasferisce)" + _NON_VERBO
    + r"|(?:respinge|accoglie|rimette|corregge|sospende)(?!re\b)|dispone(?!n)|\benuncia" + _NON_VERBO,
    re.IGNORECASE,
)
_CHIUSA = re.compile(
    r"C\s?os[iìíÌI][’'`´]?\s*(?:è\s+)?(?:stato\s+)?(?:deciso|decisa|decide\b|provveduto|deliberato|statuito|disposto)"
    r"|COS[IÌ][’'`´]?\s+(?:DECISO|PROVVEDUTO|DELIBERATO)"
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


def _dispositivo(t: str) -> str:
    """What follows the last heading of an operative part near the end; '' without one."""
    inizi = [m.end() for m in _PQM.finditer(t)]
    inizi += [m.end() for m in _PQM_MINUSCOLO.finditer(t) if _ESITO.search(t, m.end(), m.end() + _VICINO)]
    if not inizi or len(t) - max(inizi) > _DISPOSITIVO_MAX:
        return ""
    return t[max(inizi):]


def stato_testo(testo: str | None) -> StatoTesto:
    """``completo``; ``senza_fine``: the outcome starts but its end is cut; ``senza_esito``: no outcome; ``assente``;
    ``trattenuto``: the source gives a notice (as a rule «in fase di oscuramento») in place of the text."""
    t = (testo or "").rstrip()
    if not t:
        return "assente"
    coda = _dispositivo(t)
    esito = bool(_ESITO.search(coda))
    if len(t) < _TESTO_MIN and not esito and not _CHIUSA.search(t) and _PAROLE_AVVISO.search(t):
        return "trattenuto"
    chiusa = None
    for chiusa in _CHIUSA.finditer(t, max(0, len(t) - _CODA_CHIUSA)):
        pass
    if chiusa is not None:
        # A closing formula proves the end, not the outcome: a page can be missing before it.
        prima = t[max(0, chiusa.start() - _CODA_CHIUSA):chiusa.start()]
        return "completo" if esito or _ESITO.search(prima) else "senza_esito"
    if esito and _FIRMA.search(coda[-_CODA_FIRMA:]):
        return "completo"
    return "senza_fine" if esito else "senza_esito"


#: The shortest of the texts kept at home has 1,501 characters: below this, without an outcome and a closing
#: formula, it is no judgment. With one of these words it is the source's notice; without, only the link is withheld.
_TESTO_MIN = 1000
_PAROLE_AVVISO = re.compile(r"oscura|anonimizza|sentenza\s+richiesta|non\s+(?:è\s+)?disponibil|in\s+(?:fase|corso)\s+di", re.IGNORECASE)
#: Signs that personal data are, or are to be, hidden: the source's notices, the order of art. 52 D.Lgs. 196/2003,
#: masks and initials in place of a name. A sign too many costs only the direct link.
_OSCURAMENTO = re.compile(
    r"oscurament|oscurat[ioae]\b|anonimizza|\bomissis\b|\*\s*\*|\bX{3,}|_{4,}|\.{6,}"
    r"|(?:\[\s*(?:\.{3}|…)\s*\]|\(\s*(?:\.{3}|…)\s*\))\s*,?\s*(?:nat[oa]\b|rappresentat|residente|elettivamente|domiciliat)"
    r"|(?:caso\s+di|di)\s*(?:diffusione|riproduzione)\s+del(?:la)?\s*presente"
    r"|(?:omett\w+|omess\w+|omission\w+|oscur\w+)[^.;]{0,120}(?:generalit|identificativ|\bnom[ei]\b|nominativ)"
    r"|(?:generalit|identificativ)[^.;]{0,120}(?:omett|omess|omission|oscur)"
    r"|\bart(?:icolo|\.)?\s*52\b[^;]{0,60}(?:\b196\b|privacy|protezione\s+dei\s+dati)",
    re.IGNORECASE,
)
_INIZIALI = re.compile(
    r"\b([ABD-RT-Z])\.\s?\1\."  # A.A., B.B.: the Court's own masks (not C.C. and S.S., which are abbreviations)
    r"|\b(?:da|contro|confronti\s+di|ricorrente|minore)\s*:?\s*[A-Z]\.\s?[A-Z]\.(?:\s?[A-Z]\.)?\s*"
    r"(?:,|\(|e\s|nat[oa]\b|rappresentat|elettivamente|domiciliat|[A-Z]\.\s?[A-Z]\.)"
)


def segni_di_oscuramento(testo: str | None) -> bool:
    """True when the text shows that a name is hidden, or must be: the court's PDF might still show it.

    So for a text too short to be a judgment: whatever it is, it does not prove that nothing is hidden.
    """
    corto = 0 < len((testo or "").strip()) < _TESTO_MIN and stato_testo(testo) != "completo"
    return corto or bool(_OSCURAMENTO.search(testo or "") or _INIZIALI.search(testo or ""))


_ATTACH = "https://www.italgiure.giustizia.it/xway/application/nif/clean/hc.dll"
_NOME_PDF = re.compile(r"\./[0-9]{8}/(snciv|snpen)@[A-Za-z0-9_@]+\.pdf")


def url_pdf(filename: str, kind: str, numero: str, anno: str) -> str | None:
    """Address of the court's PDF from the record's ``filename``; None unless the name is this decision's own."""
    m = _NOME_PDF.fullmatch(filename or "")
    if not m or m.group(1) != kind:
        return None
    for lettera, valore in (("n", numero), ("a", anno)):
        nel_nome = re.search(rf"@{lettera}([0-9]+)(?=@|\.)", filename)
        if not nel_nome or not str(valore).isdecimal() or int(nel_nome.group(1)) != int(valore):
            return None
    return f"{_ATTACH}?verbo=attach&db={kind}&id={filename[:-4]}.clean.pdf"


def solo_avviso(ocr: str | None, ocrdis: str | None) -> bool:
    """True when the source gives a notice in place of the decision: no other field of the record is to be shown."""
    if stato_testo(ocr) == "trattenuto":
        return True
    # With a real text the Dispositivo is only its tail: a cut one must never hide the whole decision.
    return len((ocr or "").strip()) < _TESTO_MIN and stato_testo(ocrdis) == "trattenuto"


def avviso_incompleto(stato: StatoTesto, pdf: str | None, solo_dispositivo: bool = False) -> str | None:
    """The warning, for the lawyer and for the model, that opens and closes an incomplete text."""
    if stato == "completo":
        return None
    # Without a direct address (none known, or a name may be hidden) the reader is sent to the court's own search.
    dove = (
        f"PDF ufficiale: {pdf} (se non si apre, cercare la decisione su " if pdf
        else "PDF ufficiale: da cercare nell'archivio della Corte ("
    ) + "https://www.italgiure.giustizia.it/sncass/)"
    if stato == "trattenuto":
        titolo, cosa = "Testo non disponibile alla fonte", (
            "al suo posto la fonte dà solo un avviso, di regola perché la Corte sta oscurando i dati personali. Non indicare "
            "contenuto, esito né nomi delle parti, e non cercarli altrove"
        )
    elif stato == "assente" and solo_dispositivo:
        titolo, cosa = "Testo incompleto alla fonte", (
            "c'è solo il dispositivo, manca la motivazione. Riportare le sole parole del dispositivo, senza completarlo né dedurre i motivi"
        )
    elif stato == "assente":
        titolo, cosa = "Testo non disponibile alla fonte", "non indicare contenuto né esito della decisione: qui non ci sono"
    elif stato == "senza_esito":
        titolo, cosa = "Testo incompleto alla fonte", (
            "manca la fine o una parte del testo, e l'esito non risulta con certezza. NON dedurre l'esito (rigetto, "
            "accoglimento, cassazione, spese) dalla motivazione"
        )
    else:
        titolo, cosa = "Testo incompleto alla fonte", (
            "manca la fine. Il dispositivo comincia ma è tagliato: riportare solo le parole che si leggono, NON completarlo e "
            "NON dedurre il resto (rinvio, spese, altre statuizioni)"
        )
    return f"**{titolo}**: {cosa}. Avvisare l'utente e dargli il collegamento. {dove}"
