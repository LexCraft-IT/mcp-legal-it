"""Calcoli e generazione di atti giudiziari: Contributo Unificato (DPR 115/2002), diritti di copia
(cartacei e PCT), pignoramento stipendio (art. 545 c.p.c.), imposta di registro su atti giudiziari.
Generazione bozze: sollecito pagamento, decreto ingiuntivo, precetto, sfratto per morosità,
procura alle liti, attestazione conformità PCT, relata PEC, note trattazione scritta e altri atti."""

import hashlib
import json
import re
import unicodedata
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

from mcp_legal_it.lib import _clock, _data
from mcp_legal_it.server import mcp
from mcp_legal_it.lib._numeri import numero_it
from mcp_legal_it.lib._data import sourced
from mcp_legal_it.lib._transizione import DPR_131_1986, transitoria

_DATA = Path(__file__).resolve().parent.parent / "data"

with open(_DATA / "contributo_unificato.json", encoding="utf-8") as f:
    _CU = json.load(f)

with open(_DATA / "tassi_legali.json", encoding="utf-8") as f:
    _TASSI_LEGALI = json.load(f)["tassi"]

with open(_DATA / "tassi_mora.json", encoding="utf-8") as f:
    _TASSI_MORA = json.load(f)["tassi"]

with open(_DATA / "tribunali_competenti.json", encoding="utf-8") as f:
    _TRIBUNALI_COMPETENTI = {
        k: v for k, v in json.load(f).items() if not k.startswith("_")
    }  # `_`-prefixed keys are metadata (see mcp_legal_it/lib/_data.py), not records

with open(_DATA / "codici_ruolo.json", encoding="utf-8") as f:
    _CODICI_RUOLO = json.load(f)["codici"]


def _parse_date(d: str) -> date:
    return date.fromisoformat(d)


def _days_in_year(year: int) -> int:
    return 366 if (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 365


def _get_tasso_mora(d: date) -> dict:
    for t in _TASSI_MORA:
        if _parse_date(t["dal"]) <= d <= _parse_date(t["al"]):
            return t
    if d > _parse_date(_TASSI_MORA[-1]["al"]):
        return _TASSI_MORA[-1]
    return None


def _lookup_scaglione(scaglioni: list, valore: float) -> float:
    for s in scaglioni:
        if "fino_a" in s and valore <= s["fino_a"]:
            return s["importo"]
        if "oltre" in s:
            return s["importo"]
    return scaglioni[-1]["importo"]


#: I tipi di procedimento che `_calcola_cu_base` conosce (docstring del tool e validazione).
_TIPI_CU = (
    "cognizione", "valore_indeterminabile", "valore_indeterminabile_gdp", "monitorio",
    "opposizione_decreto_ingiuntivo", "opposizione_atti_esecutivi", "esecuzione_immobiliare",
    "esecuzione_mobiliare", "cautelari", "volontaria_giurisdizione", "separazione_consensuale",
    "separazione_giudiziale", "divorzio_congiunto", "divorzio_giudiziale", "lavoro", "previdenza",
    "tributario", "tar",
)


def _calcola_cu_base(
    valore_causa: float,
    tipo_procedimento: str,
    tabella: dict | None = None,
    reddito_oltre_soglia: bool = False,
) -> float:
    """Calcola CU base primo grado.

    `tabella` is a replacement table supplied by the caller (the `alternativa`
    parameter of the `contributo_unificato` tool): when given, nothing is read
    from the shipped file, so the answer rests entirely on the caller's data.
    `reddito_oltre_soglia` is the art. 9 co. 1-bis condition for labour and
    welfare cases: the contribution is due only above three times the art. 76
    income threshold.
    """
    if tipo_procedimento not in _TIPI_CU:
        raise ValueError(
            f"tipo_procedimento non valido: {tipo_procedimento!r}; valori ammessi: {', '.join(_TIPI_CU)}"
        )
    cu = tabella if tabella is not None else _CU
    civile = cu["civile"]

    # Procedimenti a importo fisso
    fissi = {
        "esecuzione_immobiliare": civile["esecuzione_immobiliare"],
        "volontaria_giurisdizione": civile["volontaria_giurisdizione"],
        "separazione_consensuale": civile["separazione_consensuale"],
        "separazione_giudiziale": civile["separazione_giudiziale"],
        "divorzio_congiunto": civile["divorzio_congiunto"],
        "divorzio_giudiziale": civile["divorzio_giudiziale"],
    }
    if tipo_procedimento in fissi:
        return fissi[tipo_procedimento]

    # Esecuzione mobiliare: fisso 43 fino a 2.500 euro, 139 oltre (art. 13, c. 2)
    if tipo_procedimento == "esecuzione_mobiliare":
        return _lookup_scaglione(civile["esecuzione_mobiliare"]["scaglioni"], valore_causa)

    # Cautelari: ridotti del 50% della tabella ordinaria per valore
    if tipo_procedimento == "cautelari":
        return _lookup_scaglione(civile["cognizione"], valore_causa) * civile["cautelari"][
            "riduzione"
        ]

    # Cognizione (scaglioni per valore)
    if tipo_procedimento == "cognizione":
        return _lookup_scaglione(civile["cognizione"], valore_causa)

    # Valore indeterminabile: 518 in tribunale (lett. d), 237 davanti al giudice di pace (lett. c)
    if tipo_procedimento == "valore_indeterminabile":
        return civile["valore_indeterminabile"]
    if tipo_procedimento == "valore_indeterminabile_gdp":
        return civile["cognizione"][2]["importo"]

    # Monitorio e opposizione a decreto ingiuntivo (scaglioni dimezzati, art. 13 co. 3)
    if tipo_procedimento == "monitorio":
        return _lookup_scaglione(civile["procedimento_monitorio"]["scaglioni"], valore_causa)
    if tipo_procedimento == "opposizione_decreto_ingiuntivo":
        return _lookup_scaglione(civile["opposizione_decreto_ingiuntivo"]["scaglioni"], valore_causa)

    # Opposizione agli atti esecutivi: importo fisso (art. 13 co. 2, ultimo periodo)
    if tipo_procedimento == "opposizione_atti_esecutivi":
        return civile["opposizione_atti_esecutivi"]["importo"]

    # Lavoro e previdenza (art. 9 co. 1-bis): esenti fino a tre volte la soglia dell'art. 76;
    # oltre, previdenza alla lett. a) (43 euro) e lavoro alla meta' dello scaglione (co. 3)
    if tipo_procedimento == "previdenza":
        return civile["cognizione"][0]["importo"] if reddito_oltre_soglia else 0.0
    if tipo_procedimento == "lavoro":
        if not reddito_oltre_soglia:
            return 0.0
        return round(_lookup_scaglione(civile["cognizione"], valore_causa) / 2, 2)

    # Tributario (art. 13 co. 6-quater: stessi importi in primo e secondo grado)
    if tipo_procedimento == "tributario":
        return _lookup_scaglione(cu["tributario"]["scaglioni"], valore_causa)

    # TAR
    if tipo_procedimento == "tar":
        return cu["amministrativo"]["tar_ordinario"]

    return _lookup_scaglione(civile["cognizione"], valore_causa)


@mcp.tool(tags={"calcolo", "credito", "giudiziario", "sinistro"})
@sourced("contributo_unificato", alternativa="tabella_contributo_unificato")
def contributo_unificato(
    valore_causa: float,
    tipo_procedimento: str = "cognizione",
    grado: str = "primo",
    tabella_contributo_unificato: dict | None = None,
    reddito_oltre_soglia_lavoro: bool = False,
) -> dict:
    """Calcola il Contributo Unificato per valore della causa, tipo di procedimento e grado.
    Vigenza: DPR 115/2002, art. 13 (importi del testo vigente riscontrati su Normattiva il
    20/09/2026), art. 9 co. 1-bis (lavoro e previdenza), art. 13 co. 6-quater (tributario).
    Precisione: ESATTO (scaglioni per valore; +50% in appello e raddoppio in Cassazione ex art. 13
    co. 1-bis; per lavoro/previdenza e tributario in Cassazione verificare con cite_law).
    Spesso chiamato insieme a decreto_ingiuntivo() o prima di avviare una causa civile.

    Args:
        valore_causa: Valore della causa in euro (€)
        tipo_procedimento: Tipo di rito: 'cognizione', 'valore_indeterminabile' (518 in tribunale),
                           'valore_indeterminabile_gdp' (237 davanti al giudice di pace),
                           'monitorio' e 'opposizione_decreto_ingiuntivo' (metà, art. 13 co. 3),
                           'opposizione_atti_esecutivi' (168 fisso), 'esecuzione_immobiliare' (278),
                           'esecuzione_mobiliare' (43 sotto 2.500, 139 oltre), 'cautelari' (metà),
                           'volontaria_giurisdizione', 'separazione_consensuale',
                           'separazione_giudiziale', 'divorzio_congiunto', 'divorzio_giudiziale',
                           'lavoro' e 'previdenza' (esenti salvo reddito oltre tre volte la soglia
                           dell'art. 76: allora previdenza 43 euro e lavoro metà scaglione),
                           'tributario' (art. 13 co. 6-quater, stessi importi in appello), 'tar'
        grado: Grado del giudizio: 'primo', 'appello', 'cassazione'
        reddito_oltre_soglia_lavoro: Solo per 'lavoro' e 'previdenza': True se la parte ha un reddito
                           imponibile superiore a tre volte la soglia dell'art. 76 DPR 115/2002
                           (art. 9 co. 1-bis); False (default) = esente
        tabella_contributo_unificato: Tabella sostitutiva fornita dal chiamante, con la
                          stessa struttura di mcp_legal_it/data/contributo_unificato.json (almeno
                          'civile', 'tributario', 'appello', 'cassazione'). Se la fornisci,
                          il calcolo non legge la tabella inclusa: utile se vuoi garantire
                          tu la vigenza degli importi o applicare una tabella aggiornata di
                          cui disponi
    """
    if valore_causa < 0:
        return {"errore": "valore_causa non può essere negativo"}
    if grado not in ("primo", "appello", "cassazione"):
        return {"errore": f"grado non valido: {grado}", "valori_ammessi": ["primo", "appello", "cassazione"]}

    tabella = tabella_contributo_unificato or _CU
    try:
        cu_base = _calcola_cu_base(
            valore_causa, tipo_procedimento, tabella_contributo_unificato, reddito_oltre_soglia_lavoro
        )
    except ValueError as exc:
        return {"errore": str(exc), "valori_ammessi": list(_TIPI_CU)}

    note = []
    moltiplicatore = 1.0
    if grado == "appello":
        if tipo_procedimento == "tributario":
            # Art. 13 co. 6-quater: gli importi valgono per i ricorsi in primo e in secondo grado
            note.append("Tributario in appello: stessi importi del primo grado (art. 13 co. 6-quater)")
        elif tipo_procedimento in ("lavoro", "previdenza") and not reddito_oltre_soglia_lavoro:
            note.append("Lavoro/previdenza: esente anche in appello sotto la soglia di reddito (art. 9 co. 1-bis)")
        else:
            moltiplicatore = tabella["appello"]["moltiplicatore"]
    elif grado == "cassazione":
        if tipo_procedimento in ("lavoro", "previdenza"):
            if reddito_oltre_soglia_lavoro:
                # Art. 9 co. 1-bis: in Cassazione il contributo e' dovuto nella misura dell'art. 13 co. 1
                cu_base = _lookup_scaglione(tabella["civile"]["cognizione"], valore_causa)
                moltiplicatore = tabella["cassazione"]["moltiplicatore"]
                note.append("Lavoro/previdenza in Cassazione oltre soglia: importo pieno dell'art. 13 co. 1, raddoppiato ex co. 1-bis")
            else:
                note.append("Lavoro/previdenza: esente anche in Cassazione sotto la soglia di reddito (art. 9 co. 1-bis)")
        elif tipo_procedimento == "tributario":
            # Il co. 6-quater copre solo i gradi di merito: in Cassazione si applica la scala civile
            cu_base = _lookup_scaglione(tabella["civile"]["cognizione"], valore_causa)
            moltiplicatore = tabella["cassazione"]["moltiplicatore"]
            note.append("Tributario in Cassazione: scala civile dell'art. 13 co. 1, raddoppiata ex co. 1-bis (verificare)")
        else:
            moltiplicatore = tabella["cassazione"]["moltiplicatore"]

    importo = round(cu_base * moltiplicatore, 2)

    result = {
        "valore_causa": valore_causa,
        "tipo_procedimento": tipo_procedimento,
        "grado": grado,
        "cu_base": cu_base,
        "moltiplicatore": moltiplicatore,
        "importo_dovuto": importo,
        "riferimento_normativo": "DPR 115/2002, art. 13 — Testo Unico Spese di Giustizia",
    }
    if tipo_procedimento in ("lavoro", "previdenza"):
        result["reddito_oltre_soglia_lavoro"] = reddito_oltre_soglia_lavoro
        result["riferimento_normativo"] += "; art. 9 co. 1-bis (esenzione fino a tre volte la soglia dell'art. 76)"
    if note:
        result["note"] = note
    return result


# Diritti di copia su supporto cartaceo: allegati 6 e 7 al DPR 115/2002 come
# adeguati dal D.I. 25 giugno - 9 luglio 2021 (GU n. 184 del 3.8.2021, in vigore dal
# 18.8.2021) e aumentati del 50% dall'art. 4 co. 5 DL 193/2009 (conv. L. 24/2010) fino
# all'emanazione del regolamento ex art. 40. Colonne: (fino a pagine, importo).
# Oltre le 100 pagine: base + incremento per ogni ulteriore 100 pagine o frazione.
_COPIA_CARTACEA = {
    "semplice": {  # allegato 6, art. 267
        "fasce": [(4, 1.47), (10, 2.96), (20, 5.88), (50, 11.79), (100, 23.58)],
        "incremento_100": 9.83,
    },
    "autentica": {  # allegato 7, art. 268
        "fasce": [(4, 11.80), (10, 13.78), (20, 15.71), (50, 19.66), (100, 29.48)],
        "incremento_100": 11.80,
    },
}


def _diritto_copia_cartacea(n_pagine: int, tipo: str) -> float:
    """Importo base (senza urgenza) di allegato 6 o 7, maggiorato del 50% (art. 4 co. 5 DL 193/2009)."""
    t = _COPIA_CARTACEA[tipo]
    for limite, importo in t["fasce"]:
        if n_pagine <= limite:
            return importo
    ultimo = t["fasce"][-1][1]
    # ogni ulteriori 100 pagine o frazione di 100
    return round(ultimo + (-(-(n_pagine - 100) // 100)) * t["incremento_100"], 2)


@mcp.tool(tags={"calcolo", "giudiziario"})
def diritti_copia(
    n_pagine: int,
    tipo: str = "semplice",
    formato: str = "digitale",
    urgente: bool = False,
) -> dict:
    """Calcola i diritti di copia per atti giudiziari in formato cartaceo e digitale PCT.
    Vigenza: DPR 115/2002, artt. 267-270 e allegati 6-7 (importi adeguati dal D.I. 25 giugno - 9 luglio
    2021, GU n. 184 del 3.8.2021, e aumentati del 50% dall'art. 4 co. 5 DL 193/2009); art. 270 (urgenza
    entro due giorni: diritto triplicato); art. 269 co. 1-bis e art. 268 co. 1-bis (copie digitali estratte
    dal fascicolo informatico); allegato 8 come sostituito dalla L. 207/2024. Verificata al 2026-09-29.
    Precisione: INDICATIVO (cartaceo: fasce degli allegati 6 e 7 con urgenza x3, coincidenti con la tabella
        del D.I. 9 luglio 2021; digitale autentico: diritto di trasmissione telematica dell'allegato 8, da
        verificare sul testo vigente; gli importi sono adeguati ogni tre anni ex art. 274)

    Args:
        n_pagine: Numero di pagine dell'atto (intero positivo)
        tipo: Tipo di copia: 'semplice', 'autentica', 'esecutiva' (calcolata come autentica: art. 268)
        formato: Formato di rilascio: 'digitale' (PCT: gratuita la semplice estratta dal fascicolo informatico) o 'cartaceo'
        urgente: True per il rilascio entro due giorni: diritto triplicato (art. 270, solo cartaceo)
    """
    if formato not in ("digitale", "cartaceo"):
        return {"errore": "formato deve essere 'digitale' o 'cartaceo'"}
    if tipo not in ("semplice", "autentica", "esecutiva"):
        return {"errore": "tipo deve essere 'semplice', 'autentica' o 'esecutiva'"}
    if n_pagine <= 0:
        return {"errore": "n_pagine deve essere un intero positivo"}

    if formato == "digitale":
        if tipo == "semplice":
            # Art. 269 co. 1-bis DPR 115/2002: nessun diritto per la copia senza certificazione
            # estratta direttamente dal fascicolo informatico dai soggetti abilitati
            totale = 0.0
            nota = "Copia semplice digitale estratta dal fascicolo informatico: nessun diritto (art. 269 co. 1-bis DPR 115/2002)"
        else:
            # Digital authentic/executory copy issued by the registry: the tariff in force is NOT
            # established (the Annex 8 flat 8.00 euro is for the telematic transmission of files whose
            # pages cannot be counted; for a countable archive copy the ministerial table has bands
            # per page: 7.86/9.18/10.47/13.10/19.65 euro, D.I. 9.7.2021). No text read supports a civil
            # flat fee independent of the page count, so the tool refuses instead of guessing.
            return {
                "errore": (
                    f"Copia {tipo} digitale rilasciata dalla cancelleria: l'importo non e' calcolato. "
                    "Il diritto dipende dall'allegato 8 e dalla tabella del D.I. 9 luglio 2021 per le copie "
                    "estratte da archivio informatico, e non e' stato verificato sul testo vigente. "
                    "La copia attestata dal difensore non paga alcun diritto (art. 268 co. 1-bis DPR 115/2002)."
                ),
                "n_pagine": n_pagine,
                "tipo": tipo,
                "formato": formato,
                "riferimento_normativo": "DPR 115/2002, artt. 268-269, allegato 8",
            }
        if urgente:
            nota += ". L'urgenza (art. 270) riguarda solo il supporto cartaceo e non e' applicata"

        return {
            "n_pagine": n_pagine,
            "tipo": tipo,
            "formato": formato,
            "totale": round(totale, 2),
            "nota": nota,
            "riferimento_normativo": "DPR 115/2002, artt. 268-269, allegato 8 (L. 207/2024)",
        }

    # Cartaceo: allegati 6 (semplice) e 7 (autentica; l'esecutiva segue la tabella dell'autentica)
    chiave = "semplice" if tipo == "semplice" else "autentica"
    base = _diritto_copia_cartacea(n_pagine, chiave)
    # Art. 270: rilascio entro due giorni, diritto triplicato (l'importo base va arrotondato prima)
    totale = round(base * 3, 2) if urgente else base
    maggiorazione_urgenza = round(totale - base, 2)

    result = {
        "n_pagine": n_pagine,
        "tipo": tipo,
        "formato": formato,
        "subtotale": base,
        "urgente": urgente,
        "totale": totale,
        "riferimento_normativo": (
            "DPR 115/2002, artt. 267-268 e 270, allegati 6-7 (D.I. 9 luglio 2021; +50% art. 4 co. 5 DL 193/2009)"
        ),
    }
    if urgente:
        result["maggiorazione_urgenza"] = maggiorazione_urgenza
    return result


#: Art. 545 co. 7 c.p.c.: impignorabile il doppio dell'assegno sociale, con questo minimo. L'assegno
#: sociale dell'anno sta in data/inps_pensioni.json; il chiamante puo' passare il proprio valore.
_MINIMO_IMPIGNORABILE_PENSIONI = 1000.0


@mcp.tool(tags={"calcolo", "credito", "giudiziario"})
@sourced("inps_pensioni", alternativa="assegno_sociale_mensile")
def pignoramento_stipendio(
    stipendio_netto_mensile: float,
    tipo_credito: str = "ordinario",
    pensione: bool = False,
    assegno_sociale_mensile: float | None = None,
) -> dict:
    """Calcola le quote pignorabili dello stipendio o della pensione ex art. 545 c.p.c.
    Vigenza: art. 545 c.p.c. (co. 3-5 per stipendi; co. 7 per le pensioni nel testo dell'art.
    21-bis DL 115/2022 conv. L. 142/2022: impignorabile il doppio dell'assegno sociale con un
    minimo di 1.000 euro; co. 8 per le somme accreditate su conto); art. 72-ter DPR 602/1973 per
    i crediti fiscali dell'agente della riscossione.
    Precisione: ESATTO per le quote di legge (1/5 ordinario, fino a 1/3 alimentare, scaglioni
    fiscali); INDICATIVO per le pensioni, perché il minimo impignorabile dipende dall'assegno
    sociale dell'anno (in tabella: 2026, circolare INPS 153/2025; 2027, circolare INPS 134/2026); se quello dell'anno manca il calcolo è rifiutato.

    Args:
        stipendio_netto_mensile: Stipendio o pensione netta mensile in euro (€)
        tipo_credito: Tipo di credito per cui si procede: 'ordinario' (1/5),
                      'alimentare' (fino a 1/3 — misura fissata dal giudice),
                      'fiscale' (scaglioni dell'agente della riscossione: 1/10, 1/7, 1/5),
                      'concorso_crediti' (fino a 1/2 in caso di concorso)
        pensione: True se la somma è una pensione: la quota si calcola solo sulla parte che
                  eccede il minimo impignorabile (doppio dell'assegno sociale, minimo 1.000 euro)
        assegno_sociale_mensile: Importo mensile dell'assegno sociale dell'anno corrente (facoltativo;
                  default quello in tabella)
    """
    if stipendio_netto_mensile < 0:
        return {"errore": "stipendio_netto_mensile non può essere negativo"}
    if assegno_sociale_mensile is not None and assegno_sociale_mensile <= 0:
        return {"errore": "assegno_sociale_mensile deve essere positivo"}

    if assegno_sociale_mensile is not None:
        anno_assegno, minimo_vitale = None, assegno_sociale_mensile
    else:
        anno_assegno, voce = _data.voce_annuale(
            _data.load("inps_pensioni"), _data.anno_di_calcolo(None), "assegno_sociale_mensile"
        )
        minimo_vitale = voce["assegno_sociale_mensile"]
        if not pensione or stipendio_netto_mensile <= _MINIMO_IMPIGNORABILE_PENSIONI:
            # The quota on a salary does not depend on the assegno sociale; a pension within the
            # statutory minimum is exempt whatever that amount is.
            _data.tabella_non_usata()
    impignorabile_pensioni = max(2 * minimo_vitale, _MINIMO_IMPIGNORABILE_PENSIONI)
    # Calcolo in Decimal: la base e' portata ai centesimi, cosi' 15,05 * 1/10 = 1,505 non
    # dipende dall'errore binario (15,0499...) e si arrotonda per eccesso a 1,51.
    lordo_d = Decimal(str(stipendio_netto_mensile))
    # Art. 545 co. 7: la quota si applica alla sola parte eccedente il minimo impignorabile
    base_d = lordo_d
    if pensione:
        base_d = max(lordo_d - Decimal(str(impignorabile_pensioni)), Decimal(0))
    base = float(base_d)

    if tipo_credito == "ordinario":
        quota = 1 / 5
        descrizione = "1/5 dello stipendio netto (art. 545 co. 4 c.p.c.)"
    elif tipo_credito == "alimentare":
        quota = 1 / 3
        descrizione = "Fino a 1/3 dello stipendio netto (art. 545 co. 3 c.p.c.) — misura fissata dal giudice"
    elif tipo_credito == "fiscale":
        # Scaglioni art. 72-ter DPR 602/1973 (introdotto dal DL 16/2012, conv. L. 44/2012)
        if stipendio_netto_mensile <= 2500:
            quota = 1 / 10
            descrizione = "1/10 — stipendio netto ≤ €2.500 (art. 72-ter DPR 602/73)"
        elif stipendio_netto_mensile <= 5000:
            quota = 1 / 7
            descrizione = "1/7 — stipendio netto €2.500-5.000 (art. 72-ter DPR 602/73)"
        else:
            quota = 1 / 5
            descrizione = "1/5 — stipendio netto > €5.000 (art. 72-ter DPR 602/73)"
    elif tipo_credito == "concorso_crediti":
        quota = 1 / 2
        descrizione = "Fino a 1/2 in caso di concorso di crediti (art. 545 co. 5 c.p.c.)"
    else:
        return {"errore": f"tipo_credito non riconosciuto: {tipo_credito}"}

    quota_frac = Fraction(quota).limit_denominator(100)
    pignorabile_d = (base_d * quota_frac.numerator / quota_frac.denominator).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    pignorabile = float(pignorabile_d)
    non_pignorabile = float(lordo_d - pignorabile_d)

    result = {
        "stipendio_netto_mensile": stipendio_netto_mensile,
        "pensione": pensione,
        "tipo_credito": tipo_credito,
        "quota_pignorabile": round(quota, 4),
        "base_di_calcolo": round(base, 2),
        "importo_pignorabile": pignorabile,
        "importo_non_pignorabile": non_pignorabile,
        "assegno_sociale_mensile": minimo_vitale,
        "minimo_impignorabile_pensioni": round(impignorabile_pensioni, 2),
        "nota_pensioni": (
            f"Per le pensioni è impignorabile la parte fino al doppio dell'assegno sociale, con un "
            f"minimo di 1.000 euro (€{numero_it(impignorabile_pensioni)} con l'assegno sociale indicato); la "
            f"quota si applica solo all'eccedenza (art. 545 co. 7 c.p.c.). Assegno sociale: "
            + (f"anno {anno_assegno}." if anno_assegno else "indicato dal chiamante.")
        ),
        "nota_conto_corrente": (
            "Somme accreditate su conto prima del pignoramento: pignorabili solo oltre il triplo "
            "dell'assegno sociale (art. 545 co. 8 c.p.c.)"
        ),
        "descrizione": descrizione,
        "riferimento_normativo": "Art. 545 c.p.c. (co. 7 nel testo dell'art. 21-bis DL 115/2022 conv. L. 142/2022); art. 72-ter DPR 602/1973",
    }
    if anno_assegno and (pensione or anno_assegno != _clock.rome_day_unrecorded().year):
        result["avvertenza"] = (
            f"Minimo impignorabile calcolato sull'assegno sociale {anno_assegno}: "
            "per un altro anno passare `assegno_sociale_mensile` dalla circolare INPS."
        )
    return result


def _eur_it(x: float) -> str:
    """Importo in formato italiano (1.234,56): le virgole all'inglese sono ambigue in una lettera."""
    return numero_it(x)


#: Ultimo giorno delle transazioni cui si applica la maggiorazione di 7 punti (art. 5 D.Lgs.
#: 231/2002 nel testo anteriore al D.Lgs. 192/2012; art. 3 co. 1 D.Lgs. 192/2012).
_FINE_REGIME_7_PUNTI = date(2012, 12, 31)
#: Il D.Lgs. 231/2002 non si applica ai contratti conclusi prima dell'8 agosto 2002 (art. 11 co. 1).
_INIZIO_D_LGS_231 = date(2002, 8, 8)


@mcp.tool(tags={"redazione", "credito", "giudiziario"})
@sourced("tassi_mora", "tassi_legali")
def sollecito_pagamento(
    creditore: str,
    debitore: str,
    importo: float,
    data_scadenza: str,
    data_sollecito: str,
    tasso_mora: float | None = None,
    data_contratto: str | None = None,
    rapporto: str | None = None,
) -> dict:
    """Genera bozza di lettera di sollecito pagamento con calcolo degli interessi di mora.
    Chiedere sempre se il debitore è un consumatore: in quel caso passare rapporto='non_commerciale'.
    Vigenza: D.Lgs. 231/2002 art. 5 (tasso BCE + 8 pp per le transazioni concluse dal 01/01/2013,
    + 7 pp per quelle concluse tra l'08/08/2002 e il 31/12/2012: art. 3 D.Lgs. 192/2012;
    tasso semestrale, verificato al 2026-09-29); per tasso convenzionale indicare manualmente
    tasso_mora. Divisore: giorni dell'anno solare di ciascun periodo (365/366), senza norma che
    imponga il 365.
    Precisione: ESATTO per gli interessi (calcolo pro rata sul periodo di ritardo) fino
    all'ultimo semestre in tabella; oltre, il tool rifiuta (tasso non ancora pubblicato).

    Args:
        creditore: Nome o ragione sociale del creditore
        debitore: Nome o ragione sociale del debitore
        importo: Importo del credito in euro (€)
        data_scadenza: Data di scadenza originale del pagamento (YYYY-MM-DD)
        data_sollecito: Data odierna o di emissione del sollecito (YYYY-MM-DD)
        tasso_mora: Tasso di mora annuo personalizzato in percentuale (es. 8.5);
                    se None usa il tasso D.Lgs. 231/2002 (BCE + 8 pp) aggiornato
        data_contratto: Data di conclusione della transazione commerciale (YYYY-MM-DD,
                    facoltativa). Fino al 31/12/2012 la maggiorazione e' di 7 punti; se omessa
                    si assume 7 punti solo quando la scadenza e' anteriore al 2013.
        rapporto: 'commerciale' (tra imprese o professionisti, o con una pubblica amministrazione) oppure
                    'non_commerciale' (debitore consumatore, credito tra privati, prestito, risarcimento): saggio
                    legale dell'art. 1284 c.c. e nessun importo forfettario. Se omesso la lettera usa il tasso
                    commerciale e porta un avviso da togliere dopo la verifica
    """
    if rapporto not in (None, "commerciale", "non_commerciale"):
        return {"errore": "rapporto deve essere 'commerciale' o 'non_commerciale'"}
    if rapporto == "non_commerciale" and data_contratto is not None:
        return {"errore": "data_contratto serve solo per il tasso del D.Lgs. 231/2002: toglierla con rapporto='non_commerciale'"}
    dt_scadenza = _parse_date(data_scadenza)
    dt_sollecito = _parse_date(data_sollecito)
    giorni_ritardo = (dt_sollecito - dt_scadenza).days

    if giorni_ritardo <= 0:
        return {"errore": "La data del sollecito deve essere successiva alla scadenza"}

    # Calcolo interessi mora, un rigo per anno solare (tasso convenzionale) o per semestre
    righe: list[dict] = []
    if tasso_mora is not None:
        current = dt_scadenza + timedelta(days=1)
        while current <= dt_sollecito:
            fine = min(date(current.year, 12, 31), dt_sollecito)
            gg = (fine - current).days + 1
            div = _days_in_year(current.year)
            righe.append({"dal": current, "al": fine, "giorni": gg, "tasso": tasso_mora,
                          "divisore": div, "interessi": importo * (tasso_mora / 100) * gg / div})
            current = fine + timedelta(days=1)
        tasso_applicato = tasso_mora
        base_giuridica_tasso = f"Tasso convenzionale {tasso_mora}%"
        punti = None
    elif rapporto == "non_commerciale":
        righe = _righe_saggio_legale(importo, dt_scadenza, dt_sollecito)
        if not righe:
            return {"errore": "Saggio legale non disponibile per l'intero periodo: indicare tasso_mora"}
        tasso_applicato = righe[0]["tasso"]
        base_giuridica_tasso = "Saggio legale art. 1284 co. 1 c.c., fissato per anno"
        punti = None
    else:
        # Punti di maggiorazione sul tasso BCE: 7 per le transazioni concluse entro il 31/12/2012
        if data_contratto is not None:
            dt_contratto = _parse_date(data_contratto)
            if dt_contratto < _INIZIO_D_LGS_231:
                return {"errore": "D.Lgs. 231/2002 non applicabile ai contratti conclusi prima dell'08/08/2002 (art. 11 co. 1); indicare manualmente tasso_mora"}
            punti = 7 if dt_contratto <= _FINE_REGIME_7_PUNTI else 8
        else:
            punti = 7 if dt_scadenza <= _FINE_REGIME_7_PUNTI else 8
        # Reject periods not covered by the rate table (no fallback rate applicable): the
        # first day of mora is scadenza + 1, and the rate for a semester not yet published
        # (art. 5 co. 2: BCE at 1 January / 1 July) cannot be guessed.
        primo_dal = _parse_date(_TASSI_MORA[0]["dal"])
        ultimo_al = _parse_date(_TASSI_MORA[-1]["al"])
        if dt_scadenza + timedelta(days=1) < primo_dal:
            return {
                "errore": f"Tasso di mora D.Lgs. 231/2002 non disponibile per scadenze anteriori al {primo_dal.strftime('%d/%m/%Y')}; indicare manualmente tasso_mora"
            }
        if dt_sollecito > ultimo_al:
            return {
                "errore": (
                    f"Tasso di mora D.Lgs. 231/2002 non ancora disponibile oltre il {ultimo_al.strftime('%d/%m/%Y')} "
                    "(il tasso del semestre e' il BCE al 1 gennaio o al 1 luglio, art. 5 co. 2): "
                    "indicare una data_sollecito entro la tabella oppure tasso_mora"
                )
            }
        # Split by mora rate periods like interessi_mora()
        current = dt_scadenza + timedelta(days=1)
        while current <= dt_sollecito:
            info_mora = _get_tasso_mora(current)
            periodo_end = min(_parse_date(info_mora["al"]), dt_sollecito)
            gg = (periodo_end - current).days + 1
            tasso_periodo = round(info_mora["bce"] + punti, 2)
            div = _days_in_year(current.year)
            righe.append({"dal": current, "al": periodo_end, "giorni": gg, "tasso": tasso_periodo,
                          "divisore": div, "interessi": importo * (tasso_periodo / 100) * gg / div})
            current = periodo_end + timedelta(days=1)
        primo = _get_tasso_mora(dt_scadenza + timedelta(days=1))
        tasso_applicato = righe[0]["tasso"]
        base_giuridica_tasso = f"D.Lgs. 231/2002 — tasso BCE variabile per semestre (tasso iniziale {primo['bce']}% + {punti} pp = {tasso_applicato}%)"

    interessi = round(sum(r["interessi"] for r in righe), 2)
    totale_dovuto = round(importo + interessi, 2)

    dettaglio = "\n".join(
        f"  dal {r['dal'].strftime('%d/%m/%Y')} al {r['al'].strftime('%d/%m/%Y')}: {r['giorni']} gg al {r['tasso']}%"
        for r in righe
    )
    # An agreed rate does not take the lump sum away: art. 6 ties it to the late payment, not to the rate.
    dal_2013 = (_parse_date(data_contratto) if data_contratto else dt_scadenza) > _FINE_REGIME_7_PUNTI
    forfettario = (
        "\nSpetta inoltre il rimborso dei costi di recupero, con un importo forfettario di Euro 40,00 "
        "(art. 6 D.Lgs. 231/2002), salva la prova del maggior danno."
        if punti == 8 or (tasso_mora is not None and rapporto == "commerciale" and dal_2013) else ""
    )
    # The 40 euro lump sum of art. 6 co. 2 D.Lgs. 231/2002 was introduced by D.Lgs. 192/2012 and only
    # applies to transactions concluded from 1/1/2013 (punti == 8); it is left out for the 7-point regime.

    avviso = (
        "[DA VERIFICARE PRIMA DELL'INVIO, POI TOGLIERE: tasso del D.Lgs. 231/2002, valido solo tra imprese o "
        "professionisti o con una pubblica amministrazione. Se il debitore è un consumatore, o il credito nasce tra "
        "privati, rifare la lettera con rapporto='non_commerciale'.]\n\n"
        if tasso_mora is None and rapporto is None else ""
    )
    testo = f"""{avviso}Egr. {debitore},

con la presente siamo a ricordarVi che alla data odierna risulta ancora insoluto il pagamento di Euro {_eur_it(importo)}, scaduto in data {dt_scadenza.strftime('%d/%m/%Y')}.

Ad oggi il ritardo ammonta a {giorni_ritardo} giorni.

Vi invitiamo pertanto a provvedere al pagamento dell'importo complessivo di Euro {_eur_it(totale_dovuto)}, così composto:
- Capitale: Euro {_eur_it(importo)}
- Interessi {"al saggio legale (art. 1284 c.c.)" if tasso_mora is None and rapporto == "non_commerciale" else "di mora"} ({giorni_ritardo} gg): Euro {_eur_it(interessi)}
{dettaglio}{forfettario}

La presente vale come messa in mora, ad ogni effetto di legge (art. 1219 c.c.).

Il pagamento dovrà pervenire entro e non oltre 15 giorni dal ricevimento della presente.

In difetto, ci vedremo costretti ad adire le vie legali per il recupero del credito, con aggravio di spese a Vostro carico.

Distinti saluti,
{creditore}"""

    calcoli = {
        "importo_originale": importo,
        "data_scadenza": data_scadenza,
        "data_sollecito": data_sollecito,
        "giorni_ritardo": giorni_ritardo,
        "tasso_mora_pct": tasso_applicato,
        "interessi_mora": interessi,
        "totale_dovuto": totale_dovuto,
        "base_giuridica": base_giuridica_tasso,
        "periodi": [
            {"dal": r["dal"].isoformat(), "al": r["al"].isoformat(), "giorni": r["giorni"],
             "tasso_pct": r["tasso"], "divisore": r["divisore"]}
            for r in righe
        ],
    }
    if punti is not None:
        calcoli["maggiorazione_punti"] = punti
    risposta = {"testo_lettera": testo, "calcoli": calcoli}
    avvertenza = _avvertenza_mora(tasso_mora, rapporto)
    if data_contratto is None and forfettario:
        avvertenza.append(
            "I 40 euro spettano solo per i contratti conclusi dal 1° gennaio 2013 (art. 3 D.Lgs. 192/2012): la data del "
            "contratto non è indicata e lo strumento la presume. Se è anteriore, rifare la lettera con data_contratto."
        )
    if tasso_mora is not None and rapporto is None and dal_2013:
        avvertenza.append(
            "Tra imprese o professionisti, o con una pubblica amministrazione, spettano anche 40 euro forfettari (art. 6 "
            "D.Lgs. 231/2002), che questa lettera non chiede: per includerli rifarla con rapporto='commerciale'."
        )
    if avvertenza:
        risposta["da_verificare_prima_dell_invio"] = avvertenza
    return risposta


def _righe_saggio_legale(importo: float, scadenza: date, sollecito: date) -> list[dict]:
    """One row per rate period and calendar year at the legal rate (365-day year, as interessi_legali); [] if uncovered."""
    righe, corrente = [], scadenza + timedelta(days=1)
    while corrente <= sollecito:
        voce = next((t for t in _TASSI_LEGALI if _parse_date(t["dal"]) <= corrente <= _parse_date(t["al"])), None)
        if voce is None:
            return []
        fine = min(_parse_date(voce["al"]), date(corrente.year, 12, 31), sollecito)
        giorni = (fine - corrente).days + 1
        righe.append({"dal": corrente, "al": fine, "giorni": giorni, "tasso": voce["tasso"], "divisore": 365,
                      "interessi": importo * (voce["tasso"] / 100) * giorni / 365})
        corrente = fine + timedelta(days=1)
    return righe


def _avvertenza_mora(tasso_mora: float | None, rapporto: str | None) -> list[str]:
    """The nature of the parties decides the rate, and the caller was not asked for it."""
    if tasso_mora is not None:
        return [
            f"Il tasso del {numero_it(tasso_mora)}% deve risultare da un patto scritto se supera il saggio legale "
            "(art. 1284 co. 3 c.c.) e non deve superare la soglia di usura del trimestre (art. 1815 co. 2 c.c.; "
            "verifica_usura): lo strumento non lo controlla."
        ]
    if rapporto == "non_commerciale":
        return [
            "Saggio legale dell'art. 1284 co. 1 c.c.: un tasso più alto spetta solo se pattuito per iscritto (co. 3) e va "
            "indicato in tasso_mora. Gli interessi sono contati dal giorno dopo la scadenza: vale per i crediti liquidi ed "
            "esigibili (art. 1282 co. 1 c.c.). Per fitti e pigioni, salvo patto contrario, decorrono dalla costituzione in mora "
            "(art. 1282 co. 2 c.c.), che è automatica alla scadenza se il canone va pagato al domicilio del creditore (art. "
            "1219 co. 2 n. 3 c.c.); altrimenti rifare il conto dalla richiesta scritta."
        ]
    if rapporto == "commerciale":
        return []
    return [
        "Il tasso BCE più maggiorazione e i 40 euro forfettari spettano solo nelle transazioni commerciali, cioè tra "
        "imprese o professionisti o con una pubblica amministrazione (artt. 1, 2 e 6 D.Lgs. 231/2002). Se il debitore "
        "è un consumatore, o il credito nasce tra privati, da un prestito o da un risarcimento, prima della causa "
        "spetta solo il saggio legale dell'art. 1284 co. 1 c.c. (interessi_legali), salvo un tasso pattuito per "
        "iscritto: in quel caso NON inviare questa lettera, rifarla con rapporto='non_commerciale' o con tasso_mora."
    ]


@mcp.tool(tags={"redazione", "credito", "giudiziario"})
@sourced("contributo_unificato")
def decreto_ingiuntivo(
    creditore: str,
    debitore: str,
    importo: float,
    tipo_credito: str = "ordinario",
    provvisoria_esecuzione: bool = False,
    reddito_oltre_soglia_lavoro: bool = False,
) -> dict:
    """Genera bozza di ricorso per decreto ingiuntivo con calcolo della competenza per valore e CU.
    Vigenza: artt. 633-656 c.p.c.; art. 7 c.p.c. nel testo del D.Lgs. 149/2022 (giudice di pace fino
    a €10.000 dal 28/02/2023; l'innalzamento a €30.000 del D.Lgs. 116/2017 è stato più volte
    differito e non è in vigore); art. 413 c.p.c. per i crediti di lavoro (sempre tribunale);
    DPR 115/2002 (CU monitorio, metà ex art. 13 co. 3; art. 9 co. 1-bis per i crediti di lavoro: CU dovuto solo se
    il reddito supera tre volte la soglia dell'art. 76; dichiarazione di valore ex art. 14 co. 2); artt. 636 e 637
    co. 3 c.p.c. per la parcella con parere dell'Ordine. Verificata al 2026-09-29. Interessi: artt. 1282 e 1284
    co. 4 c.c.; artt. 2, 4, 5 e 6 D.Lgs. 231/2002; art. 63 disp. att. c.c.; artt. 5, 33, 55 e 103 R.D. 1669/1933;
    art. 429 co. 3 c.p.c. e art. 150 disp. att. c.p.c.; art. 642 co. 2 c.p.c. riletti il 2026-11-26.
    Precisione: INDICATIVO per la bozza (richiede completamento con dati specifici del caso).
    Chaining: → contributo_unificato() per calcolare le spese di giustizia → modello_notula(tipo_procedimento=
        'decreto_ingiuntivo') per il compenso del monitorio sulla sua tabella, fase unica (non parcella_avvocato_civile).
        Credito commerciale: genera_modello_atto('decreto_ingiuntivo_fatture') e interessi_mora per ciascuna fattura

    Args:
        creditore: Nome o ragione sociale del creditore
        debitore: Nome o ragione sociale del debitore
        importo: Importo del credito in euro (€)
        tipo_credito: Natura del credito: 'ordinario', 'commerciale' (corrispettivo di una transazione commerciale
                      tra imprese ovvero tra imprese e pubbliche amministrazioni, D.Lgs. 231/2002: interessi moratori
                      dal giorno successivo alla scadenza, senza costituzione in mora, e importo forfettario di 40
                      euro per fattura), 'professionale' (parcella vidimata; interessi come 'commerciale' se il
                      cliente è un'impresa o una PA, altrimenti come 'ordinario': la bozza dà le due ipotesi),
                      'condominiale' (delibera assembleare), 'cambiale' (interessi e spese dell'art. 55 legge
                      cambiaria), 'retribuzioni' (crediti di lavoro: competenza del tribunale in funzione di giudice
                      del lavoro; interessi legali e rivalutazione, art. 429 co. 3 c.p.c.)
        provvisoria_esecuzione: True per richiedere la clausola ex art. 642 c.p.c.
        reddito_oltre_soglia_lavoro: solo per 'retribuzioni' (art. 9 co. 1-bis DPR 115/2002): True se il reddito
                      imponibile del ricorrente supera tre volte la soglia dell'art. 76; altrimenti CU non dovuto
    """
    tipi_credito = ("ordinario", "commerciale", "professionale", "condominiale", "cambiale", "retribuzioni")
    if tipo_credito not in tipi_credito:
        return {"errore": f"tipo_credito non riconosciuto: {tipo_credito!r}. Valori ammessi: {', '.join(tipi_credito)}"}
    # Giudice competente: crediti di lavoro sempre al tribunale (art. 413 c.p.c.); per gli altri
    # per valore (art. 7 co. 1 c.p.c. post-Cartabia: giudice di pace fino a €10.000)
    if tipo_credito == "retribuzioni":
        giudice = "Tribunale — Sezione Lavoro"
    elif importo <= 10000:
        giudice = "Giudice di Pace"
    else:
        giudice = "Tribunale"

    # CU monitorio; labour credits: due only above three times the art. 76 threshold (art. 9 co. 1-bis DPR 115/2002)
    if tipo_credito == "retribuzioni":
        cu = _calcola_cu_base(importo, "lavoro", reddito_oltre_soglia=reddito_oltre_soglia_lavoro)
        nota_cu = (
            "Crediti di lavoro: contributo unificato dovuto solo se il reddito supera tre volte la soglia "
            "dell'art. 76 (art. 9 co. 1-bis DPR 115/2002); altrimenti 0"
        )
    else:
        cu = _calcola_cu_base(importo, "monitorio")
        nota_cu = "Scaglione ridotto alla meta' per il procedimento monitorio (art. 13 co. 3 DPR 115/2002)"

    # Motivi provvisoria esecuzione
    motivi_pe = []
    if provvisoria_esecuzione:
        if tipo_credito == "professionale":
            motivi_pe.append(
                "credito fondato su parcella con parere di congruita' dell'Ordine (art. 636 c.p.c.): la parcella non rientra "
                "tra i titoli del primo comma dell'art. 642, la clausola si chiede per pericolo di grave pregiudizio nel ritardo o per "
                "documentazione sottoscritta dal debitore (art. 642 co. 2 c.p.c.)"
            )
        elif tipo_credito == "condominiale":
            motivi_pe.append("credito fondato su delibera assembleare di approvazione spese (art. 63 disp. att. c.c.)")
        elif tipo_credito == "cambiale":
            motivi_pe.append("credito fondato su cambiale (art. 642 co. 1 c.p.c.)")
        else:  # ordinario, commerciale, retribuzioni
            # Art. 642 co. 2 c.p.c.: two alternative grounds; the lawyer keeps the one that applies
            motivi_pe.append("vi è pericolo di grave pregiudizio nel ritardo (art. 642 co. 2 c.p.c.) [illustrare]")
            motivi_pe.append(
                "il ricorrente produce documentazione sottoscritta dal debitore, comprovante il diritto fatto valere "
                "(art. 642 co. 2 c.p.c.) [indicare il documento]"
            )

    # Interest clause by kind of credit
    avvertenze: list[str] = []
    separatore_spese = ", "  # before «oltre spese e competenze»; a newline after a list of alternatives
    # Art. 4 co. 1 D.Lgs. 231/2002: late-payment interest runs from the day after the due date, with no
    # formal demand; art. 5 co. 1: at the rate of the "interessi legali di mora"; art. 6 co. 2: a 40 euro
    # lump sum, also with no formal demand, due for each late payment (CJEU C-78/22, operative part)
    clausola_commerciale = (
        "oltre interessi moratori nella misura degli interessi legali di mora (art. 5 D.Lgs. 231/2002), "
        "dal giorno successivo alla scadenza del termine per il pagamento di ciascuna fattura "
        "[indicare le scadenze] al saldo, senza che sia necessaria la costituzione in mora "
        "(art. 4 co. 1 D.Lgs. 231/2002), e l'importo forfettario di Euro 40,00 per ciascuna fattura "
        "non pagata alla scadenza [indicare il totale], a titolo di risarcimento per i costi di recupero "
        "(art. 6 co. 2 D.Lgs. 231/2002)"
    )
    avvertenze_231 = [
        "Importo forfettario: spetta senza che sia necessaria la costituzione in mora; è fatta salva la prova "
        "del maggior danno, che può comprendere i costi di assistenza per il recupero del credito (art. 6 "
        "co. 2 D.Lgs. 231/2002). Se uno stesso contratto prevede pagamenti periodici, l'importo è dovuto per "
        "ciascun ritardo di pagamento (Corte di giustizia UE, 4 maggio 2023, C-78/22)",
        "Tasso concordato: nelle transazioni commerciali tra imprese le parti possono concordare un tasso di "
        "interesse diverso, nei limiti dell'art. 7 (art. 5 co. 1 D.Lgs. 231/2002); se è stato concordato, "
        "nella clausola sostituisce gli interessi legali di mora [indicare il tasso e la clausola del "
        "contratto]. La facoltà non riguarda le transazioni con una pubblica amministrazione; interessi_mora "
        "calcola solo gli interessi legali di mora",
        "Transazioni anteriori al 2013: il testo vigente del D.Lgs. 231/2002, importo forfettario compreso, "
        "si applica alle transazioni commerciali concluse dal 1° gennaio 2013 (art. 3 co. 1 D.Lgs. 192/2012); "
        "per le anteriori interessi_mora applica la maggiorazione di sette punti (contratto_ante_2013) e "
        "l'importo forfettario va tolto dalla clausola",
    ]
    # Art. 1284 co. 4 c.c.: from the claim, the rate of the late-payment law, if the parties did not fix
    # the rate (version B, chosen by the owner for the ordinary credit, LI-101)
    saggio_dalla_domanda = (
        "al saggio previsto dalla legislazione speciale relativa ai ritardi di pagamento nelle transazioni "
        "commerciali (art. 1284 co. 4 c.c.)"
    )
    # Art. 1282 co. 1 c.c.: a liquid and due money credit bears interest by operation of law, with no
    # formal demand
    clausola_ordinaria = (
        "oltre interessi al saggio legale dal [data in cui il credito è divenuto liquido ed esigibile] "
        f"alla domanda (art. 1282 c.c.) e, dalla domanda al saldo, {saggio_dalla_domanda}"
    )
    nota_1284_co_4 = "il saggio dell'art. 1284 co. 4 c.c. vale se le parti non hanno determinato la misura degli interessi"
    if tipo_credito == "commerciale":
        clausola_interessi = clausola_commerciale
        riferimenti_interessi = "; artt. 4, 5 e 6 D.Lgs. 231/2002 (interessi moratori e importo forfettario)"
        avvertenze.append(
            "Credito commerciale: il modello decreto_ingiuntivo_fatture (genera_modello_atto) aggiunge l'elenco "
            "delle fatture; gli interessi di mora di ciascuna fattura si calcolano con interessi_mora "
            "(data_inizio = scadenza della fattura)"
        )
        avvertenze.extend(avvertenze_231)
    elif tipo_credito == "ordinario":
        clausola_interessi = clausola_ordinaria
        riferimenti_interessi = "; artt. 1282 e 1284 co. 4 c.c. (interessi)"
        avvertenze.append(
            "Interessi: i crediti liquidi ed esigibili di somme di danaro producono interessi di pieno diritto, "
            "salvo che la legge o il titolo stabiliscano diversamente (art. 1282 co. 1 c.c.); i crediti per fitti "
            "e pigioni, salvo patto contrario, solo dalla costituzione in mora (art. 1282 co. 2 c.c.). Il saggio "
            "dell'art. 1284 co. 4 c.c. vale se le parti non hanno determinato la misura degli interessi"
        )
    elif tipo_credito == "professionale":
        # Art. 2 co. 1 lett. a and c D.Lgs. 231/2002: a professional is an "imprenditore", so the fee owed by a
        # business or a public administration is the price of a commercial transaction; any other client
        # owes interest under art. 1282 c.c. The tool does not know the client: the draft gives both
        clausola_interessi = (
            "[mantenere l'ipotesi che ricorre]\n- (a) se il cliente è un'impresa o una pubblica amministrazione: "
            f"{clausola_commerciale},\n- (b) altrimenti: {clausola_ordinaria},"
        )
        separatore_spese = "\n"
        riferimenti_interessi = (
            "; artt. 2, 4, 5 e 6 D.Lgs. 231/2002 (cliente impresa o pubblica amministrazione); "
            "artt. 1282 e 1284 co. 4 c.c. (altro cliente)"
        )
        avvertenze.append(
            "Credito professionale: la prestazione resa a un'impresa o a una pubblica amministrazione è una "
            "transazione commerciale, perché è imprenditore anche chi esercita una libera professione (art. 2 "
            "co. 1 lett. a e c D.Lgs. 231/2002): ipotesi (a); salvo i commi 3-5, il periodo di pagamento non può "
            "superare trenta giorni dal ricevimento della fattura o di una richiesta di pagamento di contenuto "
            "equivalente (art. 4 co. 2 lett. a). Verso un altro cliente, ipotesi (b): gli interessi decorrono "
            "dal giorno in cui il credito è divenuto liquido ed esigibile (art. 1282 co. 1 c.c.), da verificare "
            "quando il compenso non era pattuito e va determinato con la parcella e il parere della competente "
            f"associazione professionale (art. 636 c.p.c.); {nota_1284_co_4}"
        )
        avvertenze.extend(avvertenze_231)
    elif tipo_credito == "condominiale":
        # Art. 63 co. 1 disp. att. c.c.: contributions owed under the apportionment approved by the meeting;
        # once due they are liquid and bear interest by operation of law (art. 1282 co. 1 c.c.)
        clausola_interessi = (
            "oltre interessi al saggio legale dalla scadenza di ciascuna rata dei contributi dovuti in base allo "
            "stato di ripartizione approvato dall'assemblea [indicare delibere e scadenze] alla domanda "
            f"(art. 1282 c.c.) e, dalla domanda al saldo, {saggio_dalla_domanda}"
        )
        riferimenti_interessi = "; art. 63 disp. att. c.c. e artt. 1282 e 1284 co. 4 c.c. (interessi)"
        avvertenze.append(
            "Contributi condominiali: l'amministratore li riscuote in base allo stato di ripartizione approvato "
            "dall'assemblea (art. 63 co. 1 disp. att. c.c.); liquidi ed esigibili alla scadenza di ciascuna rata, "
            "producono interessi di pieno diritto (art. 1282 co. 1 c.c.). Se il regolamento di condominio prevede "
            f"interessi di mora, indicarne la misura in luogo del saggio legale; {nota_1284_co_4}"
        )
    elif tipo_credito == "cambiale":
        # Art. 55 nn. 2-3 R.D. 1669/1933 (legge cambiaria), claimed also in the direct action against the
        # acceptor (art. 33 co. 2) and the maker of a promissory note (art. 103): interest from maturity at
        # the rate stated in the bill under art. 5 or, failing that, at the legal rate; protest and other costs.
        # The clause covers the usual bill with no stated rate (legal rate until the claim, then art. 1284 co. 4);
        # a stated rate replaces both, as the warning says
        clausola_interessi = (
            "oltre interessi al tasso legale dalla scadenza del titolo [indicare] alla domanda (art. 55 n. 2 "
            f"R.D. 1669/1933) e, dalla domanda al saldo, {saggio_dalla_domanda}, e le spese per il protesto, per "
            "gli avvisi dati e le altre spese (art. 55 n. 3 R.D. 1669/1933)"
        )
        riferimenti_interessi = "; artt. 5, 33, 55 e 103 R.D. 1669/1933 e art. 1284 co. 4 c.c. (interessi e spese)"
        avvertenze.append(
            "Cambiale: con l'azione diretta contro l'accettante (art. 33 co. 2 R.D. 1669/1933), o l'emittente del "
            "vaglia cambiario (art. 103), e con quella di regresso si chiedono gli interessi dalla scadenza nella "
            "misura indicata nel titolo a norma dell'art. 5 o, in mancanza, al tasso legale, e le spese per il "
            "protesto, per gli avvisi dati e le altre spese (art. 55). Il tasso d'interesse va indicato nella "
            "cambiale, e la promessa d'interessi vale solo nella cambiale pagabile a vista o a certo tempo vista "
            "(art. 5). Se il titolo indica il tasso, la clausola chiede gli interessi in quella misura dalla "
            "scadenza al saldo, senza il saggio dell'art. 1284 co. 4 c.c., che vale se le parti non hanno "
            "determinato la misura degli interessi"
        )
    else:  # retribuzioni
        # Art. 429 co. 3 c.p.c.: for labour credits, legal interest and the greater loss from the fall in value
        # of the credit, from the day the right accrued; art. 150 disp. att. c.p.c.: the ISTAT index. For public
        # employees interest and revaluation do not add up (art. 16 co. 6 L. 412/1991, extended by art. 22
        # co. 36 L. 724/1994; the words "e privati" struck down by Corte cost. n. 459/2000)
        clausola_interessi = (
            "oltre interessi nella misura legale e il maggior danno per la diminuzione di valore del credito "
            "(rivalutazione monetaria), dal giorno della maturazione di ciascun credito [indicare] al saldo "
            "(art. 429 co. 3 c.p.c.; art. 150 disp. att. c.p.c.)"
        )
        riferimenti_interessi = "; art. 429 co. 3 c.p.c. e art. 150 disp. att. c.p.c. (interessi e rivalutazione)"
        avvertenze.append(
            "Crediti di lavoro: il giudice determina, oltre gli interessi nella misura legale, il maggior danno "
            "subito dal lavoratore per la diminuzione di valore del suo credito, con decorrenza dal giorno della "
            "maturazione del diritto (art. 429 co. 3 c.p.c.; indice ISTAT dell'art. 150 disp. att. c.p.c.). Per i "
            "dipendenti pubblici, per gli emolumenti il cui diritto non era maturato entro il 23 dicembre 1994, "
            "l'importo dovuto a titolo di interesse è portato in detrazione dalle somme spettanti a ristoro del "
            "maggior danno (art. 16 co. 6 L. 412/1991, esteso dall'art. 22 co. 36 L. 724/1994; per i dipendenti "
            "privati la norma è stata dichiarata illegittima da Corte cost. n. 459/2000): adattare la clausola"
        )

    bozza = f"""RICORSO PER DECRETO INGIUNTIVO
(Artt. 633 e ss. c.p.c.)

ILL.MO SIG. {giudice.upper()} DI [SEDE]

RICORSO

Il/La sottoscritto/a Avv. [LEGALE], C.F. [...], con studio in [...], quale procuratore/trice di:

{creditore}, C.F./P.IVA [...], residente/con sede in [...] [se società, ente o condominio: in persona di ___, legale rappresentante / amministratore]

ESPONE

Che il/la ricorrente vanta un credito di Euro {_eur_it(importo)} nei confronti di:

{debitore}, C.F./P.IVA [...], residente/con sede in [...]

per le seguenti ragioni: [INDICARE i fatti e il titolo del credito: contratto, data, prestazione, scadenza], come risulta dalle prove scritte indicate in calce (artt. 125 e 638 c.p.c.).

Che il credito è certo, liquido ed esigibile, come risulta dalla prova scritta allegata.

CHIEDE

che l'Ill.mo {giudice} voglia emettere decreto con il quale si ingiunge a {debitore} di pagare la somma di Euro {_eur_it(importo)}, {clausola_interessi}{separatore_spese}oltre spese e competenze del procedimento.

Ai fini del contributo unificato si dichiara che il valore della controversia è di Euro {_eur_it(importo)} (art. 14 co. 2 DPR 115/2002) e che il contributo dovuto è di Euro {_eur_it(cu)}."""

    if provvisoria_esecuzione:
        scelta_pe = " [mantenere il motivo che ricorre]" if len(motivi_pe) > 1 else ""
        bozza += f"""

Si chiede altresì che il decreto sia munito di clausola di provvisoria esecuzione ex art. 642 c.p.c., in quanto{scelta_pe}:
- {(';' + chr(10) + '- ').join(motivi_pe)}"""

    bozza += """

Si allegano:
1. Procura alle liti
2. Documentazione comprovante il credito
3. [Ulteriori allegati]

[Luogo], [Data]
Avv. [LEGALE]"""

    return {
        "bozza_ricorso": bozza,
        "riepilogo": {
            "creditore": creditore,
            "debitore": debitore,
            "importo": importo,
            "tipo_credito": tipo_credito,
            "giudice_competente": giudice,
            "contributo_unificato": cu,
            "nota_contributo_unificato": nota_cu,
            "provvisoria_esecuzione": provvisoria_esecuzione,
            "motivi_pe": motivi_pe if provvisoria_esecuzione else None,
        },
        "avvertenze": avvertenze + [
            "Il ricorso espone le ragioni della domanda e indica le prove (artt. 125 e 638 c.p.c.): completare la parte tra "
            "parentesi quadre. Società, enti e condomìni stanno in giudizio con chi li rappresenta (art. 75 c.p.c.).",
            "Mediazione: se la materia è tra quelle obbligatorie (es. condominio, locazione, contratti bancari), in caso di "
            "opposizione l'onere di avviarla è di chi ha chiesto il decreto; se non è esperita il giudice dichiara "
            "improcedibile la domanda e REVOCA il decreto (artt. 5 co. 1 e 5-bis D.Lgs. 28/2010).",
        ],
        "termini": {
            "opposizione": (
                "nel termine fissato nel decreto, dalla notifica: di regola 40 giorni, riducibile fino a 10 o "
                "aumentabile a 60 per giusti motivi; 50 giorni, riducibili fino a 20, se l'ingiunto risiede in "
                "altro Stato UE; 60 giorni, tra 30 e 120, in altri Stati — art. 641 c.p.c.; dopo la scadenza solo "
                "nei casi dell'art. 650 c.p.c."
            ),
            "notifica_decreto": "entro 60 giorni dalla pronuncia (90 se all'estero), altrimenti il decreto perde efficacia — art. 644 c.p.c.",
        },
        "riferimento_normativo": (
            "Artt. 633-656 c.p.c.; art. 7 c.p.c. (competenza per valore); art. 413 c.p.c. (crediti di lavoro); "
            "artt. 636 e 637 co. 3 c.p.c. (parcella, foro del Consiglio dell'Ordine); artt. 9, 13 e 14 DPR 115/2002"
            + riferimenti_interessi
        ),
    }


@mcp.tool(tags={"calcolo", "giudiziario"})
def calcolo_hash(testo: str) -> dict:
    """Calcola l'impronta hash SHA-256 di un testo per il deposito telematico PCT.
    Vigenza: DM 44/2011 — Specifiche tecniche PCT (algoritmo SHA-256 obbligatorio).
    Precisione: ESATTO (hash deterministico su testo UTF-8).

    Args:
        testo: Testo o contenuto del documento di cui calcolare l'impronta digitale
    """
    digest = hashlib.sha256(testo.encode("utf-8")).hexdigest()

    return {
        "algoritmo": "SHA-256",
        "hash": digest,
        "lunghezza_input": len(testo),
        "nota": "Impronta digitale conforme alle specifiche tecniche PCT (DM 44/2011)",
    }


@mcp.tool(tags={"calcolo", "giudiziario"})
@transitoria(DPR_131_1986)
def tassazione_atti(
    tipo_atto: str,
    valore: float,
    prima_casa: bool = False,
    contenuto: str = "",
    valore_causa: float | None = None,
    credito_soggetto_iva: bool = False,
    mediazione: bool = False,
    decreto_sostitutivo: bool = False,
) -> dict:
    """Calcola l'imposta di registro dovuta su atti giudiziari, secondo il contenuto dell'atto.
    Vigenza: DPR 131/1986, Tariffa parte I art. 8 lett. a-g con Note I e II, art. 11, artt. 40 e 41 co. 2
    (fino al 31/12/2026; dal 1/1/2027 testo unico D.Lgs. 123/2025, artt. 41, 44, 45 co. 2 e 191 co. 2 e allegato 1,
    Tariffa parte I, artt. 1, 8 e 12: stesse aliquote e misure, letto il 2026-12-22); misura fissa 200 euro (art. 26 co. 2 DL 104/2013);
    art. 10 D.Lgs. 23/2011 (art. 1 Tariffa: 9%, 2% prima casa, minimo 1.000 euro);
    art. 46 co. 1 L. 374/1991 (cause fino a 1.033,00 euro: solo contributo unificato, circ. AdE 30/E/2022);
    art. 17 co. 2 D.Lgs. 28/2010 (accordo di mediazione esente fino a 100.000 euro);
    art. 9 co. 9 L. 488/1999 (verbali di conciliazione fino a 51.645,69 euro esenti; dal 1/1/2027 nota IV all'art. 8, 51.646).
    Precisione: INDICATIVO (imposte ipotecaria e catastale escluse; la misura applicata dall'ufficio a ordinanze
        di assegnazione e a condanne solo in parte soggette a IVA dipende dalla prassi; nessun arrotondamento
        all'euro per gli atti giudiziari dal 1/1/2025, art. 41 co. 1 come modificato dal D.Lgs. 139/2024)

    Args:
        tipo_atto: 'sentenza_condanna', 'decreto_ingiuntivo', 'verbale_conciliazione' oppure 'ordinanza'.
                   Conta il contenuto (art. 8 Tariffa I), non la forma: vedi il parametro contenuto
        valore: Valore dell'atto o importo oggetto del provvedimento in euro (>= 0)
        prima_casa: True se l'atto trasferisce una prima casa (2%, minimo 1.000 euro); implica contenuto='trasferimento'
        contenuto: 'condanna' (3%, lett. b), 'accertamento' (1%, lett. c), 'trasferimento' (aliquota dell'atto
                   corrispondente, lett. a: 9% o 2% prima casa, minimo 1.000 euro), 'nessuno' (misura fissa,
                   lett. d-g). Se vuoto: condanna con valore > 0, nessuno con valore 0
        valore_causa: Valore della causa ai fini dell'art. 46 L. 374/1991 (esente se <= 1.033,00 euro);
                      se omesso coincide con valore
        credito_soggetto_iva: True se la condanna riguarda corrispettivi soggetti a IVA (Nota II art. 8 e art. 40
                              DPR 131/1986: misura fissa)
        mediazione: True per il verbale o l'accordo di conciliazione in mediazione (art. 17 co. 2 D.Lgs. 28/2010:
                    esente fino a 100.000 euro, imposta sulla sola parte eccedente)
        decreto_sostitutivo: True per il decreto ingiuntivo emesso in sostituzione ex art. 644 c.p.c.
                             (Nota I art. 8 Tariffa I: misura fissa)
    """
    imposta_fissa = 200.0
    tipi = ("sentenza_condanna", "decreto_ingiuntivo", "verbale_conciliazione", "ordinanza")
    if tipo_atto not in tipi:
        return {"errore": f"tipo_atto non riconosciuto: {tipo_atto}. Valori ammessi: {', '.join(tipi)}"}
    if valore < 0 or (valore_causa is not None and valore_causa < 0):
        return {"errore": "valore non puo' essere negativo: la base imponibile e' un importo >= 0"}
    if contenuto not in ("", "condanna", "accertamento", "trasferimento", "nessuno"):
        return {"errore": "contenuto non riconosciuto. Valori ammessi: condanna, accertamento, trasferimento, nessuno"}

    if not contenuto:
        if prima_casa:
            contenuto = "trasferimento"
        elif valore > 0:
            contenuto = "condanna"
        else:
            contenuto = "nessuno"
    if prima_casa and contenuto != "trasferimento":
        return {"errore": "prima_casa vale solo per contenuto='trasferimento'"}

    def _risultato(imposta: float, aliquota: float, descrizione: str) -> dict:
        return {
            "tipo_atto": tipo_atto,
            "valore": valore,
            "prima_casa": prima_casa,
            "contenuto": contenuto,
            "aliquota_pct": round(aliquota * 100, 2) if aliquota else 0,
            "imposta_registro": imposta,
            "descrizione": descrizione,
            "riferimento_normativo": DPR_131_1986.norma(
                "DPR 131/1986, Tariffa parte I art. 8 (Note I e II), art. 41 co. 2; art. 26 co. 2 DL 104/2013; "
                "art. 10 D.Lgs. 23/2011; art. 46 L. 374/1991; art. 17 D.Lgs. 28/2010; art. 9 co. 9 L. 488/1999",
                "D.Lgs. 123/2025, allegato 1, Tariffa parte I artt. 1, 8 (Note I, II e IV) e 12; artt. 44, 45 co. 2 "
                "e 191 co. 2; art. 46 L. 374/1991",
            ),
            "avvertenze": "Imposte ipotecaria e catastale escluse.",
        }

    # art. 46 co. 1 L. 374/1991: causes up to 1.033,00 euro pay only the contributo unificato
    if (valore_causa if valore_causa is not None else valore) <= 1033.0 and not mediazione and valore > 0:
        return _risultato(0.0, 0, "Esente: causa di valore non superiore a 1.033,00 euro (art. 46 L. 374/1991)")

    base = valore
    if mediazione:
        base = max(valore - 100000.0, 0.0)
        if base == 0:
            return _risultato(0.0, 0, "Esente: accordo di mediazione fino a 100.000 euro (" + DPR_131_1986.norma(
                "art. 17 co. 2 D.Lgs. 28/2010", "art. 191 co. 2 D.Lgs. 123/2025") + ")")
    elif tipo_atto == "verbale_conciliazione":
        # A threshold on the value, not an allowance: above it the whole amount is taxed.
        soglia = 51_645.69 if DPR_131_1986.applicabile(_clock.today()) else 51_646.0
        if 0 < valore <= soglia:
            return _risultato(0.0, 0, f"Esente: verbale di conciliazione fino a {numero_it(soglia)} euro (" + DPR_131_1986.norma(
                "art. 9 co. 9 L. 488/1999", "nota IV art. 8 Tariffa I, D.Lgs. 123/2025") + ")")

    if decreto_sostitutivo and tipo_atto == "decreto_ingiuntivo":
        return _risultato(imposta_fissa, 0, "Misura fissa: decreto ingiuntivo in sostituzione ex art. 644 c.p.c. (Nota I art. 8)")
    if contenuto == "nessuno":
        return _risultato(imposta_fissa, 0, "Misura fissa: atto senza condanna, accertamento o trasferimento (art. 8 lett. d Tariffa I)")
    if contenuto == "condanna":
        if credito_soggetto_iva:
            return _risultato(imposta_fissa, 0, "Misura fissa: condanna per corrispettivi soggetti a IVA (Nota II art. 8, " + DPR_131_1986.norma("art. 40 DPR 131/1986", "art. 44 D.Lgs. 123/2025") + ")")
        aliquota, minimo = 0.03, imposta_fissa
        descrizione = "Imposta proporzionale 3% su condanna al pagamento (art. 8 lett. b Tariffa I)"
    elif contenuto == "accertamento":
        aliquota, minimo = 0.01, imposta_fissa
        descrizione = "Imposta proporzionale 1% su accertamento di rapporti (art. 8 lett. c Tariffa I)"
    elif prima_casa:
        aliquota, minimo = 0.02, 1000.0
        descrizione = "Imposta 2% su trasferimento prima casa, minimo 1.000 euro (art. 8 lett. a Tariffa I; " + DPR_131_1986.norma("art. 10 D.Lgs. 23/2011", "art. 1 Tariffa I") + ")"
    else:
        aliquota, minimo = 0.09, 1000.0
        descrizione = "Imposta 9% su trasferimento, minimo 1.000 euro (art. 8 lett. a Tariffa I; " + DPR_131_1986.norma("art. 10 D.Lgs. 23/2011", "art. 1 Tariffa I") + ")"
    imposta = max(round(base * aliquota, 2), minimo)
    return _risultato(imposta, aliquota, descrizione)




# ---------------------------------------------------------------------------
# 18 nuovi tool — Calcolatori e generatori documenti
# ---------------------------------------------------------------------------


# DM MEF 27 dicembre 2011 (GU n. 50 del 29.2.2012, in vigore dal 1.3.2012), allegato 1:
# diritto forfetizzato di copia semplice su carta per fascia di pagine; allegato 2 (art. 2 co. 2):
# diritto aggiuntivo di 9 euro per ogni documento con certificazione di conformita'.
_COPIA_TRIBUTARIO_FASCE = [(4, 1.50), (10, 3.00), (20, 6.00), (50, 12.00), (100, 25.00)]
_COPIA_TRIBUTARIO_OLTRE_100 = 15.00  # per ogni ulteriori 100 pagine o frazione
_COPIA_TRIBUTARIO_CONFORMITA = 9.00


@mcp.tool(tags={"calcolo", "giudiziario"})
def copie_processo_tributario(
    n_pagine: int,
    tipo: str = "semplice",
    urgente: bool = False,
) -> dict:
    """Calcola i diritti di copia su carta specifici per il processo tributario.
    Vigenza: DM MEF 27 dicembre 2011 (GU n. 50 del 29.2.2012, in vigore dal 1.3.2012), adottato ex artt. 40 e 196
    DPR 115/2002: allegato 1 (copia semplice, importo forfetizzato per fascia di pagine) e art. 2 co. 2
    (+9,00 euro per ogni copia con certificazione di conformita'). Il decreto non prevede maggiorazioni
    per urgenza. Verificata al 2026-09-29.
    Precisione: INDICATIVO (importi delle fasce fino a 100 pagine riscontrati su piu' fonti e sul calcolatore
        MEF; l'incremento oltre 100 pagine e' letto da fonti secondarie; copie elettroniche non gestite)

    Args:
        n_pagine: Numero di pagine dell'atto (intero positivo)
        tipo: Tipo di copia: 'semplice' o 'autentica' (con certificazione di conformita', +9,00 euro)
        urgente: Accettato per compatibilita': il DM 27/12/2011 non prevede alcuna maggiorazione
    """
    if n_pagine <= 0:
        return {"errore": "n_pagine deve essere un intero positivo"}
    if tipo not in ("semplice", "autentica"):
        return {"errore": "tipo deve essere 'semplice' o 'autentica'", "valori_ammessi": ["semplice", "autentica"]}

    subtotale = None
    for limite, importo in _COPIA_TRIBUTARIO_FASCE:
        if n_pagine <= limite:
            subtotale = importo
            break
    if subtotale is None:
        # oltre 100 pagine: 25,00 + 15,00 per ogni ulteriori 100 pagine o frazione
        blocchi = -(-(n_pagine - 100) // 100)
        subtotale = _COPIA_TRIBUTARIO_FASCE[-1][1] + blocchi * _COPIA_TRIBUTARIO_OLTRE_100
    conformita = _COPIA_TRIBUTARIO_CONFORMITA if tipo == "autentica" else 0.0
    totale = round(subtotale + conformita, 2)

    result = {
        "n_pagine": n_pagine,
        "tipo": tipo,
        "subtotale": round(subtotale, 2),
        "urgente": urgente,
        "totale": totale,
        "riferimento_normativo": "DM MEF 27 dicembre 2011 (GU n. 50 del 29.2.2012), allegato 1 e art. 2",
    }
    if tipo == "autentica":
        result["diritto_conformita"] = conformita
    if urgente:
        result["note"] = "Il DM 27/12/2011 non prevede maggiorazione per urgenza: nessun importo aggiunto"
    return result


@mcp.tool(tags={"redazione", "giudiziario"})
@sourced("codici_ruolo", "contributo_unificato")
def note_iscrizione_ruolo(
    tipo_procedimento: str,
    valore_causa: float | None = None,
    reddito_oltre_soglia_lavoro: bool = False,
    convalida_sfratto: bool = False,
) -> dict:
    """Genera note per l'iscrizione a ruolo con codici oggetto suggeriti e CU calcolato.
    Vigenza: DPR 115/2002 (CU: art. 13 co. 1-3, art. 9 co. 1-bis); provvedimenti DGSIA per codici
    oggetto iscrizione a ruolo. Verificata al 2026-09-29.
    Precisione: INDICATIVO per i codici oggetto (suggeriti in base alla materia; verificare
    sempre il codice esatto nel software di deposito telematico PCT).

    Args:
        tipo_procedimento: Tipo di rito: 'cognizione_ordinaria', 'lavoro', 'locazione',
                           'condominio', 'esecuzione_mobiliare', 'esecuzione_immobiliare',
                           'monitorio', 'volontaria_giurisdizione'
        valore_causa: Valore della causa in euro (€) — necessario per calcolare il CU
                      (per la convalida di sfratto: canoni non corrisposti, o canone annuo per la finita locazione)
        reddito_oltre_soglia_lavoro: Solo 'lavoro': True se la parte ha reddito superiore a tre volte la
                      soglia dell'art. 76 (art. 9 co. 1-bis): il CU e' dovuto, dimezzato (art. 13 co. 3);
                      altrimenti il processo e' esente
        convalida_sfratto: Solo 'locazione': True per la convalida di sfratto (artt. 657-669 c.p.c.,
                      libro IV titolo I): CU dimezzato (art. 13 co. 3). Per la causa locatizia ordinaria e' falso
    """
    mapping_cu = {
        "cognizione_ordinaria": "cognizione",
        "lavoro": "lavoro",
        "locazione": "cognizione",
        "condominio": "cognizione",
        "esecuzione_mobiliare": "esecuzione_mobiliare",
        "esecuzione_immobiliare": "esecuzione_immobiliare",
        "monitorio": "monitorio",
        "volontaria_giurisdizione": "volontaria_giurisdizione",
    }
    # Current names of the same rites. Any other value is refused: it used to be read as an
    # ordinary case, and the full contributo was given for proceedings that pay half or nothing.
    alias = {"cognizione": "cognizione_ordinaria", "ordinaria": "cognizione_ordinaria",
             "decreto_ingiuntivo": "monitorio"}
    tipo_dato = tipo_procedimento.strip().lower().replace(" ", "_")
    if tipo_dato in ("sfratto", "convalida_sfratto", "sfratto_morosita"):
        tipo_procedimento, convalida_sfratto = "locazione", True
    else:
        tipo_procedimento = alias.get(tipo_dato, tipo_dato)
    if tipo_procedimento not in mapping_cu:
        return {
            "errore": f"tipo_procedimento non riconosciuto: {tipo_dato!r}. Per gli altri riti usare contributo_unificato",
            "valori_ammessi": list(mapping_cu),
        }

    mapping_materia = {
        "cognizione_ordinaria": "contratto",
        "lavoro": "lavoro",
        "locazione": "locazione",
        "condominio": "condominio",
        "monitorio": "contratto",
    }

    cu_tipo = mapping_cu[tipo_procedimento]
    # Convalida di sfratto: processo speciale del libro IV, titolo I, c.p.c. -> contributo ridotto
    # alla meta' (art. 13 co. 3 DPR 115/2002); la scala dimezzata e' quella del monitorio
    if tipo_procedimento == "locazione" and convalida_sfratto:
        cu_tipo = "monitorio"
    cu_value_based = cu_tipo in ("cognizione", "monitorio", "esecuzione_mobiliare", "lavoro") and not (
        cu_tipo == "lavoro" and not reddito_oltre_soglia_lavoro
    )

    materia = mapping_materia.get(tipo_procedimento)
    codici_suggeriti = []
    if materia:
        codici_suggeriti = [c for c in _CODICI_RUOLO if c["materia"] == materia]

    if valore_causa is None and cu_value_based:
        return {
            "tipo_procedimento": tipo_procedimento,
            "valore_causa": valore_causa,
            "contributo_unificato": None,
            "codici_oggetto_suggeriti": codici_suggeriti,
            "note": f"Iscrivere a ruolo come '{tipo_procedimento}'. valore_causa richiesto per il calcolo del CU. "
                    "Attenzione: se nell'atto manca la dichiarazione di valore il processo si presume del valore più "
                    "alto (art. 13 co. 6 DPR 115/2002) e il contributo è quello dell'ultimo scaglione.",
            "riferimento_normativo": "DPR 115/2002 — Provvedimenti DGSIA per codici oggetto",
        }

    cu_importo = _calcola_cu_base(
        valore_causa or 0, cu_tipo, reddito_oltre_soglia=reddito_oltre_soglia_lavoro
    )
    nota_cu = f"Iscrivere a ruolo come '{tipo_procedimento}'. CU calcolato: EUR {numero_it(cu_importo)}."
    if tipo_procedimento == "lavoro" and not reddito_oltre_soglia_lavoro:
        nota_cu += (" Esente (art. 9 co. 1-bis): il CU e' dovuto solo dalla parte con reddito superiore a tre "
                    "volte la soglia dell'art. 76; in tal caso passare reddito_oltre_soglia_lavoro=True.")
    if tipo_procedimento == "locazione" and not convalida_sfratto:
        nota_cu += (" CU a scala piena (causa locatizia ordinaria); per la convalida di sfratto il CU e' "
                    "dimezzato (art. 13 co. 3): passare convalida_sfratto=True.")

    return {
        "tipo_procedimento": tipo_procedimento,
        "valore_causa": valore_causa,
        "contributo_unificato": cu_importo,
        "codici_oggetto_suggeriti": codici_suggeriti,
        "note": nota_cu,
        "riferimento_normativo": "DPR 115/2002 — Provvedimenti DGSIA per codici oggetto",
    }


def _fold_accenti(testo: str) -> str:
    """Lowercase, strip accents and apostrophes used as accents (\"responsabilita'\")."""
    nfd = unicodedata.normalize("NFD", testo.lower().strip())
    senza = "".join(ch for ch in nfd if not unicodedata.combining(ch))
    return senza.replace("'", "").replace("’", "")


@mcp.tool(tags={"calcolo", "giudiziario"})
@sourced("codici_ruolo")
def codici_iscrizione_ruolo(materia: str) -> dict:
    """Ricerca il codice oggetto per l'iscrizione a ruolo di cause civili.
    Vigenza: provvedimenti DGSIA — Codici oggetto iscrizione a ruolo (tabella aggiornata).
    Precisione: INDICATIVO (ricerca per keyword nella materia e descrizione).

    Args:
        materia: Keyword di ricerca per la materia della causa, es. 'contratto', 'locazione',
                 'responsabilita', 'famiglia', 'lavoro', 'condominio', 'successione',
                 'societario', 'proprieta', 'possesso', 'consumatore', 'bancario'
    """
    # Accent-insensitive match, like the ministerial search page: 'responsabilita',
    # 'responsabilità' and "responsabilita'" give the same result
    keyword = _fold_accenti(materia)
    risultati = [
        c for c in _CODICI_RUOLO
        if keyword in _fold_accenti(c["materia"]) or keyword in _fold_accenti(c["descrizione"])
    ]

    return {
        "ricerca": materia,
        "risultati": risultati,
        "totale": len(risultati),
        "riferimento_normativo": "Provvedimenti DGSIA — Codici oggetto iscrizione a ruolo",
    }


@mcp.tool(tags={"redazione", "giudiziario"})
def fascicolo_di_parte(
    avvocato: str,
    parte: str,
    controparte: str,
    tribunale: str,
    rg_numero: str | None = None,
) -> dict:
    """Genera bozza di frontespizio per il fascicolo di parte.
    Vigenza: art. 165 c.p.c. — Costituzione dell'attore; specifiche PCT DM 44/2011.

    Args:
        avvocato: Nome dell'avvocato difensore
        parte: Nome della parte assistita (attrice/ricorrente)
        controparte: Nome della controparte (convenuta/resistente)
        tribunale: Denominazione completa del tribunale competente
        rg_numero: Numero di Ruolo Generale, es. "1234/2025" (se già assegnato, altrimenti omettere)
    """
    rg_line = f"R.G. n. {rg_numero}" if rg_numero else "R.G. n. ___/____"

    testo = f"""{tribunale.upper()}

FASCICOLO DI PARTE

{rg_line}

{parte.upper()}
([parte attrice / ricorrente / convenuta / resistente: indicare])

rappresentata e difesa dall'Avv. {avvocato}

CONTRO

{controparte.upper()}
([ruolo processuale della controparte: indicare])

OGGETTO: _______________________________________________

GIUDICE: _______________________________________________

UDIENZA: _______________________________________________

INDICE DOCUMENTI:
1. Procura alle liti
2. [Atto introduttivo / comparsa di risposta]
3. _______________________________________________
"""

    return {
        "testo": testo,
        "tipo_atto": "fascicolo_di_parte",
        "riferimento_normativo": "Artt. 165 (attore), 166 (convenuto) e 319 (giudice di pace) c.p.c. — Costituzione delle parti",
    }


@mcp.tool(tags={"redazione", "giudiziario"})
def procura_alle_liti(
    parte: str,
    avvocato: str,
    cf_avvocato: str,
    foro: str,
    oggetto_causa: str,
    tipo: str = "generale",
) -> dict:
    """Genera bozza di procura alle liti ex art. 83 c.p.c.
    Vigenza: artt. 83 e 84 c.p.c. (testo vigente al 2026-09-29). La clausola antiriciclaggio rinvia
    agli artt. 17 ss. D.Lgs. 231/2007 (come sostituiti dal D.Lgs. 90/2017; l'art. 4 e' abrogato), solo
    per le prestazioni dell'art. 3 co. 4 lett. c). Clausola privacy: basi giuridiche art. 6 par. 1
    lett. b) e art. 9 par. 2 lett. f) GDPR, non il consenso.

    Args:
        parte: Nome della parte che conferisce la procura
        avvocato: Nome e cognome dell'avvocato incaricato
        cf_avvocato: Codice fiscale dell'avvocato
        foro: Foro di appartenenza dell'avvocato (es. "Milano", "Roma")
        oggetto_causa: Descrizione sintetica dell'oggetto della causa
        tipo: Tipo di procura: 'generale' (ogni stato e grado), 'speciale' (solo questo giudizio),
              'appello' (solo per il giudizio di appello avverso sentenza specifica)
    """
    if tipo not in ("generale", "speciale", "appello"):
        return {
            "errore": "tipo deve essere 'generale', 'speciale' o 'appello'. La procura per il ricorso per cassazione non è "
                      "generata: deve essere speciale (art. 365 c.p.c.).",
        }
    if tipo == "speciale":
        intestazione = "PROCURA SPECIALE ALLE LITI"
        clausola_tipo = "con ogni più ampio potere per il presente giudizio, ivi compreso il potere di conciliare, transigere, incassare, rinunciare agli atti e accettare la rinuncia, chiamare in causa terzi, proporre domande riconvenzionali, escluso il ricorso per cassazione, che richiede una nuova procura speciale successiva alla sentenza impugnata (art. 365 c.p.c.)"
    elif tipo == "appello":
        intestazione = "PROCURA SPECIALE ALLE LITI PER L'APPELLO"
        clausola_tipo = "con ogni più ampio potere per il giudizio di appello avverso la sentenza n. ___ del ___, ivi compreso il potere di conciliare, transigere, incassare, rinunciare agli atti e accettare la rinuncia, escluso il ricorso per cassazione, che richiede una nuova procura speciale successiva alla sentenza impugnata (art. 365 c.p.c.)"
    else:
        # A lawyer may certify the signature only of a special power of attorney (art. 83 co. 3): this one is
        # special for the proceeding named, and says that it covers every grade (co. 4) except the Cassazione.
        intestazione = "PROCURA ALLE LITI\n(speciale per il giudizio indicato, estesa a ogni grado: art. 83 co. 3 e 4 c.p.c.)"
        clausola_tipo = "con ogni più ampio potere in ogni stato e grado del giudizio, escluso il ricorso per cassazione, che richiede una nuova procura speciale successiva alla sentenza impugnata (art. 365 c.p.c.), ivi compreso il potere di conciliare, transigere, incassare, rinunciare agli atti e accettare la rinuncia, chiamare in causa terzi, proporre domande riconvenzionali e impugnare"

    testo = f"""{intestazione}

Il/La sottoscritto/a {parte}, nato/a a ___ il ___, C.F. ___, residente in ___,
[SE LA PARTE È UNA SOCIETÀ O UN ENTE, in luogo dei dati anagrafici: con sede in ___, C.F./P.IVA ___, in persona del legale rappresentante ___ (nome, cognome e carica: art. 75 co. 3 c.p.c.)]

DELEGA

l'Avv. {avvocato}, C.F. {cf_avvocato}, del Foro di {foro}, con studio in ___, PEC: ___, a rappresentarlo/a e difenderlo/a nel giudizio avente ad oggetto: {oggetto_causa},

{clausola_tipo}.

Elegge domicilio presso lo studio del predetto difensore e, ai fini delle comunicazioni e notificazioni, all'indirizzo PEC dello stesso risultante da pubblici elenchi.

Dichiara di essere stato/a informato/a che, ove l'incarico comprenda prestazioni rientranti nell'art. 3 co. 4 lett. c) del D.Lgs. 231/2007 (operazioni finanziarie o immobiliari), il difensore è tenuto all'identificazione e all'adeguata verifica ai fini antiriciclaggio ai sensi degli artt. 17 ss. dello stesso decreto.

Prende atto che i dati personali sono trattati dal difensore per l'esecuzione dell'incarico professionale (art. 6 par. 1 lett. b Reg. UE 2016/679) e, per le categorie particolari di dati eventualmente coinvolte, per l'accertamento, l'esercizio o la difesa di un diritto in sede giudiziaria (art. 9 par. 2 lett. f Reg. UE 2016/679), senza necessità di consenso.

[SOLO SE CONSEGNATA: Dichiara di aver ricevuto l'informativa ai sensi dell'art. 13 del Reg. UE 2016/679.]

Luogo e data _______________

Firma _______________
({parte}[; se società o ente: nome, cognome e carica di chi firma])

È vera la firma apposta in mia presenza.
Avv. {avvocato}"""

    return {
        "testo": testo,
        "tipo_atto": "procura_alle_liti",
        "tipo_procura": tipo,
        "da_verificare": [
            "NON usare questa bozza per il ricorso per cassazione: serve una procura speciale, rilasciata dopo la "
            "sentenza e che la indichi, a un avvocato iscritto nell'albo speciale, a pena d'inammissibilità (art. 365 c.p.c.).",
            "L'avvocato può certificare la firma solo se la procura è in calce, a margine o congiunta a uno degli atti "
            "dell'art. 83 co. 3 c.p.c.; una procura generale vuole l'atto pubblico o la scrittura privata autenticata (co. 2).",
            "Al conferimento dell'incarico il cliente va informato per iscritto della possibilità della mediazione, in ogni "
            "controversia su diritti disponibili, e dei casi in cui è condizione di procedibilità: se l'informazione manca il "
            "contratto con l'avvocato è annullabile. Il documento, sottoscritto dal cliente, va allegato all'atto introduttivo "
            "(artt. 2 e 4 co. 3 D.Lgs. 28/2010).",
            "Se la parte è una società o un ente la firma è del legale rappresentante, con nome e carica: una firma "
            "senza nome rende incerta la procura (art. 75 co. 3 c.p.c.).",
        ],
        "riferimento_normativo": "Artt. 83 e 365 c.p.c. — Procura alle liti",
    }


@mcp.tool(tags={"redazione", "giudiziario"})
def attestazione_conformita(
    avvocato: str,
    tipo_documento: str,
    estremi_originale: str,
    modalita: str = "estratto",
) -> dict:
    """Genera bozza di attestazione di conformità per il deposito telematico PCT.
    Vigenza: artt. 196-octies, 196-novies, 196-decies e 196-undecies disp. att. c.p.c., introdotti
    dal D.Lgs. 149/2022 (Riforma Cartabia) in luogo degli artt. 16-bis co. 9-bis e 16-undecies
    DL 179/2012 conv. L. 221/2012, abrogati: le norme nuove valgono anche per i procedimenti pendenti
    (dal 1/1/2023 in tribunale, appello e Cassazione, dal 30/6/2023 altrove: art. 35 co. 2-3 D.Lgs. 149/2022); art. 196-novies
    per la copia informatica di atto analogico depositata, art. 196-decies per le copie trasmesse all'ufficiale
    giudiziario (non gestite); DM 44/2011 e specifiche tecniche DGSIA per le modalità. Verificata al 2026-09-29.
    Precisione: INDICATIVO (bozza da completare e firmare digitalmente).

    Args:
        avvocato: Nome e cognome dell'avvocato attestante
        tipo_documento: Descrizione del tipo di documento attestato (es. "verbale di causa")
        estremi_originale: Estremi identificativi dell'originale (es. "R.G. 1234/2024, pag. 1-3")
        modalita: Modalità di attestazione: 'estratto' (copia dal fascicolo informatico),
                  'copia_informatica' (copia da originale analogico), 'duplicato' (duplicato informatico)
    """
    if modalita == "copia_informatica":
        tipo_attestazione = "la copia informatica di documento analogico"
        norma_specifica = "art. 196-novies disp. att. c.p.c. (copia informatica di atto analogico depositata dal difensore)"
    elif modalita == "duplicato":
        tipo_attestazione = "il duplicato informatico"
        norma_specifica = "art. 196-octies disp. att. c.p.c. (duplicato informatico)"
    else:
        tipo_attestazione = "la copia informatica estratta dal fascicolo informatico"
        norma_specifica = "art. 196-octies disp. att. c.p.c. (copia estratta dal fascicolo informatico)"

    testo = f"""ATTESTAZIONE DI CONFORMITA'
(Artt. 196-octies, 196-novies e 196-undecies disp. att. c.p.c.)

Il sottoscritto Avv. {avvocato}, in qualità di difensore di parte nel procedimento indicato in atti,

ATTESTA

ai sensi dell'{norma_specifica}, che {tipo_attestazione} del seguente documento:

{tipo_documento}

Estremi: {estremi_originale}

è conforme all'originale {("analogico" if modalita == "copia_informatica" else "contenuto nel fascicolo informatico")}.

La presente attestazione è resa ai sensi dell'art. 196-undecies delle disposizioni di attuazione del codice di procedura civile (D.Lgs. 10 ottobre 2022, n. 149).

Luogo e data _______________

Avv. {avvocato}
(firmato digitalmente)"""

    return {
        "testo": testo,
        "tipo_atto": "attestazione_conformita",
        "modalita": modalita,
        "da_verificare": {
            "duplicato": ["Il duplicato informatico non ha bisogno di attestazione: ha lo stesso valore del documento da "
                          "cui è tratto, e l'art. 196-octies disp. att. chiede l'attestazione solo per le copie."],
            "copia_informatica": ["L'art. 196-novies riguarda gli atti processuali di parte e i provvedimenti del giudice "
                                  "formati su carta: per un documento qualsiasi (contratto, fattura) questa attestazione "
                                  "non è il fondamento della conformità."],
        }.get(modalita, []) + [
            "L'attestazione di una copia informatica sta nello stesso documento informatico della copia o, in "
            "alternativa, su un documento separato con le modalità delle specifiche tecniche (art. 196-undecies co. 2-3 "
            "disp. att. c.p.c.): questa bozza da sola, non collegata alla copia, non basta. Se la copia è destinata alla "
            "notifica, l'attestazione è inserita nella relazione di notificazione (co. 3)."
        ],
        "riferimento_normativo": "Artt. 196-octies, 196-novies e 196-undecies disp. att. c.p.c. (D.Lgs. 149/2022)",
    }


#: The notice of the defence in criminal proceedings is not a filing: said with every relata of that kind.
_AVVISO_DEPOSITO_PENALE = (
    "Questa relata riguarda la notifica a un destinatario, non il deposito in un ufficio giudiziario. "
    "Dove il deposito telematico è obbligatorio, l'impugnazione del difensore si deposita solo con le modalità "
    "dell'art. 111-bis c.p.p. e l'invio a mezzo PEC la rende inammissibile, salvo il malfunzionamento del sistema "
    "certificato o attestato ai sensi dell'art. 175-bis c.p.p., da documentare. Il deposito telematico è "
    "obbligatorio anche per riesame, appello e ricorso cautelari da presentare al tribunale ordinario (dal 1° aprile "
    "2026: art. 3 co. 1 lett. d e co. 3-ter D.M. 217/2023; per i ricorsi, Cass. pen. n. 29757/2026 e n. 44447/2026, "
    "misure personali, e n. 31244/2026, sequestri) e per il ricorso diretto da presentare al giudice per le indagini "
    "preliminari (art. 3 co. 1 lett. c). Dove non è ancora obbligatorio, la PEC "
    "resta consentita nei modi dell'art. 87-bis D.Lgs. 150/2022 (art. 3 co. 9 D.M. "
    "217/2023). Conta l'ufficio in cui l'atto va presentato: di regola la cancelleria del giudice che ha emesso il "
    "provvedimento (art. 582 co. 1 c.p.p.; ricorsi cautelari: artt. 311 co. 3 e 325 co. 3), ma per il riesame e "
    "l'appello cautelare quella del tribunale che decide (misure personali: artt. 309 co. 4 e 7 e 310 co. 2; "
    "sequestri: artt. 322-bis co. 1-bis e 2 e 324 co. 1 e 5). Le date dipendono dall'ufficio e dal procedimento: "
    "rileggere l'art. 3 D.M. 217/2023 nel testo vigente."
)


def _relata_penale(
    avvocato: str, destinatario: str, pec_destinatario: str, atto_notificato: str, data_fmt: str, data_invio: str,
    cf_avvocato: str, parte_assistita: str, cf_parte: str, elenco_pubblico: str, atto_analogico: bool,
    ufficio_giudiziario: str, sezione: str, numero_ruolo: str,
) -> dict:
    """The relata of art. 56-bis disp. att. c.p.p.: co. 2 lett. a)-f) in the text, co. 3 and 4 as they apply."""
    _ = "_______________"
    avvocato, destinatario, pec_destinatario, cf_avvocato, parte_assistita, cf_parte = (
        v.strip() for v in (avvocato, destinatario, pec_destinatario, cf_avvocato, parte_assistita, cf_parte)
    )
    elenco_pubblico, ufficio_giudiziario, sezione, numero_ruolo = (
        v.strip() for v in (elenco_pubblico, ufficio_giudiziario, sezione, numero_ruolo)
    )
    # What co. 2 requires and the call did not give: named, so that the draft is not taken as complete.
    da_completare = [
        voce for valore, voce in (
            (avvocato, "nome e cognome dell'avvocato notificante (lett. a)"),
            (parte_assistita, "parte che ha nominato l'avvocato o nel cui interesse è stato nominato (lett. b)"),
            (destinatario, "nome e cognome del destinatario (lett. c)"),
            (pec_destinatario, "domicilio digitale del destinatario (lett. d)"),
            (elenco_pubblico, "elenco da cui è estratto il domicilio digitale del destinatario (lett. e)"),
            (ufficio_giudiziario, "ufficio giudiziario (lett. f)"),
            (numero_ruolo, "numero del procedimento (lett. f)"),
        ) if not valore
    ]
    cf_avv = f", C.F. {cf_avvocato}" if cf_avvocato else ""
    cfp = f", C.F./P.IVA {cf_parte}" if cf_parte else ""
    sez = f", sezione {sezione}" if sezione else ""
    dichiarazioni = [
        "che la notificazione è stata eseguita da un domicilio digitale del sottoscritto risultante da pubblici "
        "elenchi (co. 1)",
        "che la presente relazione è redatta su documento informatico separato, sottoscritto con firma digitale o "
        "altra firma elettronica qualificata e allegato al messaggio (co. 2)",
    ]
    avvertenze = [_AVVISO_DEPOSITO_PENALE]
    if atto_analogico:
        dichiarazioni.append(
            "che l'atto notificato è copia informatica, estratta dal sottoscritto, di un atto redatto in forma di "
            "documento analogico, e il sottoscritto ne attesta la conformità all'originale ai sensi dell'art. 56-bis "
            "co. 3 disp. att. c.p.p. e dell'art. 196-undecies disp. att. c.p.c.; l'attestazione è apposta anche "
            "sulla copia"
        )
        avvertenze.append(
            "Atto analogico: l'attestazione di conformità va apposta anche sulla copia informatica prima dell'invio "
            "(art. 56-bis co. 3 disp. att. c.p.p.)."
        )
    else:
        avvertenze.append(
            "Se l'atto notificato è la scansione di un originale cartaceo occorre l'attestazione di conformità: "
            "ripetere con atto_analogico=True."
        )
    avvertenze.append(
        "Per documentare la notifica (art. 152 c.p.p.) il difensore deposita in cancelleria il duplicato o la copia "
        "informatica dell'atto inviato con l'attestazione di conformità all'originale, questa relazione e le ricevute "
        "di accettazione e di avvenuta consegna (art. 56-bis co. 4 disp. att. c.p.p.)."
    )
    avvertenze.append(
        "Se il destinatario è il pubblico ministero la notifica ha regole proprie (art. 153 c.p.p.): questa bozza non "
        "stabilisce se la PEC del difensore sia sufficiente."
    )
    avvertenze.append(
        "Nella relata va indicata anche l'eventuale sezione dell'ufficio giudiziario del procedimento (art. 56-bis "
        "co. 2 lett. f disp. att. c.p.p.)."
    )
    elenco_dichiarazioni = ";\n".join(f"{i}. {voce}" for i, voce in enumerate(dichiarazioni, 1))
    testo = f"""RELAZIONE DI NOTIFICAZIONE CON MODALITÀ TELEMATICHE ESEGUITA DAL DIFENSORE
(art. 152 c.p.p.; art. 56-bis disp. att. c.p.p.)

Ufficio giudiziario: {ufficio_giudiziario or _}{sez}
Procedimento n. {numero_ruolo or _}

Il sottoscritto Avv. {avvocato or _}{cf_avv}, difensore di {parte_assistita or _}{cfp},

CERTIFICA

di aver notificato in data {data_fmt}, a mezzo posta elettronica certificata, il seguente atto:

{atto_notificato}

al seguente destinatario:

{destinatario or _}
Domicilio digitale: {pec_destinatario or _}
Elenco pubblico da cui il domicilio digitale è stato estratto: {elenco_pubblico or _}

DICHIARA, ai sensi dell'art. 56-bis disp. att. c.p.p.,

{elenco_dichiarazioni}.

Luogo e data {_}

Avv. {avvocato or _}
(firmato digitalmente)"""
    return {
        "testo": testo,
        "tipo_atto": "relata_notifica_pec",
        "materia": "penale",
        "data_invio": data_invio,
        "destinatario": destinatario,
        "pec_destinatario": pec_destinatario,
        "da_completare": da_completare,
        "avvertenze": avvertenze,
        "riferimento_normativo": "Art. 152 c.p.p.; art. 56-bis disp. att. c.p.p. (D.Lgs. 271/1989)"
                                 + ("; art. 196-undecies disp. att. c.p.c." if atto_analogico else ""),
    }


_RE_ELENCO_PUBBLICO = re.compile(
    r"(?:ini-?\s?pec|re\.?g\.?ind\.?e|registro(?: generale)?(?: delle)? imprese|registro(?: delle)? (?:pp\.? ?aa\.?|"
    r"pubbliche amministrazioni)|i\.?p\.?a\.?|indice(?: delle)? (?:pp\.? ?aa\.?|pubbliche amministrazioni)|inad|anpr)",
    re.IGNORECASE,
)


@mcp.tool(tags={"redazione", "giudiziario"})
def relata_notifica_pec(
    avvocato: str,
    destinatario: str,
    pec_destinatario: str,
    atto_notificato: str,
    data_invio: str,
    cf_avvocato: str = "",
    parte_assistita: str = "",
    cf_parte: str = "",
    elenco_pubblico: str = "",
    atto_analogico: bool = False,
    ufficio_giudiziario: str = "",
    sezione: str = "",
    numero_ruolo: str = "",
    materia: str = "civile",
) -> dict:
    """Genera bozza di relata di notificazione a mezzo PEC: L. 53/1994 o, in un procedimento penale, art. 56-bis disp. att. c.p.p.
    La relata serve a notificare un atto, non a depositarlo in un ufficio giudiziario.
    Vigenza: art. 3-bis L. 53/1994 (commi 3, 5 e 6), art. 147 c.p.c. e art. 196-undecies disp. att.
    c.p.c. (D.Lgs. 149/2022), testo vigente al 2026-09-29; la notifica si perfeziona con la
    ricevuta di avvenuta consegna (RdAC). Il contenuto della relata segue l'art. 3-bis co. 5:
    CF del notificante, parte che ha conferito la procura e suo CF, elenco di provenienza della
    PEC, attestazione di conformità se l'atto è analogico; co. 6: dati di ruolo se in corso di causa.
    Con materia="penale" la L. 53/1994 non si applica (art. 1): il contenuto segue l'art. 56-bis co. 2 disp. att.
    c.p.p. (art. 152 c.p.p.), testo vigente al 2026-12-23; "da_completare" elenca gli elementi richiesti e non forniti.
    Precisione: ESATTO nel contenuto normativo; i campi non forniti restano da completare.

    Args:
        avvocato: Nome e cognome dell'avvocato notificante (iscritto a INI-PEC)
        destinatario: Nome del destinatario della notifica
        pec_destinatario: Indirizzo PEC del destinatario (estratto da INI-PEC/ReGIndE/Registro Imprese)
        atto_notificato: Descrizione dell'atto notificato (es. "ricorso per decreto ingiuntivo")
        data_invio: Data di invio del messaggio PEC (YYYY-MM-DD)
        cf_avvocato: Codice fiscale dell'avvocato notificante (art. 3-bis co. 5 lett. a)
        parte_assistita: Parte che ha conferito la procura alle liti (art. 3-bis co. 5 lett. c)
        cf_parte: Codice fiscale o partita IVA della parte assistita (art. 3-bis co. 5 lett. c)
        elenco_pubblico: Elenco da cui è stata estratta la PEC: INI-PEC, ReGIndE o Registro imprese (lett. f)
        atto_analogico: True se l'atto è copia informatica di un originale analogico (attestazione ex art. 196-undecies disp. att.)
        ufficio_giudiziario: Ufficio giudiziario, se la notifica è in corso di procedimento (co. 6)
        sezione: Sezione, se in corso di procedimento (co. 6)
        numero_ruolo: Numero e anno di ruolo (es. "1234/2026"), se in corso di procedimento (co. 6); numero del procedimento se penale
        materia: "civile" (default: materia civile, amministrativa e stragiudiziale, L. 53/1994) o "penale"
    """
    materia_norm = materia.strip().lower()
    if materia_norm not in ("civile", "penale"):
        return {"errore": f"materia non valida: {materia!r}", "valori_ammessi": ["civile", "penale"]}
    try:
        dt = _parse_date(data_invio)
    except ValueError:
        return {"errore": f"data_invio non valida (atteso YYYY-MM-DD): {data_invio}"}
    data_fmt = dt.strftime("%d/%m/%Y")
    if materia_norm == "penale":
        return _relata_penale(
            avvocato, destinatario, pec_destinatario, atto_notificato, data_fmt, data_invio, cf_avvocato,
            parte_assistita, cf_parte, elenco_pubblico, atto_analogico, ufficio_giudiziario, sezione, numero_ruolo,
        )

    _ = "_______________"
    cf_avv = cf_avvocato or _
    parte = parte_assistita or _
    cfp = cf_parte or _
    elenco = elenco_pubblico or "[INDICARE IL PUBBLICO ELENCO EFFETTIVAMENTE CONSULTATO: INI-PEC, ReGIndE, Registro Imprese o altro di legge]"
    da_verificare = []
    if elenco_pubblico and not _RE_ELENCO_PUBBLICO.fullmatch(" ".join(elenco_pubblico.split()).rstrip(".")):
        # A closed list: a website, a letterhead or a contract is not a public register (co. 1 and 1-bis).
        elenco = f"[NON È UN PUBBLICO ELENCO TRA QUELLI RICONOSCIUTI: {elenco_pubblico.strip()} — verificare prima di notificare]"
        da_verificare.append(
            f"«{elenco_pubblico.strip()}» non corrisponde a un pubblico elenco: la notifica PEC vale solo all'indirizzo "
            "risultante da INI-PEC, ReGIndE, Registro delle imprese, INAD, dal registro PP.AA. del Ministero della "
            "giustizia o, in mancanza, dall'IPA (artt. 3-bis co. 1 e 1-bis L. 53/1994; art. 16-ter D.L. 179/2012). Un "
            "indirizzo preso dal sito dell'ente o dalla carta intestata espone alla nullità della notifica."
        )
    da_verificare += [
        "Se si notifica una sentenza per far decorrere il termine breve, il destinatario è il procuratore costituito "
        "della controparte, non la parte (artt. 285 e 170 c.p.c.).",
        "Il punto 5 dichiara la natura del documento: se l'atto è una copia, anche estratta dal fascicolo, serve "
        "l'attestazione di conformità (art. 3-bis co. 2; per la copia di un atto su carta passare atto_analogico=True).",
    ]
    if atto_analogico:
        attestazione = (
            "5. Che l'atto notificato è copia informatica di un documento formato su supporto analogico e ne attesto "
            "la conformità all'originale ai sensi dell'art. 3-bis co. 2 e co. 5 lett. g) della L. 53/1994 e "
            "dell'art. 196-undecies disp. att. c.p.c. (attestazione inserita nella presente relazione)."
        )
    else:
        attestazione = (
            "5. Che l'atto notificato è un documento informatico nativo: non occorre l'attestazione di conformità "
            "di cui all'art. 3-bis co. 2."
        )
    ruolo = (
        f"\nSe la notifica è eseguita in corso di procedimento (L. 53/1994, art. 3-bis co. 6): ufficio giudiziario "
        f"{ufficio_giudiziario or _}, sezione {sezione or _}, R.G. n. {numero_ruolo or _}.\n"
    )

    testo = f"""RELATA DI NOTIFICAZIONE A MEZZO PEC
(L. 21 gennaio 1994, n. 53, art. 3-bis)

Il sottoscritto Avv. {avvocato}, C.F. {cf_avv}, quale difensore di {parte}, C.F./P.IVA {cfp}, parte che ha conferito la procura alle liti, ai sensi degli artt. 1 e 3-bis della L. 53/1994 (per la notificazione a mezzo PEC non occorre l'autorizzazione del Consiglio dell'Ordine, richiesta solo per la notifica a mezzo posta),

CERTIFICA

di aver notificato in data {data_fmt} a mezzo posta elettronica certificata il seguente atto:

{atto_notificato}

al seguente destinatario:

{destinatario}
Indirizzo PEC: {pec_destinatario}

L'indirizzo PEC del destinatario è stato estratto dall'elenco: {elenco} (L. 53/1994, art. 3-bis co. 1 e co. 5 lett. f).
{ruolo}
DICHIARA

1. Che il messaggio di posta elettronica certificata è stato inviato da un indirizzo PEC del sottoscritto risultante da pubblici elenchi, con l'oggetto «notificazione ai sensi della legge n. 53 del 1994»;
2. Che la presente relazione è redatta su documento informatico separato, sottoscritto con firma digitale e allegato al messaggio;
3. Che la ricevuta di accettazione e la ricevuta di avvenuta consegna, una volta generate, saranno conservate e depositate a prova della notificazione;
4. Che l'atto è allegato al messaggio di posta elettronica certificata;
{attestazione}

Ai sensi dell'art. 3-bis co. 3 della L. 53/1994 e dell'art. 147 co. 3 c.p.c., la notifica si intende perfezionata, per il notificante, nel momento in cui è generata la ricevuta di accettazione e, per il destinatario, nel momento in cui è generata la ricevuta di avvenuta consegna; se quest'ultima è generata tra le ore 21 e le ore 7 del mattino del giorno successivo, la notificazione si intende perfezionata per il destinatario alle ore 7.

Luogo e data {_}

Avv. {avvocato}
(firmato digitalmente)"""

    return {
        "testo": testo,
        "tipo_atto": "relata_notifica_pec",
        "data_invio": data_invio,
        "destinatario": destinatario,
        "pec_destinatario": pec_destinatario,
        "da_verificare": da_verificare,
        "riferimento_normativo": "L. 53/1994, art. 3-bis co. 3, 5 e 6; art. 147 c.p.c.; art. 196-undecies disp. att. c.p.c.",
    }


@mcp.tool(tags={"redazione", "giudiziario"})
def indice_documenti(documenti: list[dict]) -> dict:
    """Genera bozza di indice numerato dei documenti per deposito telematico PCT.
    Vigenza: specifiche tecniche PCT DM 44/2011 — elenco allegati al deposito.

    Args:
        documenti: Lista di documenti, ciascuno con le chiavi:
                   - numero (int): numero progressivo del documento
                   - descrizione (str): descrizione dell'allegato
                   - pagine (int): numero di pagine del documento
    """
    righe = []
    totale_pagine = 0
    for posizione, doc in enumerate(documenti, start=1):
        if not isinstance(doc, dict):
            return {"errore": f"documento {posizione}: atteso un oggetto con numero, descrizione e pagine"}
        num = doc.get("numero", 0)
        desc = str(doc.get("descrizione", "") or "")
        try:
            pag = int(doc.get("pagine", 0) or 0)
        except (TypeError, ValueError):
            return {"errore": f"documento {posizione}: 'pagine' deve essere un numero intero, non {doc.get('pagine')!r}"}
        if pag < 0:
            return {"errore": f"documento {posizione}: 'pagine' non può essere negativo ({pag})"}
        totale_pagine += pag
        righe.append(f"Doc. {num:>3}  —  {desc:<60s}  (pagg. {pag})")

    numeri = [str(d.get("numero", 0)) for d in documenti]
    ripetuti = sorted({n for n in numeri if numeri.count(n) > 1})

    intestazione = "INDICE DEI DOCUMENTI ALLEGATI\n" + "=" * 80
    footer = f"\n{'=' * 80}\nTotale documenti: {len(documenti)} — Totale pagine: {totale_pagine}"

    testo = intestazione + "\n\n" + "\n".join(righe) + footer

    return {
        "testo": testo,
        "tipo_atto": "indice_documenti",
        "totale_documenti": len(documenti),
        "totale_pagine": totale_pagine,
        "avvertenza": f"Numero assegnato a più documenti: {', '.join(ripetuti)}. Rinumerare prima del deposito." if ripetuti else None,
        "riferimento_normativo": "Specifiche tecniche PCT — DM 44/2011",
    }


@mcp.tool(tags={"redazione", "giudiziario"})
def note_trattazione_scritta(
    avvocato: str,
    parte: str,
    tribunale: str,
    rg_numero: str,
    giudice: str,
    conclusioni: str,
    data_provvedimento: str = "",
    termine_deposito: str = "",
    data_udienza_sostituita: str = "",
) -> dict:
    """Genera bozza di note di trattazione scritta in sostituzione dell'udienza.
    Vigenza: art. 127-ter c.p.c. introdotto dalla Riforma Cartabia (D.Lgs. 149/2022; applicabile
    dal 01/01/2023 anche ai procedimenti pendenti, art. 35 co. 2 come modificato dalla L. 197/2022)
    — sostituzione dell'udienza con deposito di note scritte contenenti le sole istanze e
    conclusioni; il correttivo D.Lgs. 164/2024 esclude la sostituzione quando è richiesta la
    presenza personale delle parti e consente alle parti di opporsi.
    Il modello contiene solo intestazione, richiamo del provvedimento e del termine (co. 2),
    istanze e conclusioni (co. 1): niente parte argomentativa e niente produzioni documentali.
    Precisione: ESATTO come struttura (art. 127-ter co. 1-2 c.p.c., testo vigente al 2026-09-29).

    Args:
        avvocato: Nome e cognome dell'avvocato depositante
        parte: Nome della parte assistita
        tribunale: Denominazione del tribunale (es. "Tribunale di Milano")
        rg_numero: Numero di Ruolo Generale del procedimento (es. "1234/2025")
        giudice: Nome del giudice istruttore o del collegio
        conclusioni: Testo delle conclusioni e istanze da includere nelle note
        data_provvedimento: Data del provvedimento che sostituisce l'udienza (facoltativa)
        termine_deposito: Termine perentorio assegnato per il deposito, non inferiore a 15 giorni (facoltativo)
        data_udienza_sostituita: Data dell'udienza sostituita (facoltativa)
    """
    _ = "___"
    da_verificare = [
        "L'udienza non si può sostituire se richiede la presenza personale delle parti (interrogatorio libero o formale, "
        "tentativo di conciliazione): art. 127-ter co. 1 c.p.c.",
        "Ciascuna parte costituita può opporsi alla sostituzione dell'udienza entro cinque giorni dalla comunicazione del "
        "provvedimento (termine abbreviabile per urgenza): decide il giudice, ma nell'udienza di discussione dell'art. 128 "
        "l'opposizione di una sola parte lo obbliga a revocare e, se l'istanza è di tutte le parti, provvede in conformità "
        "(art. 127-ter co. 2 c.p.c.). Il termine per le note è perentorio.",
        "Se nessuna delle parti deposita le note nel termine il giudice assegna un nuovo termine o fissa udienza; se "
        "ancora nessuno deposita o compare, la causa è cancellata dal ruolo e il processo estinto (co. 4).",
    ]
    date_note = {}
    for nome, valore in (("provvedimento", data_provvedimento), ("termine", termine_deposito), ("udienza", data_udienza_sostituita)):
        try:
            date_note[nome] = _parse_date(valore) if valore else None
        except ValueError:
            date_note[nome] = None
    if date_note["provvedimento"] and date_note["termine"] and (date_note["termine"] - date_note["provvedimento"]).days < 15:
        da_verificare.insert(0, (
            "Il termine indicato è a meno di quindici giorni dal provvedimento: la legge vuole un termine non inferiore a "
            "quindici giorni, salvo l'abbreviazione per urgenza (art. 127-ter co. 2 c.p.c.). Controllare le date."
        ))
    if date_note["termine"] and date_note["termine"] < _clock.today():
        da_verificare.insert(0, (
            f"Il termine indicato ({date_note['termine'].strftime('%d/%m/%Y')}) è già scaduto alla data di oggi: è perentorio."
        ))
    data_provvedimento, termine_deposito, data_udienza_sostituita = (
        date_note[nome].strftime("%d/%m/%Y") if date_note[nome] else valore
        for nome, valore in (("provvedimento", data_provvedimento), ("termine", termine_deposito), ("udienza", data_udienza_sostituita))
    )
    testo = f"""{tribunale.upper()}
Sezione ___

R.G. n. {rg_numero}
Giudice: {giudice}

NOTE DI TRATTAZIONE SCRITTA
(Art. 127-ter c.p.c.)

Nell'interesse di: {parte}
Difeso da: Avv. {avvocato}

***

Il sottoscritto difensore, in esecuzione del provvedimento del {data_provvedimento or _} con cui il Giudice ha sostituito l'udienza del {data_udienza_sostituita or _} con il deposito di note scritte ai sensi dell'art. 127-ter c.p.c., e nel termine perentorio assegnato del {termine_deposito or _}, deposita le seguenti

NOTE SCRITTE

(contenenti le sole istanze e conclusioni, art. 127-ter co. 1 c.p.c.)

ISTANZE

_______________________________________________

CONCLUSIONI

{conclusioni}

***

Si chiede che il Giudice voglia provvedere come in conclusioni.

Con osservanza.

Luogo e data _______________

Avv. {avvocato}"""

    return {
        "testo": testo,
        "tipo_atto": "note_trattazione_scritta",
        "rg_numero": rg_numero,
        "da_verificare": da_verificare,
        "riferimento_normativo": "Art. 127-ter c.p.c. — Deposito di note scritte in sostituzione dell'udienza",
    }


@mcp.tool(tags={"redazione", "credito", "giudiziario"})
def sfratto_morosita(
    locatore: str,
    conduttore: str,
    immobile: str,
    canone_mensile: float,
    mensilita_insolute: int,
    data_contratto: str,
) -> dict:
    """Genera bozza di intimazione di sfratto per morosità con citazione per convalida.
    Vigenza: artt. 658-669 c.p.c. (testo del D.Lgs. 164/2024, vigente al 2026-09-29); art. 55
    L. 392/1978 (termine di grazia fino a 90gg). La citazione contiene l'avvertimento dell'art. 660
    co. 3 (convalida e patrocinio a spese dello Stato) e la domanda di ingiunzione di pagamento
    dei canoni ex artt. 658 co. 1 e 664 co. 1 c.p.c. (non una condanna). Termini liberi di
    comparizione non minori di venti giorni (art. 660 co. 4).

    Args:
        locatore: Nome o ragione sociale del locatore
        conduttore: Nome o ragione sociale del conduttore moroso
        immobile: Descrizione dell'immobile (indirizzo e, se disponibili, dati catastali)
        canone_mensile: Canone mensile pattuito in euro (€)
        mensilita_insolute: Numero di mensilità non pagate (interi positivi)
        data_contratto: Data di stipula del contratto di locazione (YYYY-MM-DD)
    """
    if canone_mensile <= 0:
        return {"errore": "canone_mensile deve essere positivo"}
    if mensilita_insolute < 1:
        return {"errore": "mensilita_insolute deve essere almeno 1: la morosità è il presupposto dell'intimazione"}
    totale_dovuto = round(canone_mensile * mensilita_insolute, 2)
    try:
        dt_contratto = _parse_date(data_contratto)
    except ValueError:
        return {"errore": f"data_contratto non valida (atteso YYYY-MM-DD): {data_contratto}"}

    testo = f"""ATTO DI INTIMAZIONE DI SFRATTO PER MOROSITA'
CON CONTESTUALE CITAZIONE PER LA CONVALIDA
(Artt. 658 e ss. c.p.c.)

TRIBUNALE DI _______________

Il/La sottoscritto/a {locatore}, C.F. ___, residente in ___, rappresentato/a e difeso/a dall'Avv. ___, giusta procura in calce/a margine,

PREMESSO

— che in data {dt_contratto.strftime('%d/%m/%Y')} è stato stipulato un contratto di locazione avente ad oggetto l'immobile sito in {immobile};
— che il canone mensile pattuito ammonta ad Euro {numero_it(canone_mensile)};
— che il/la conduttore/trice {conduttore} si è reso/a moroso/a nel pagamento di n. {mensilita_insolute} mensilità, per un importo complessivo di Euro {numero_it(totale_dovuto)}, relative ai mesi di ___________, scadute il ___________;
— che il/la conduttore/trice non ha provveduto al pagamento;

INTIMA

a {conduttore}, C.F. ___, residente in ___,

lo sfratto dall'immobile sopra descritto per morosità nel pagamento del canone, e contestualmente

CITA

il/la medesimo/a {conduttore} a comparire avanti al Tribunale di ___, all'udienza del ___ ore ___, per ivi sentir convalidare lo sfratto ai sensi dell'art. 663 c.p.c.

Con espresso avvertimento che:
1. Se il/la convenuto/a non comparirà o comparendo non si opporrà, il Giudice convaliderà lo sfratto (art. 663 co. 1 c.p.c.);
2. [SOLO LOCAZIONE ABITATIVA] Il/La convenuto/a potrà sanare la morosità, per non più di tre volte in un quadriennio, versando alla prima udienza tutti i canoni scaduti, gli oneri accessori maturati fino a tale data, gli interessi legali e le spese processuali liquidate dal giudice (art. 55 co. 1 L. 392/1978);
3. [SOLO LOCAZIONE ABITATIVA] In presenza di comprovate condizioni di difficoltà, il Giudice potrà assegnare un termine non superiore a novanta giorni per il pagamento (cd. "termine di grazia", art. 55 co. 2 L. 392/1978);
4. Sussistendo i presupposti di legge, la parte può presentare istanza per l'ammissione al patrocinio a spese dello Stato (art. 660 co. 3 c.p.c.);
5. Tra la notificazione e l'udienza debbono intercorrere termini liberi non minori di venti giorni (art. 660 co. 4 c.p.c.).

Si chiede inoltre l'ingiunzione di pagamento ai sensi degli artt. 658 co. 1 e 664 co. 1 c.p.c., con decreto ingiuntivo per:
— Euro {numero_it(totale_dovuto)} per canoni scaduti e non pagati;
— canoni a scadere fino all'esecuzione dello sfratto;
— spese e competenze del procedimento.

Ai fini del contributo unificato si dichiara che il valore della controversia è di Euro {numero_it(totale_dovuto)}, pari ai canoni non corrisposti alla data di notifica (artt. 13 co. 3 e 14 co. 2 DPR 115/2002).

Si allegano:
1. Contratto di locazione registrato
2. [Eventuale diffida al pagamento, se inviata]
3. Procura alle liti

[Luogo], [Data]
Avv. _______________"""

    return {
        "testo": testo,
        "tipo_atto": "sfratto_morosita",
        "canone_mensile": canone_mensile,
        "mensilita_insolute": mensilita_insolute,
        "totale_dovuto": totale_dovuto,
        "da_verificare_prima_della_notifica": [
            "Abitazione: la morosità è motivo di risoluzione solo decorsi venti giorni dalla scadenza del canone, o "
            "per oneri accessori oltre due mensilità (art. 5 L. 392/1978): controllare la data di scadenza dell'ultimo "
            "canone.",
            "Uso diverso dall'abitazione: l'art. 5 non fissa la gravità, che il giudice valuta ex art. 1455 c.c.; togliere "
            "gli avvertimenti 2 e 3, che riguardano la sanatoria delle locazioni abitative.",
            "L'intimazione non si notifica al domicilio eletto (art. 660 co. 1 c.p.c.); se la notifica non è a mani "
            "proprie serve anche l'avviso con raccomandata (art. 660, ultimo comma).",
        ],
        "riferimento_normativo": "Artt. 658-669 c.p.c. — Artt. 5 e 55 L. 392/1978",
    }


@mcp.tool(tags={"redazione", "credito", "giudiziario"})
def atto_di_precetto(
    creditore: str,
    debitore: str,
    titolo_esecutivo: str,
    importo_capitale: float,
    interessi: float = 0,
    spese: float = 0,
    tipo: str | None = None,
    beni: str | None = None,
    termine_titolo: str | None = None,
) -> dict:
    """Genera bozza di atto di precetto con avvertimento ex art. 480 c.p.c.
    Per la consegna di beni mobili o il rilascio di un immobile (sfratto) passare tipo='consegna' o 'rilascio':
    senza, la bozza intima solo il pagamento.
    Vigenza: artt. 475, 479, 480 co. 1-3, 615 e 617 c.p.c. nel testo del D.Lgs. 149/2022 e del D.Lgs. 164/2024:
    termine non minore di dieci giorni, data di notificazione del titolo a pena di nullità, avvertimento sul
    sovraindebitamento con l'ausilio dell'OCC, indicazione del giudice competente per l'esecuzione. Verificata
    al 2026-09-29.
    Precisione: INDICATIVO (bozza da completare; il totale intimato è la somma degli importi forniti)

    Args:
        creditore: Nome o ragione sociale del creditore
        debitore: Nome o ragione sociale del debitore
        titolo_esecutivo: Descrizione del titolo esecutivo (es. "sentenza Tribunale di Milano
                          n. 1234/2024 del 15/01/2024, passata in giudicato")
        importo_capitale: Importo del capitale in euro (€)
        interessi: Interessi maturati fino alla data del precetto in euro (€)
        spese: Spese legali e di procedimento in euro (€)
        tipo: 'pagamento', 'consegna' (beni mobili) o 'rilascio' (immobili, art. 605 c.p.c.). Se omesso la bozza
              intima il pagamento e avverte che non ordina la consegna né il rilascio
        beni: Descrizione sommaria dei beni da consegnare o rilasciare (art. 605 co. 1 c.p.c.)
        termine_titolo: Termine fissato dal titolo per la consegna o il rilascio, se c'è (art. 605 co. 2 c.p.c.)
    """
    if tipo not in (None, "pagamento", "consegna", "rilascio"):
        return {"errore": "tipo deve essere 'pagamento', 'consegna' o 'rilascio'"}
    if tipo not in ("consegna", "rilascio") and (beni is not None or termine_titolo is not None):
        return {"errore": "beni e termine_titolo valgono solo con tipo='consegna' o tipo='rilascio' (art. 605 c.p.c.)"}
    totale = round(importo_capitale + interessi + spese, 2)
    if min(importo_capitale, interessi, spese) < 0:
        return {"errore": "gli importi non possono essere negativi"}
    if tipo in ("consegna", "rilascio"):
        return _precetto_consegna_rilascio(
            creditore, debitore, titolo_esecutivo, importo_capitale, interessi, spese, tipo, beni, termine_titolo
        )
    if totale <= 0:
        return {
            "errore": "Questa bozza intima il pagamento di una somma: con importo zero il precetto sarebbe senza oggetto. "
                      "Per la consegna di beni o il rilascio di un immobile il precetto intima la consegna o il rilascio, "
                      "descrive sommariamente i beni e richiama il termine fissato dal titolo (art. 605 c.p.c.); per gli "
                      "obblighi di fare intima l'adempimento (art. 612 c.p.c.). Per la consegna o il rilascio usare tipo='consegna' o "
                      "tipo='rilascio'; il precetto per obblighi di fare non è generato.",
        }

    solo_pagamento = (
        "\n[DA VERIFICARE, POI TOGLIERE: questa bozza intima SOLO il pagamento. Se il titolo ordina la consegna di beni o "
        "il rilascio di un immobile serve il precetto dell'art. 605 c.p.c.: rifarla con tipo='consegna' o tipo='rilascio'.]\n"
        if tipo is None else ""
    )
    testo = f"""ATTO DI PRECETTO
(Art. 480 c.p.c.)
{solo_pagamento}
Il/La sottoscritto/a {creditore}, C.F. ___, residente/con sede in ___, rappresentato/a e difeso/a dall'Avv. ___, giusta procura in calce/a margine,

PREMESSO

— che è in possesso del seguente titolo esecutivo: {titolo_esecutivo};
— che il predetto titolo è stato notificato in data ___________ (art. 479 c.p.c.);
[SE IL TITOLO È UN DECRETO INGIUNTIVO: — che il decreto è esecutivo in forza del provvedimento ___________ del ___________ (art. 654 co. 2 c.p.c.);]
[SE IL TITOLO È UNA CAMBIALE, UN ASSEGNO O UNA SCRITTURA PRIVATA AUTENTICATA: TRASCRIZIONE INTEGRALE DEL TITOLO, a pena di nullità (art. 480 co. 2 c.p.c.; art. 63 R.D. 1669/1933; art. 474 co. 2 e 3 c.p.c.): ___________]
— che il/la debitore/trice non ha ancora provveduto al pagamento delle somme dovute;

INTIMA

a {debitore}, C.F. ___, residente/con sede in ___,

di pagare, entro il termine di dieci giorni dalla notificazione del presente atto, la complessiva somma di Euro {numero_it(totale)}, così composta:

— Capitale:                Euro {numero_it(importo_capitale):>12}
— Interessi:               Euro {numero_it(interessi):>12}
— Spese legali:            Euro {numero_it(spese):>12}
— TOTALE:                  Euro {numero_it(totale):>12}

oltre interessi dalla data odierna al saldo effettivo, oltre spese del presente atto di precetto e successive occorrende.

AVVERTE

il debitore che, in mancanza di pagamento nel termine suindicato, si procederà ad esecuzione forzata; che l'opposizione agli atti esecutivi per vizi del titolo o del precetto va proposta nel termine perentorio di venti giorni dalla notificazione, rispettivamente, del titolo o del precetto (art. 617 co. 1 c.p.c.), mentre l'opposizione all'esecuzione ex art. 615 c.p.c., nell'espropriazione, è inammissibile dopo che è stata disposta la vendita o l'assegnazione, salvi i fatti sopravvenuti e la causa non imputabile (art. 615 co. 2 c.p.c.); e che, ai sensi dell'art. 480 co. 2 c.p.c., può porre rimedio alla situazione di sovraindebitamento concludendo con i creditori un accordo di composizione della crisi o proponendo un piano del consumatore, con l'ausilio di un organismo di composizione della crisi o di un professionista nominato dal giudice (D.Lgs. 14/2019).

Giudice competente per l'esecuzione: ___________________ (art. 480 co. 3 c.p.c.).

Il creditore dichiara la propria residenza o elegge domicilio in ___________________ / indica il proprio indirizzo PEC ___________________ (art. 480 co. 3 c.p.c., se il precetto è sottoscritto dalla parte).

Con riserva di ogni ulteriore diritto e azione.

[Luogo], [Data]

Avv. _______________
(per {creditore})"""

    return {
        "testo": testo,
        "tipo_atto": "atto_di_precetto",
        "importo_capitale": importo_capitale,
        "interessi": interessi,
        "spese": spese,
        "totale_intimato": totale,
        "da_verificare_prima_della_notifica": [
            *(["La bozza intima SOLO il pagamento: per la consegna di beni o il rilascio di un immobile rifarla con "
               "tipo='consegna' o tipo='rilascio' (art. 605 c.p.c.)."] if tipo is None else []),
            "La data di notificazione del titolo va indicata A PENA DI NULLITÀ se il titolo è notificato separatamente dal "
            "precetto (art. 480 co. 2 c.p.c.): completare il campo lasciato in bianco. Se il titolo è notificato insieme al "
            "precetto, o è trascritto e non notificato prima, TOGLIERE la premessa sulla notificazione.",
            "Cambiale, assegno e scrittura privata autenticata vanno trascritti per intero nel precetto, a pena di "
            "nullità, e l'ufficiale giudiziario certifica prima della relazione di notificazione che la trascrizione "
            "corrisponde all'originale (art. 480 co. 2 c.p.c.; art. 63 R.D. 1669/1933; assegno: art. 55 R.D. 1736/1933): togliere o completare la riga "
            "tra parentesi quadre.",
            "Decreto ingiuntivo: indicare il provvedimento che lo ha reso esecutivo (art. 654 co. 2 c.p.c.).",
            "Il precetto perde efficacia se l'esecuzione non comincia entro novanta giorni (art. 481 c.p.c.).",
        ],
        "riferimento_normativo": "Artt. 475, 479 e 480 c.p.c. — forma e contenuto del precetto",
    }


def _precetto_consegna_rilascio(
    creditore: str, debitore: str, titolo: str, capitale: float, interessi: float, spese: float,
    tipo: str, beni: str | None, termine_titolo: str | None,
) -> dict:
    """The precetto of art. 605 c.p.c.: it orders the delivery or the release, and the sums only besides."""
    totale = round(capitale + interessi + spese, 2)
    rilascio = tipo == "rilascio"
    cosa = "l'immobile" if rilascio else "i beni mobili"
    descrizione = (beni or "").strip() or "[DA COMPLETARE: descrizione sommaria dei beni, art. 605 co. 1 c.p.c.]"
    termine = (termine_titolo or "").strip()
    entro = (
        f"entro il termine fissato dal titolo esecutivo ({termine}) ovvero, se questo è già scaduto o scade prima di "
        "dieci giorni dalla notificazione del presente atto, entro dieci giorni dalla stessa"
        if termine else "entro il termine di dieci giorni dalla notificazione del presente atto"
    )
    ordine = (
        f"di rilasciare, libero da persone e cose e nella piena disponibilità di {creditore}, l'immobile di seguito descritto"
        if rilascio else f"di consegnare a {creditore} i beni mobili di seguito descritti"
    )
    somme = ""
    if totale > 0:
        somme = f"""

INTIMA ALTRESÌ

di pagare, entro il termine di dieci giorni dalla notificazione del presente atto, la complessiva somma di Euro {numero_it(totale)}, così composta:

— Capitale:                Euro {numero_it(capitale):>12}
— Interessi:               Euro {numero_it(interessi):>12}
— Spese legali:            Euro {numero_it(spese):>12}
— TOTALE:                  Euro {numero_it(totale):>12}

oltre interessi dalla data odierna al saldo effettivo, oltre spese del presente atto di precetto e successive occorrende."""
    testo = f"""ATTO DI PRECETTO PER {'RILASCIO DI IMMOBILE' if rilascio else 'CONSEGNA DI BENI MOBILI'}
(Artt. 480 e 605 c.p.c.)

Il/La sottoscritto/a {creditore}, C.F. ___, residente/con sede in ___, rappresentato/a e difeso/a dall'Avv. ___, giusta procura in calce/a margine,

PREMESSO

— che è in possesso del seguente titolo esecutivo: {titolo};
— che il predetto titolo è stato notificato in data ___________ (art. 479 c.p.c.);
— che la parte intimata non ha ancora {'rilasciato' if rilascio else 'consegnato'} {cosa};

INTIMA

a {debitore}, C.F. ___, residente/con sede in ___,

{ordine}, {entro}:

{descrizione}{somme}

AVVERTE

la parte intimata che, in mancanza, si procederà ad esecuzione forzata; che l'opposizione agli atti esecutivi per vizi del titolo o del precetto va proposta nel termine perentorio di venti giorni dalla notificazione, rispettivamente, del titolo o del precetto (art. 617 co. 1 c.p.c.); e che, ai sensi dell'art. 480 co. 2 c.p.c., può porre rimedio alla situazione di sovraindebitamento concludendo con i creditori un accordo di composizione della crisi o proponendo un piano del consumatore, con l'ausilio di un organismo di composizione della crisi o di un professionista nominato dal giudice (D.Lgs. 14/2019).

Giudice competente per l'esecuzione: ___________________ (art. 480 co. 3 c.p.c.).

Il creditore dichiara la propria residenza o elegge domicilio in ___________________ / indica il proprio indirizzo PEC ___________________ (art. 480 co. 3 c.p.c., se il precetto è sottoscritto dalla parte).

Con riserva di ogni ulteriore diritto e azione.

[Luogo], [Data]

Avv. _______________
(per {creditore})"""
    da_verificare = [
        "La data di notificazione del titolo va indicata A PENA DI NULLITÀ se il titolo è notificato separatamente dal "
        "precetto (art. 480 co. 2 c.p.c.): completare il campo in bianco, o togliere la premessa se è notificato insieme.",
        "Se il titolo dispone sul termine della consegna o del rilascio, l'intimazione va fatta con riferimento a quel "
        "termine (art. 605 co. 2 c.p.c.)" + (
            ": controllare quello indicato e, se è già scaduto, lasciare nella bozza solo i dieci giorni." if termine else
            ": qui non è indicato e la bozza usa i dieci giorni. Leggere il titolo e, se lo fissa, rifarla con termine_titolo."
        ),
        "Il precetto perde efficacia se l'esecuzione non comincia entro novanta giorni (art. 481 c.p.c.)"
        + ("; il rilascio comincia con la notifica dell'avviso dell'ufficiale giudiziario, almeno dieci giorni prima "
           "dell'accesso (art. 608 co. 1 c.p.c.)." if rilascio else "."),
    ]
    da_verificare.append(
        "La scrittura privata autenticata non basta per la consegna o il rilascio: serve una sentenza o altro atto a cui la "
        "legge dà efficacia esecutiva, o un atto di notaio o di altro pubblico ufficiale (art. 474 co. 3 c.p.c.)."
    )
    if not (beni or "").strip():
        da_verificare.insert(0, "Manca la descrizione sommaria dei beni (art. 605 co. 1 c.p.c.): completarla.")
    if totale > 0:
        da_verificare.append(
            "Le somme vanno intimate solo se risultano dal titolo esecutivo: controllare che le contenga."
        )
    return {
        "testo": testo,
        "tipo_atto": "atto_di_precetto",
        "tipo": tipo,
        "importo_capitale": capitale,
        "interessi": interessi,
        "spese": spese,
        "totale_intimato": totale,
        "da_verificare_prima_della_notifica": da_verificare,
        "riferimento_normativo": "Artt. 479, 480 e 605 c.p.c. — precetto per consegna o rilascio",
    }


@mcp.tool(tags={"redazione", "credito", "giudiziario"})
def nota_precisazione_credito(
    creditore: str,
    debitore: str,
    procedura_esecutiva: str,
    capitale: float,
    interessi: float,
    spese_legali: float,
    spese_esecuzione: float,
) -> dict:
    """Genera bozza di nota di precisazione del credito per procedure esecutive.
    Vigenza: atto di prassi, non tipizzato dal codice: precisa il credito ai fini dell'assegnazione
    o della distribuzione (artt. 510, 553 e 596 c.p.c.); l'art. 547 c.p.c. riguarda invece la
    dichiarazione del terzo pignorato.

    Args:
        creditore: Nome o ragione sociale del creditore procedente
        debitore: Nome o ragione sociale del debitore esecutato
        procedura_esecutiva: Estremi della procedura (es. "R.G.E. 123/2024")
        capitale: Importo del capitale in euro (€)
        interessi: Interessi maturati fino alla data della precisazione in euro (€)
        spese_legali: Spese legali in euro (€)
        spese_esecuzione: Spese di esecuzione (ufficiale giudiziario, notifica, etc.) in euro (€)
    """
    totale = round(capitale + interessi + spese_legali + spese_esecuzione, 2)

    testo = f"""NOTA DI PRECISAZIONE DEL CREDITO
(Artt. 510, 553 e 596 c.p.c.)

TRIBUNALE DI _______________

Procedura esecutiva n. {procedura_esecutiva}

Promossa da: {creditore}
Contro: {debitore}

***

Il/La sottoscritto/a Avv. ___, quale difensore di {creditore}, ai fini dell'assegnazione o della distribuzione delle somme (artt. 510, 553 e 596 c.p.c.),

PRECISA

il proprio credito come segue, aggiornato alla data odierna:

1. Capitale:                  Euro {numero_it(capitale):>12}
2. Interessi maturati:        Euro {numero_it(interessi):>12}
3. Spese legali:              Euro {numero_it(spese_legali):>12}
4. Spese di esecuzione:       Euro {numero_it(spese_esecuzione):>12}
   ——————————————————————————————————————
   TOTALE:                    Euro {numero_it(totale):>12}

Oltre ulteriori interessi dalla data odierna al saldo effettivo, al tasso stabilito dal titolo esecutivo (___%) o, se il titolo non dispone, al saggio legale.

Si allegano:
1. Conteggio analitico degli interessi
2. Nota spese
3. Titolo esecutivo e precetto

Con osservanza.

[Luogo], [Data]

Avv. _______________"""

    return {
        "testo": testo,
        "tipo_atto": "nota_precisazione_credito",
        "capitale": capitale,
        "interessi": interessi,
        "spese_legali": spese_legali,
        "spese_esecuzione": spese_esecuzione,
        "totale_credito": totale,
        "da_verificare": [
            "Espropriazione immobiliare: non oltre trenta giorni prima dell'udienza dell'art. 569 c.p.c. va depositato un "
            "atto con il residuo credito, gli interessi, il loro criterio di calcolo e le spese, SOTTOSCRITTO PERSONALMENTE "
            "dal creditore e prima NOTIFICATO al debitore (art. 569 co. 1). Questa bozza, firmata dal difensore, non lo "
            "sostituisce: senza quell'atto, ai fini della conversione del pignoramento, il credito resta pari all'importo indicato nel precetto o nell'intervento, con i soli interessi "
            "al tasso legale e le spese successive.",
        ],
        "riferimento_normativo": "Artt. 510, 553 e 596 c.p.c. — precisazione del credito ai fini dell'assegnazione o distribuzione (atto di prassi)",
    }


@mcp.tool(tags={"redazione", "giudiziario"})
def dichiarazione_553_cpc(
    terzo_pignorato: str,
    debitore: str,
    procedura: str,
    tipo_rapporto: str = "conto_corrente",
) -> dict:
    """Genera bozza di dichiarazione del terzo pignorato ex art. 547 c.p.c.
    Vigenza: art. 547 c.p.c. (dichiarazione a mezzo raccomandata o PEC al creditore procedente entro dieci
    giorni dalla notifica del pignoramento, art. 543 co. 2 n. 4; sequestri e cessioni; quando il pagamento o la
    consegna) e art. 548 c.p.c. (mancata dichiarazione: credito non contestato). Verificata al 2026-09-29.
    Il nome del tool richiama l'art. 553 c.p.c., ma la dichiarazione dell'art. 553 co. 1 (art. 169-septies disp.
    att.) è un atto diverso, del creditore con i dati per il pagamento, che questo tool NON genera: il modello
    è la dichiarazione del terzo dell'art. 547.
    Precisione: INDICATIVO (bozza da completare)

    Args:
        terzo_pignorato: Nome o ragione sociale del terzo pignorato (banca, datore di lavoro, etc.)
        debitore: Nome o ragione sociale del debitore esecutato
        procedura: Estremi della procedura esecutiva (es. "R.G.E. 456/2024")
        tipo_rapporto: Tipo di rapporto tra terzo e debitore: 'conto_corrente' (banca),
                       'stipendio' (datore di lavoro), 'altro' (credito generico)
    """
    if tipo_rapporto == "conto_corrente":
        sezione_rapporto = f"""DICHIARA

1. Che alla data di notifica del pignoramento, il/la Sig./Sig.ra {debitore} risulta titolare dei seguenti rapporti:

   [ ] Conto corrente n. ___________ — Saldo alla data del pignoramento: Euro ___________
   [ ] Conto deposito n. ___________ — Saldo: Euro ___________
   [ ] Deposito titoli n. ___________ — Controvalore: Euro ___________
   [ ] Cassetta di sicurezza n. ___________
   [ ] Altro: ___________

2. Che il saldo disponibile, al netto delle somme impignorabili, è pari a Euro ___________.

3. Che le somme sono state vincolate ai sensi dell'art. 546 c.p.c.

4. [ ] Che non risultano sequestri, pignoramenti precedenti o cessioni su detti rapporti.
   [ ] Che risultano i seguenti vincoli preesistenti: ___________"""
    elif tipo_rapporto == "stipendio":
        sezione_rapporto = f"""DICHIARA

1. Che il/la Sig./Sig.ra {debitore} risulta dipendente con qualifica di ___________, assunto/a in data ___________.

2. Che la retribuzione netta mensile ammonta a Euro ___________.

3. Che la quota pignorabile ai sensi dell'art. 545 c.p.c. è pari a Euro ___________ (un quinto dello stipendio netto; quota diversa per crediti alimentari, stabilita dal giudice, o se concorrono più cause).

4. Che il TFR maturato alla data del pignoramento ammonta a Euro ___________.

5. [ ] Che non risultano cessioni del quinto, delegazioni di pagamento o pignoramenti precedenti.
   [ ] Che risultano i seguenti vincoli preesistenti: ___________"""
    else:
        sezione_rapporto = f"""DICHIARA

1. Che alla data di notifica del pignoramento risultano i seguenti rapporti con il/la Sig./Sig.ra {debitore}:
   ___________________________________________

2. Che le somme/beni dovuti ammontano a Euro ___________.

3. [ ] Che non risultano vincoli preesistenti.
   [ ] Che risultano i seguenti vincoli: ___________"""

    testo = f"""DICHIARAZIONE DEL TERZO PIGNORATO
(Art. 547 c.p.c.)

TRIBUNALE DI _______________

Procedura esecutiva n. {procedura}

***

Il/La sottoscritto/a, in proprio / in qualità di legale rappresentante / di procuratore speciale (art. 547 co. 1 c.p.c.) di:

{terzo_pignorato}

in relazione all'atto di pignoramento presso terzi notificato in data ___________, su istanza di ___________ nei confronti di {debitore},

{sezione_rapporto}

Il terzo specifica altresì (art. 547 c.p.c.):
- di quali somme o cose è debitore o si trova in possesso e quando ne deve eseguire il pagamento o la consegna: ___________;
- i sequestri precedentemente eseguiti presso di sé e le cessioni che gli sono state notificate o che ha accettato: [ ] nessuno  [ ] i seguenti: ___________.

La presente dichiarazione è resa con raccomandata inviata al creditore procedente o trasmessa a mezzo di posta elettronica certificata (PEC) entro dieci giorni dalla notifica del pignoramento (artt. 543 co. 2 n. 4 e 547 co. 1 c.p.c.).

Ai sensi dell'art. 548 c.p.c., in caso di mancata dichiarazione e di mancata comparizione all'udienza fissata dal giudice, il credito pignorato si considera non contestato nei termini indicati dal creditore procedente.

[Luogo], [Data]

{terzo_pignorato}
(Firma e timbro)"""

    return {
        "testo": testo,
        "tipo_atto": "dichiarazione_terzo_pignorato",
        "tipo_rapporto": tipo_rapporto,
        "riferimento_normativo": (
            "Artt. 543, 547 e 548 c.p.c. — Dichiarazione del terzo. Non e' la dichiarazione del creditore dell'art. 553 "
            "co. 1 c.p.c. (art. 169-septies disp. att. c.p.c.), atto diverso non generato da questo tool"
        ),
    }


@mcp.tool(tags={"redazione", "giudiziario"})
def testimonianza_scritta(
    teste: str,
    capitoli_prova: list[str],
    procedimento: str = "",
    ordinanza_ammissione: str = "",
) -> dict:
    """Genera bozza del modulo per testimonianza scritta con capitoli e ammonizione.
    Vigenza: art. 257-bis c.p.c. (testimonianza scritta, co. 3-4) e art. 103-bis disp. att. c.p.c.
    (contenuto del modello, firma dopo ogni risposta, autentica di segretario comunale o cancelliere),
    testo vigente al 2026-09-29; ammonimento ex art. 251 co. 2 c.p.c. nel testo risultante da Corte cost.
    n. 149/1995 (obbligo di dire la verità). Il modello ministeriale ufficiale (DM 17/02/2010) non è
    riprodotto: è una bozza conforme al contenuto minimo dell'art. 103-bis.
    Precisione: INDICATIVO (bozza da confrontare con il modello ministeriale).

    Args:
        teste: Nome e cognome del testimone
        capitoli_prova: Lista dei capitoli di prova su cui il teste deve rispondere
                        (es. ["È vero che il 10/01/2024 lei era presente in..."])
        procedimento: Estremi del procedimento (ufficio, R.G.), facoltativo
        ordinanza_ammissione: Estremi dell'ordinanza di ammissione, facoltativo
    """
    if not capitoli_prova:
        return {"errore": "capitoli_prova vuoto: il modello richiede la trascrizione dei quesiti ammessi (art. 257-bis co. 2 c.p.c.)"}
    _ = "_______________"
    capitoli_formattati = []
    for i, cap in enumerate(capitoli_prova, 1):
        capitoli_formattati.append(
            f"Capitolo {i}: \"{cap}\"\n"
            f"   Risposta: _______________________________________________\n"
            f"   Conoscenza dei fatti:  [ ] diretta  [ ] indiretta (indicare la fonte)\n"
            f"   Se non è in grado di rispondere, ragione: ______________________\n"
            f"   Firma del teste (subito dopo la risposta): _______________"
        )

    testo = f"""MODULO PER TESTIMONIANZA SCRITTA
(Art. 257-bis c.p.c.; art. 103-bis disp. att. c.p.c.)

Procedimento: {procedimento or _}
Ordinanza di ammissione: {ordinanza_ammissione or _}

***

DATI DEL TESTE

Nome e Cognome: {teste}
Nato/a a: {_}  il: {_}
Residente in: {_}
Domicilio: {_}
Recapito telefonico (ove possibile): {_}
C.F.: {_}
Professione: {_}

***

AVVISO SULLA FACOLTÀ DI ASTENSIONE

Il teste ha facoltà di astenersi ai sensi degli artt. 200, 201 e 202 c.p.p.; se se ne avvale deve comunque compilare il modello indicando le complete generalità e i motivi di astensione (art. 257-bis co. 5 c.p.c.).
Firma del teste: {_}

***

AMMONIMENTO (art. 251 c.p.c.)

Il giudice avverte il testimone dell'obbligo di dire la verità e delle conseguenze penali delle dichiarazioni false o reticenti (art. 251 co. 2 c.p.c., nel testo risultante da Corte cost. n. 149/1995). Il testimone presta il seguente

GIURAMENTO

"Consapevole della responsabilità morale e giuridica che assumo con la mia deposizione, mi impegno a dire tutta la verità e a non nascondere nulla di quanto è a mia conoscenza."

Firma del teste: {_}

***

GENERALITÀ E RAPPORTI CON LE PARTI (art. 252 co. 1 c.p.c.)

Indicare eventuali rapporti di parentela, affinità, affiliazione, dipendenza, convivenza, lavoro o altri rapporti personali con le parti: {_}
Indicare se si ha interesse nella causa: {_}

***

QUESITI AMMESSI E RISPOSTE

{chr(10).join(capitoli_formattati)}

***

ISTRUZIONI PER IL TESTE:
1. Rispondere in modo specifico e pertinente a ciascun quesito, con risposta separata.
2. Per ciascun quesito precisare se la conoscenza dei fatti è diretta o indiretta (art. 103-bis disp. att.).
3. Indicare i quesiti cui non si è in grado di rispondere, con la ragione.
4. Sottoscrivere subito dopo ogni risposta, senza lasciare spazi vuoti; la firma va autenticata su ciascuna facciata del foglio.
5. Restituire il modulo compilato al difensore nel termine fissato dal giudice; la mancata trasmissione può comportare la pena pecuniaria di cui all'art. 255 c.p.c. (art. 257-bis co. 6).

Data compilazione: {_}

Firma del teste: {_}

AUTENTICAZIONE DELLE SOTTOSCRIZIONI
(a cura del segretario comunale o del cancelliere di un ufficio giudiziario; gratuita ed esente da bollo, art. 103-bis co. 3 disp. att.)

Certifico che le sottoscrizioni apposte su ciascuna facciata sono state apposte in mia presenza da persona della cui identità mi sono accertato.

Timbro e firma: {_}

***

Firma, su ogni facciata, della parte che ha chiesto l'assunzione (art. 103-bis co. 1 disp. att. c.p.c.): {_}"""

    return {
        "testo": testo,
        "tipo_atto": "testimonianza_scritta",
        "da_verificare": [
            "La testimonianza si raccoglie sul modello approvato con decreto del Ministro della giustizia (art. 103-bis "
            "co. 1 disp. att. c.p.c.; D.M. 17 febbraio 2010): riportare lì i quesiti. Questa bozza ne segue il contenuto "
            "minimo ma non è il modello ministeriale.",
            "Serve l'accordo delle parti e il provvedimento del giudice, che fissa il termine per la risposta (art. "
            "257-bis co. 1 c.p.c.).",
        ],
        "numero_capitoli": len(capitoli_prova),
        "riferimento_normativo": "Art. 257-bis c.p.c.; art. 103-bis disp. att. c.p.c.; art. 251 c.p.c. (Corte cost. 149/1995)",
    }


@mcp.tool(tags={"redazione", "giudiziario"})
def istanza_visibilita_fascicolo(
    avvocato: str,
    parte: str,
    tribunale: str,
    rg_numero: str,
    motivo: str = "costituzione",
) -> dict:
    """Genera bozza di istanza di visibilità del fascicolo telematico per avvocato non costituito.
    Vigenza: art. 76 co. 2 disp. att. c.p.c. (accesso delle parti e dei difensori muniti di procura al fascicolo
    informatico) e art. 196-quater disp. att. c.p.c. (D.Lgs. 149/2022; l'art. 16-bis DL 179/2012 è abrogato);
    art. 105 c.p.c. per l'intervento; DM 44/2011 e specifiche tecniche DGSIA. Verificata al 2026-09-29.
    Precisione: INDICATIVO (bozza da completare)

    Args:
        avvocato: Nome e cognome dell'avvocato richiedente (con PEC e foro di appartenenza)
        parte: Nome della parte assistita
        tribunale: Denominazione del tribunale (es. "Tribunale di Milano, Sezione Prima Civile")
        rg_numero: Numero di Ruolo Generale del procedimento (es. "1234/2025")
        motivo: Motivo della richiesta: 'costituzione' (per predisporre la difesa),
                'consultazione' (per interessi della parte), 'intervento' (ex art. 105 c.p.c.)
    """
    motivi_testo = {
        "costituzione": "di doversi costituire nel procedimento sopra indicato in qualità di difensore della parte convenuta/resistente e necessitando pertanto di prendere visione degli atti contenuti nel fascicolo telematico per predisporre la propria difesa",
        "consultazione": "di avere interesse alla consultazione del fascicolo telematico del procedimento sopra indicato ai fini della tutela degli interessi della parte assistita",
        "intervento": "di doversi costituire nel procedimento sopra indicato mediante atto di intervento ex art. 105 c.p.c. e necessitando pertanto di prendere visione degli atti del fascicolo telematico",
    }

    if motivo not in motivi_testo:
        return {"errore": f"motivo non riconosciuto: {motivo!r}. Valori ammessi: {', '.join(motivi_testo)}"}
    motivo_desc = motivi_testo[motivo]

    testo = f"""ISTANZA DI VISIBILITA' DEL FASCICOLO TELEMATICO

Al Presidente del {tribunale} / Al Giudice designato
Ufficio _______________

R.G. n. {rg_numero}

***

Il sottoscritto Avv. {avvocato}, C.F. ___, del Foro di ___, con studio in ___, PEC: ___,

nell'interesse di {parte}, C.F. ___,

ESPONE

{motivo_desc};

che allo stato attuale il fascicolo telematico non risulta visibile al sottoscritto difensore, non essendosi ancora costituito in giudizio;

CHIEDE

che venga concessa la visibilità del fascicolo telematico relativo al procedimento R.G. n. {rg_numero}, al fine di consentire al sottoscritto difensore di prendere visione degli atti e documenti in esso contenuti.

Si allega copia del mandato difensivo.

Con osservanza.

[Luogo], [Data]

Avv. {avvocato}
(firmato digitalmente)"""

    return {
        "testo": testo,
        "tipo_atto": "istanza_visibilita_fascicolo",
        "motivo": motivo,
        "rg_numero": rg_numero,
        "riferimento_normativo": "Art. 76 co. 2 e art. 196-quater disp. att. c.p.c.; art. 105 c.p.c.; specifiche tecniche PCT (DM 44/2011)",
    }


#: Denominazioni ufficiali ISTAT dei capoluoghi che nella tabella hanno la forma corrente.
_ALIAS_COMUNI_UFFICI = {
    "reggio nell'emilia": "reggio emilia",
    "reggio di calabria": "reggio calabria",
    "bolzano/bozen": "bolzano",
    "bolzano bozen": "bolzano",
    "bozen": "bolzano",
}
_TIPI_UFFICIO = ("tribunale", "giudice_pace")


@mcp.tool(tags={"calcolo", "giudiziario"})
@sourced("tribunali_competenti")
def cerca_ufficio_giudiziario(
    comune: str,
    tipo: str = "tribunale",
) -> dict:
    """Cerca l'ufficio giudiziario territorialmente competente per un dato comune.
    Vigenza: R.D. 30 gennaio 1941 n. 12, tabella A come sostituita dall'allegato 1 del D.Lgs.
    155/2012 (tribunali; Urbino ripristinato da Corte cost. 237/2013) e D.Lgs. 156/2012 (giudici
    di pace), verificato al 2026-09-29.
    Precisione: INDICATIVO (solo i 102 capoluoghi: per gli altri comuni, e per i tribunali con
    sede fuori dai capoluoghi, il tool non risponde; il giudice di pace e' presunto nella stessa
    citta' del tribunale, cosa non sempre vera: verificare sul sito del Ministero della Giustizia).

    Args:
        comune: Nome del comune capoluogo (es. "Milano", "Roma", "Brescia"; accetta la denominazione
                ISTAT, es. "Reggio nell'Emilia", "Bolzano/Bozen")
        tipo: Tipo di ufficio: 'tribunale' (sede principale) o 'giudice_pace'
    """
    tipo_norm = tipo.lower().strip()
    if tipo_norm not in _TIPI_UFFICIO:
        return {
            "comune": comune,
            "tipo": tipo,
            "trovato": False,
            "errore": f"tipo non supportato: '{tipo}'. Valori ammessi: {', '.join(_TIPI_UFFICIO)} "
                      "(Corte d'appello, Procura e UNEP non sono nella tabella)",
        }
    tipo = tipo_norm

    key = " ".join(comune.lower().replace("\u2019", "'").split())
    key = _ALIAS_COMUNI_UFFICI.get(key, key)
    entry = _TRIBUNALI_COMPETENTI.get(key)

    if entry:
        ufficio = entry[tipo]
        return {
            "comune": comune,
            "tipo": tipo,
            "ufficio_competente": ufficio,
            "trovato": True,
            "nota": "Dato basato sui principali circondari italiani. Verificare su sito Ministero della Giustizia per comuni minori.",
            "riferimento_normativo": "R.D. 30 gennaio 1941 n. 12, tab. A (D.Lgs. 155/2012); D.Lgs. 156/2012",
        }

    # Suggestions only for an incomplete name (the query is the beginning of a capoluogo):
    # never the reverse, because a comune whose name merely CONTAINS a capoluogo's
    # (Torino di Sangro, Bari Sardo, Romano di Lombardia) belongs to a different circondario.
    parziali = [
        (k, v) for k, v in _TRIBUNALI_COMPETENTI.items()
        if len(key) >= 3 and k.startswith(key)
    ]

    if parziali:
        risultati = [
            {"comune": k.title(), "ufficio": v[tipo]}
            for k, v in parziali
        ]
        return {
            "comune": comune,
            "tipo": tipo,
            "trovato": False,
            "suggerimenti": risultati,
            "nota": "Comune non trovato esattamente. Possibili corrispondenze elencate.",
            "riferimento_normativo": "R.D. 30 gennaio 1941 n. 12, tab. A (D.Lgs. 155/2012); D.Lgs. 156/2012",
        }

    return {
        "comune": comune,
        "tipo": tipo,
        "trovato": False,
        "nota": f"Comune '{comune}' non presente nella tabella dei principali circondari. Consultare il sito del Ministero della Giustizia per la competenza territoriale.",
        "riferimento_normativo": "R.D. 30 gennaio 1941 n. 12, tab. A (D.Lgs. 155/2012); D.Lgs. 156/2012",
    }
