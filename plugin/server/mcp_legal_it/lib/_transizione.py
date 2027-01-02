"""A rule that still governs today and stops on a known date.

`_regime.py` flags tools that compute under a rule already replaced. This module
covers the step before that: the rule a tool applies is the one in force today,
but the law has already fixed the day it stops applying. The D.P.R. 131/1986
(imposta di registro) is the case in point: art. 204 co. 1 lett. f of the testo
unico in D.Lgs. 123/2025 abrogates its articles, tariffa and prospetto dei
coefficienti from the date of art. 205, which art. 4 co. 5 d.l. 200/2025 moved to
1 January 2027 (decision LI-061).

Until that date the answer is right and keeps the grade the tool declares; it
only has to say that the rule has an end date, because a model computing today
for an act with effects next year would otherwise take the figure as final.
From that date on the tool must not apply the old rule in silence. A tool that
implements the rule that follows (`Disciplina.raffronto`) computes under it and says
so; one that does not refuses, and the refusal is not negotiable through `accetta_precisione`: a figure computed
under a rule that no longer governs the date of the calculation is wrong, not
imprecise -- the same line `_precision.py` draws for an expired table under a
figure about today.

The date is the calculation date, read through `_clock.today()`, so a pinned
`LEGAL_TODAY` moves it, unless the tool takes the year of the deed (`anno=`). Reading it is a recorded consult on purpose: which rule
applies is a question about today, and that is what the consult means.

    @mcp.tool(tags={"calcolo", "proprieta"})
    @transitoria(DPR_131_1986)
    @sourced("tassi_legali")
    def imposta_registro_locazioni(...):
        ...

Applied under `@mcp.tool(...)` and outside `@sourced`, like `@previgente`:
`wraps` carries the signature and the markers `@sourced` set, so the schema and
the audit see the tool unchanged.
"""

from __future__ import annotations

import inspect
from dataclasses import dataclass, replace
from datetime import date
from functools import wraps

from ._regime import _annotazioni_da_propagare

from . import _clock, _precision

#: The field the notice lands in, in a dict answer.
CAMPO_AVVISO = "avviso_disciplina"
#: The error code of the refusal.
ERRORE = "disciplina_non_applicabile"


@dataclass(frozen=True)
class Disciplina:
    """A rule in force today with a fixed last day."""

    #: How the answer names the rule, e.g. "D.P.R. 131/1986".
    nome: str
    #: The last day the rule applies; from the next day the tool refuses.
    ultimo_giorno: date
    #: What applies from the day after, with the provision that fixes the date.
    subentra: str
    #: A pending change to the rule that follows, named until it is final; empty
    #: when there is none. Only what an official source states (LI-062).
    in_corso: str = ""
    #: What an answer computed under the rule that follows says of the old one. Set only
    #: when the tools implement that rule; empty, they refuse from its first day.
    raffronto: str = ""

    @property
    def avviso_dopo(self) -> str:
        """The fixed notice of an answer computed under the rule that follows."""
        return (
            f"Calcolo secondo {self.subentra}, applicabile dal "
            f"{_giorno_esteso(self._primo_giorno_dopo)}. {self.raffronto}"
            + (f" {self.in_corso}" if self.in_corso else "")
        )

    def norma(self, prima: str, dopo: str, giorno: date | None = None) -> str:
        """The citation that applies on `giorno` (default: today)."""
        return prima if self.applicabile(giorno or _clock.today()) else dopo

    @property
    def avviso(self) -> str:
        """The fixed notice a computed answer carries."""
        return (
            f"Calcolo secondo il {self.nome}, applicabile fino al "
            f"{self.ultimo_giorno.strftime('%d/%m/%Y')}. Dal "
            f"{_giorno_esteso(self._primo_giorno_dopo)} si applica {self.subentra}: "
            "per atti con effetti da quella data il calcolo va rifatto."
            + (f" {self.in_corso}" if self.in_corso else "")
        )

    @property
    def _primo_giorno_dopo(self) -> date:
        return date.fromordinal(self.ultimo_giorno.toordinal() + 1)

    def applicabile(self, giorno: date) -> bool:
        return giorno <= self.ultimo_giorno

    def applicabile_all_anno(self, anno: int) -> bool:
        """Whether the rule governs the whole tax year `anno`."""
        return anno <= self.ultimo_giorno.year

    def rifiuto(self, giorno: date, grado: str | None) -> dict:
        """The answer when the calculation date is past the rule's last day."""
        return {
            "errore": ERRORE,
            "messaggio": (
                f"Calcolo non eseguito: il tool applica il {self.nome}, applicabile fino al "
                f"{self.ultimo_giorno.strftime('%d/%m/%Y')}, e la data del calcolo è il "
                f"{giorno.strftime('%d/%m/%Y')}. Dal {_giorno_esteso(self._primo_giorno_dopo)} "
                f"si applica {self.subentra}, che il tool non implementa ancora: nessun importo "
                "viene fornito secondo una disciplina che non si applica più."
            ),
            "data_calcolo": giorno.isoformat(),
            "disciplina": {
                "applicata_dal_tool": self.nome,
                "applicabile_fino_al": self.ultimo_giorno.isoformat(),
                "subentra": self.subentra,
            },
            "precisione": {
                "dichiarata": grado if grado in _precision.GRADI else _precision.ESATTO,
                "effettiva": "nessuna",
                "motivo": f"il {self.nome} non si applica alla data del calcolo",
            },
        }


_MESI = (
    "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno",
    "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre",
)


def _giorno_esteso(giorno: date) -> str:
    """«1° gennaio 2027»: the ordinal on the first of the month, as the law writes it."""
    numero = "1°" if giorno.day == 1 else str(giorno.day)
    return f"{numero} {_MESI[giorno.month - 1]} {giorno.year}"


#: The imposta di registro rule (decision LI-061). Art. 204 co. 1 lett. f D.Lgs.
#: 123/2025 abrogates its articles 1-50, 54-68, 77, 79-81, the tariffa, the tabella
#: and the prospetto dei coefficienti from the date of art. 205 co. 1, which art. 4
#: co. 5 d.l. 200/2025 set to 1 January 2027 (both read on Normattiva, 2 Nov 2026).
#: `in_corso` is the Consiglio dei ministri press release n. 201 of 3 Dec 2026
#: (governo.it): a correttivo of the tax delegation decrees, approved in final
#: examination and not in the Gazzetta on 22 Dec 2026. The release does not say which
#: articles it touches. Read the decree against the tools when it is published, then
#: drop the sentence.
#: `raffronto`: rates and fixed amounts read on 22 Dec 2026 in the tariffa annexed to the
#: testo unico (allegati 1 and 2, GU n. 186 of 12 Aug 2025, S.O. 29) and in its amendments
#: (D.Lgs. 141/2026, GU n. 181 of 6 Aug 2026, S.O. 28), which change citations only.
DPR_131_1986 = Disciplina(
    nome="D.P.R. 131/1986",
    ultimo_giorno=date(2026, 12, 31),
    subentra=(
        "il testo unico di cui al D.Lgs. 123/2025 (art. 205, come modificato dall'art. 4, "
        "comma 5, del d.l. 200/2025)"
    ),
    in_corso=(
        "Un decreto legislativo correttivo dei decreti della delega fiscale è stato approvato "
        "in esame definitivo dal Consiglio dei ministri il 3/12/2026 (comunicato n. 201) e al "
        "22/12/2026 non risulta in Gazzetta Ufficiale: potrebbe toccare questa disciplina."
    ),
    raffronto=(
        "Per gli atti fino al 31/12/2026 si applica il D.P.R. 131/1986, con le stesse "
        "aliquote e misure fisse."
    ),
)

#: The reduction for a lease taxed for its whole term follows the legal rate.
DPR_131_1986_LOCAZIONI = replace(
    DPR_131_1986,
    raffronto=(
        "Per gli atti fino al 31/12/2026 si applica il D.P.R. 131/1986, con le stesse aliquote e "
        "misure fisse. La riduzione per il pagamento dell'intera durata usa invece il saggio legale "
        "della data del calcolo, diverso da quello del 2026."
    ),
)

#: The usufrutto coefficients change with the legal rate: an act of a year is valued with the
#: prospetto of that year (art. 50 co. 6 and art. 102 co. 2 of the testo unico).
DPR_131_1986_USUFRUTTO = replace(
    DPR_131_1986,
    raffronto=(
        "Per gli atti formati e le successioni aperte fino al 31/12/2026 valgono i coefficienti "
        "di quell'anno: indicare `anno: 2026`."
    ),
)

#: Same testo unico, same date: art. 204 co. 1 lett. l) and m) abrogates the articles on the
#: inheritance tax and on the ipotecaria and catastale taxes. The rule is that of the day the
#: succession opens, not of the day of the return.
DLGS_346_1990 = replace(
    DPR_131_1986,
    nome="D.Lgs. 346/1990",
    raffronto=(
        "Per le successioni aperte fino al 31/12/2026 si applicano il D.Lgs. 346/1990 e il "
        "D.Lgs. 347/1990, con le stesse aliquote, franchigie e misure fisse."
    ),
)


#: The income tax rule: the testo unico of D.Lgs. 117/2026 applies from 1 January 2027 (art. 377 co. 1). The
#: rule is that of the tax year, not of the day of the calculation: `applicabile_all_anno`.
TUIR_917_1986 = Disciplina(
    nome="D.P.R. 917/1986",
    ultimo_giorno=date(2026, 12, 31),
    subentra="il testo unico di cui al D.Lgs. 117/2026 (art. 377)",
)


def avviso_iva_forfettario() -> str | None:
    """From 2027 an invoice of the regime forfettario is not always without VAT.

    Art. 1 co. 30 L. 242/2026 raises the limit to 100,000 euro for income tax only (art. 232
    co. 1-bis D.Lgs. 117/2026); for VAT it stays 85,000.
    """
    if _clock.today().year < 2027:
        return None
    return (
        "Fattura senza IVA solo se ricavi o compensi dell'anno precedente non superano 85.000 euro e se nell'anno in corso non "
        "si superano 100.000 euro: oltre, l'IVA è dovuta già dalle operazioni che comportano il superamento (art. 238 co. 1 "
        "D.Lgs. 117/2026). Dal 2027 il limite "
        "del forfettario sale a 100.000 euro per le sole imposte sui redditi (art. 232 co. 1-bis D.Lgs. 117/2026; "
        "art. 1 co. 30 L. 242/2026), non per l'IVA. Nella fascia intermedia verificare con un consulente."
    )


def _attach(result: object, avviso: str) -> object:
    """The notice on a computed answer; an input error carries none."""
    if isinstance(result, dict):
        if "errore" in result:
            return result
        return {**result, CAMPO_AVVISO: avviso}
    if isinstance(result, str):
        return result + f"\n\n> **Disciplina applicata**: {avviso}"
    return result


def _argomenti(fn, args: tuple, kwargs: dict) -> dict:
    """The arguments by name, however they were passed."""
    return inspect.signature(fn).bind_partial(*args, **kwargs).arguments


def transitoria(disciplina: Disciplina, anno: str | None = None):
    """Mark a tool as applying a rule that stops on `disciplina.ultimo_giorno`.

    `anno` names the parameter with the year of the deed, when the tool has one: the rule
    is then that year's, whatever day it is.
    """

    def _giorno(fn, args: tuple, kwargs: dict) -> date:
        valore = _argomenti(fn, args, kwargs).get(anno) if anno else None
        return date(min(max(valore, 1), 9999), 12, 31) if valore else _clock.today()

    def _avviso(giorno: date) -> str | None:
        """The notice for that day, or None when the tool has no rule to apply."""
        if disciplina.applicabile(giorno):
            return disciplina.avviso
        return disciplina.avviso_dopo if disciplina.raffronto else None

    def decorate(fn):
        grado = _precision.declared(fn)
        dichiarata = grado.grado if grado else None

        if inspect.iscoroutinefunction(fn):
            @wraps(fn)
            async def wrapper(*args, **kwargs):
                giorno = _giorno(fn, args, kwargs)
                avviso = _avviso(giorno)
                if avviso is None:
                    return disciplina.rifiuto(giorno, dichiarata)
                return _attach(await fn(*args, **kwargs), avviso)
        else:
            @wraps(fn)
            def wrapper(*args, **kwargs):
                giorno = _giorno(fn, args, kwargs)
                avviso = _avviso(giorno)
                if avviso is None:
                    return disciplina.rifiuto(giorno, dichiarata)
                return _attach(fn(*args, **kwargs), avviso)

        # `wraps` copies `__dict__`: `__signature__`, `__sourced_datasets__` and the
        # other markers travel with the wrapper, so the schema does not change. The
        # annotations are the exception on Python 3.14 (PEP 649): re-expose them, as
        # `@previgente` does, or the schema dies on a parameter's missing hint (#49).
        annotations = _annotazioni_da_propagare(fn)
        if annotations:
            wrapper.__annotations__ = annotations
        wrapper.__disciplina_transitoria__ = disciplina
        return wrapper

    return decorate
