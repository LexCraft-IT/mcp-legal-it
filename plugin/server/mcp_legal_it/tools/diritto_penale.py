"""Calcolo pena con aggravanti/attenuanti (art. 63-69 c.p.), prescrizione del reato
(art. 157 ss. c.p., post L. 251/2005), patteggiamento (art. 444 c.p.p.), fine pena."""

from datetime import date, timedelta
from math import ceil

from mcp_legal_it.lib import _clock
from mcp_legal_it.server import mcp
from mcp_legal_it.lib._numeri import numero_it


def _parse_date(d: str) -> date:
    try:
        return date.fromisoformat(d)
    except ValueError:
        raise ValueError(f"data non valida: '{d}', usare il formato YYYY-MM-DD")


def _add_months(d: date, months: int) -> date:
    """Add months to a date, clamping day to month end."""
    total_months = d.month - 1 + months
    year = d.year + total_months // 12
    month = total_months % 12 + 1
    day = min(d.day, [31, 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28,
                       31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1])
    return date(year, month, day)


@mcp.tool(tags={"calcolo", "penale"})
def aumenti_riduzioni_pena(
    pena_base_mesi: float,
    aggravanti: list[dict] | None = None,
    attenuanti: list[dict] | None = None,
    recidiva: bool = False,
) -> dict:
    """Calcola la pena risultante applicando aggravanti, attenuanti e recidiva sulla pena base.

    Calcola la pena finale partendo dalla pena base edittale, applicando in sequenza
    recidiva (+1/3), aggravanti (aumenti percentuali) e attenuanti (riduzioni percentuali).
    Per simulare il patteggiamento usare pena_concordata; per la data fine pena usare fine_pena.
    Vigenza: Artt. 63-69 c.p. (aumenti/riduzioni); art. 99 c.p. (recidiva); art. 67 co. 2 c.p.
    (con piu' attenuanti la pena non scende sotto un quarto, calcolato sulla pena prima delle
    attenuanti; non applicato se una attenuante e' ad effetto speciale). Non applica l'art. 66 c.p.
    (tetti massimi) ne' il bilanciamento dell'art. 69 c.p.; non tronca le frazioni di giorno
    (art. 134 co. 2 c.p.: il risultato e' in mesi decimali).
    Precisione: INDICATIVO (il giudice applica le variazioni discrezionalmente nei limiti di legge).
    Chaining: → pena_concordata() per simulare un patteggiamento

    Args:
        pena_base_mesi: Pena base in mesi (es. 24 per 2 anni; range tipico: 1-240)
        aggravanti: Lista di aggravanti, ciascuna con {'tipo': str, 'aumento_pct': float} (es. aumento_pct: 33.33 per +1/3)
        attenuanti: Lista di attenuanti, ciascuna con {'tipo': str, 'riduzione_pct': float} (es. riduzione_pct: 33.33 per -1/3)
        recidiva: True per applicare recidiva semplice art. 99 c.p. (+1/3 sulla pena base)
    """
    if pena_base_mesi < 0:
        raise ValueError("pena_base_mesi non può essere negativa")

    pena = pena_base_mesi
    dettaglio = [{"step": "Pena base", "mesi": round(pena, 2)}]

    if recidiva:
        aumento = pena / 3
        pena += aumento
        dettaglio.append({
            "step": "Recidiva semplice art. 99 c.p. (+1/3)",
            "aumento_mesi": round(aumento, 2),
            "mesi": round(pena, 2),
        })

    if aggravanti:
        for agg in aggravanti:
            pct = agg.get("aumento_pct")
            if pct is None:
                raise ValueError("ogni aggravante deve avere il campo 'aumento_pct'")
            tipo = agg.get("tipo", "aggravante")
            aumento = pena * pct / 100
            pena += aumento
            dettaglio.append({
                "step": f"Aggravante: {tipo} (+{pct}%)",
                "aumento_mesi": round(aumento, 2),
                "mesi": round(pena, 2),
            })

    pena_pre_attenuanti = pena
    if attenuanti:
        for att in attenuanti:
            pct = att.get("riduzione_pct")
            if pct is None:
                raise ValueError("ogni attenuante deve avere il campo 'riduzione_pct'")
            tipo = att.get("tipo", "attenuante")
            riduzione = pena * pct / 100
            pena -= riduzione
            dettaglio.append({
                "step": f"Attenuante: {tipo} (-{pct}%)",
                "riduzione_mesi": round(riduzione, 2),
                "mesi": round(pena, 2),
            })

    # Art. 67 co. 2 c.p.: con piu' attenuanti la pena non puo' essere applicata in misura
    # inferiore a un quarto, salvo le circostanze ad effetto speciale (diminuzione superiore
    # a un terzo, art. 63 co. 3 c.p.), che il tool non sa trattare: in quel caso il limite
    # non viene applicato e la nota lo dichiara.
    limite_art67 = None
    if attenuanti and len(attenuanti) >= 2:
        if all(a["riduzione_pct"] <= 100 / 3 + 0.001 for a in attenuanti):
            minimo = pena_pre_attenuanti / 4
            if pena < minimo:
                pena = minimo
                limite_art67 = "applicato: pena non inferiore a un quarto (art. 67 co. 2 c.p.)"
                dettaglio.append({
                    "step": "Limite art. 67 co. 2 c.p. (non meno di 1/4)",
                    "mesi": round(pena, 2),
                })
        else:
            limite_art67 = (
                "non applicato: presenti attenuanti ad effetto speciale (oltre 1/3, art. 63 co. 3 c.p.)"
            )

    pena = max(0.0, pena)
    anni = int(pena // 12)
    mesi_residui = round(pena % 12, 2)

    return {
        "pena_base_mesi": pena_base_mesi,
        "limite_art_67": limite_art67,
        "pena_risultante_mesi": round(pena, 2),
        "pena_risultante_formato": f"{anni} anni e {mesi_residui} mesi" if anni else f"{mesi_residui} mesi",
        "recidiva_applicata": recidiva,
        "dettaglio": dettaglio,
        "riferimento_normativo": "Artt. 63-69, 99 c.p.",
    }


@mcp.tool(tags={"calcolo", "penale"})
def conversione_pena(
    importo: float,
    direzione: str = "detentiva_a_pecuniaria",
    tipo_pena: str = "reclusione",
) -> dict:
    """Converte pena detentiva in pecuniaria (o viceversa) al tasso legale di €250/giorno.

    Vigenza: Art. 135 c.p. — tasso di conversione €250 per giorno (aggiornato periodicamente).
    Precisione: ESATTO per il tasso di legge vigente; verificare aggiornamenti al tasso ex art. 135 c.p.

    Args:
        importo: Giorni di pena detentiva (se direzione='detentiva_a_pecuniaria') oppure importo in euro (€) (se direzione='pecuniaria_a_detentiva')
        direzione: Direzione della conversione: 'detentiva_a_pecuniaria' o 'pecuniaria_a_detentiva'
        tipo_pena: Tipo di pena detentiva: 'reclusione' (delitti) o 'arresto' (contravvenzioni)
    """
    if direzione not in {"detentiva_a_pecuniaria", "pecuniaria_a_detentiva"}:
        raise ValueError(
            "direzione non valida: usare 'detentiva_a_pecuniaria' o 'pecuniaria_a_detentiva'"
        )
    if importo < 0:
        raise ValueError("importo non può essere negativo")

    tasso_giornaliero = 250  # €250 per giorno (art. 135 c.p.)

    if direzione == "detentiva_a_pecuniaria":
        giorni = importo
        euro = giorni * tasso_giornaliero
        return {
            "direzione": direzione,
            "tipo_pena": tipo_pena,
            "giorni_detentivi": giorni,
            "importo_pecuniario_euro": round(euro, 2),
            "tasso_conversione": f"€{numero_it(tasso_giornaliero, 0)}/giorno",
            "riferimento_normativo": "Art. 135 c.p.",
        }
    else:
        euro = importo
        giorni = ceil(euro / tasso_giornaliero)
        return {
            "direzione": direzione,
            "tipo_pena": tipo_pena,
            "importo_pecuniario_euro": euro,
            "giorni_detentivi": giorni,
            "tasso_conversione": f"€{numero_it(tasso_giornaliero, 0)}/giorno",
            "riferimento_normativo": "Art. 135 c.p.",
        }


@mcp.tool(tags={"calcolo", "penale"})
def fine_pena(
    data_inizio_pena: str,
    pena_totale_mesi: float,
    liberazione_anticipata: bool = True,
    giorni_presofferto: int = 0,
) -> dict:
    """Calcola la data di fine pena con eventuale liberazione anticipata (45 giorni per semestre).

    Sottrae i giorni di presofferto (custodia cautelare) e calcola il beneficio della
    liberazione anticipata ex art. 54 L. 354/1975 (ordinamento penitenziario).
    Per calcolare la pena da scontare (con aggravanti/attenuanti) usare aumenti_riduzioni_pena.
    Vigenza: Art. 54 co. 1 L. 354/1975 (45 giorni per ogni singolo semestre di pena scontata, quindi
    solo i semestri di calendario compiuti prima della scarcerazione, ciascuno valutato rispetto alla
    fine pena risultante dai semestri precedenti;
    la custodia cautelare e' valutata); art. 14 c.p. Non applica la detrazione di 75 giorni
    dell'art. 4 D.L. 146/2013 (periodo 2014-2015 concluso).
    Precisione: INDICATIVO (la liberazione anticipata è concessa discrezionalmente dal magistrato di sorveglianza).

    Args:
        data_inizio_pena: Data di inizio esecuzione della pena (formato YYYY-MM-DD)
        pena_totale_mesi: Durata totale della pena da scontare in mesi (es. 36 per 3 anni)
        liberazione_anticipata: True per calcolare lo sconto di 45 giorni ogni semestre (default: True)
        giorni_presofferto: Giorni di custodia cautelare già scontati da sottrarre (default 0)
    """
    if pena_totale_mesi < 0:
        raise ValueError("pena_totale_mesi non può essere negativa")
    if giorni_presofferto < 0:
        raise ValueError("giorni_presofferto non può essere negativo")

    dt_inizio = _parse_date(data_inizio_pena)

    # Subtract presofferto
    dt_inizio_effettivo = dt_inizio - timedelta(days=giorni_presofferto)

    # Calculate end date
    mesi_interi = int(pena_totale_mesi)
    giorni_frazionari = round((pena_totale_mesi - mesi_interi) * 30)
    dt_fine = _add_months(dt_inizio_effettivo, mesi_interi) + timedelta(days=giorni_frazionari)

    result = {
        "data_inizio_pena": data_inizio_pena,
        "pena_totale_mesi": pena_totale_mesi,
        "giorni_presofferto": giorni_presofferto,
        "data_inizio_effettiva": dt_inizio_effettivo.isoformat(),
        "data_fine_pena": dt_fine.isoformat(),
    }

    if liberazione_anticipata:
        # 45 days reduction per semester served (art. 54 L. 354/1975)
        # The detraction is due "per ogni singolo semestre di pena scontata": a semester
        # counts only if it is completed strictly before the release date resulting from
        # the previous semesters (a semester ending on the nominal end grants nothing), not
        # for every 180 days of the nominal sentence.
        semestri = 0
        while _add_months(dt_inizio_effettivo, 6 * (semestri + 1)) < dt_fine - timedelta(days=45 * semestri):
            semestri += 1
        sconto_giorni = semestri * 45
        dt_fine_anticipata = dt_fine - timedelta(days=sconto_giorni)
        result.update({
            "liberazione_anticipata": {
                "semestri_scontati": semestri,
                "sconto_giorni": sconto_giorni,
                "data_fine_con_liberazione": dt_fine_anticipata.isoformat(),
            },
        })

    result["riferimento_normativo"] = "Art. 54 L. 354/1975 (Ordinamento penitenziario)"
    return result


#: Confini dei regimi di prescrizione per data del fatto.
_CIRIELLI_DAL = date(2005, 12, 8)    # L. 251/2005: for earlier facts see its art. 10 (transitional rules)
_ORLANDO_DAL = date(2017, 8, 3)      # L. 103/2017, art. 1 co. 11: art. 159 co. 2 c.p. (sospensioni post condanna)
_BLOCCO_DAL = date(2020, 1, 1)       # L. 3/2019, art. 1 co. 1 lett. e): la prescrizione cessa dopo il primo grado
_TRANSITORIO_FINO_AL = date(2024, 12, 31)  # L. 134/2021, art. 2 co. 5: termini di improcedibilita' allungati

#: Art. 161 co. 2 c.p.: aumento massimo per interruzioni, per stato di recidiva.
_AUMENTO_INTERRUZIONE = {
    "nessuna": (0.25, "un quarto (art. 161 co. 2 c.p.)"),
    "aggravata": (0.5, "la meta' (art. 161 co. 2 c.p. — recidiva ex art. 99 co. 2)"),
    "reiterata": (2 / 3, "due terzi (art. 161 co. 2 c.p. — recidiva ex art. 99 co. 4)"),
    "abituale": (1.0, "il doppio (art. 161 co. 2 c.p. — artt. 102, 103 e 105 c.p.)"),
}


#: Art. 99 c.p.: maximum increase of the qualified recidivism, a circumstance "ad effetto speciale"
#: (over a third, art. 63 co. 3) that raises the base term too (art. 157 co. 2). For the fourth
#: paragraph the law gives a half or two thirds: the longer is the main value, the other is shown.
_AUMENTO_BASE_RECIDIVA = {"aggravata": (0.5,), "reiterata": (2 / 3, 0.5)}


def _termine_prescrizione(pena: float, minimo: int, aumento: float, frazione: float) -> tuple[float, float]:
    """(base term, total term) in years: art. 157 co. 1-2 and art. 161 co. 2 c.p."""
    # The increase cannot take reclusion over thirty years (artt. 64 co. 2 and 66 n. 1 c.p.)
    aumentata = max(pena, min(pena * (1 + aumento), 30)) if aumento else pena
    base = max(aumentata, minimo)
    return base, base * (1 + frazione)


def _data_prescrizione(dal: date, anni: float, sospensioni: int) -> date:
    mesi = round(anni * 12, 6)
    interi = int(mesi)
    return _add_months(dal, interi) + timedelta(days=round((mesi - interi) * 30) + sospensioni)


def _regime_prescrizione(dt_commissione: date) -> dict:
    """Il regime della prescrizione applicabile ai fatti commessi in una data."""
    if dt_commissione < _ORLANDO_DAL:
        return {
            "nome": "ordinario (ex Cirielli)",
            "fatti": "commessi fino al 02/08/2017",
            "fonte": "artt. 157-161 c.p. nel testo della L. 251/2005",
            "descrizione": "La prescrizione decorre in ogni grado del giudizio; le interruzioni prolungano il termine entro il massimo dell'art. 161 co. 2.",
        }
    if dt_commissione < _BLOCCO_DAL:
        return {
            "nome": "riforma Orlando",
            "fatti": "commessi dal 03/08/2017 al 31/12/2019",
            "fonte": "artt. 157-161 c.p.; art. 159 co. 2 c.p. nel testo della L. 103/2017",
            "descrizione": "Come il regime ordinario, ma dopo la sentenza di condanna di primo grado il corso e' sospeso fino al deposito della sentenza di appello per non oltre 1 anno e 6 mesi, e dopo la condanna in appello fino alla sentenza definitiva per non oltre altri 1 anno e 6 mesi (art. 159 co. 2 nn. 1-2); la sospensione viene meno se il grado successivo assolve.",
        }
    return {
        "nome": "blocco dopo il primo grado e improcedibilità (L. 3/2019 e L. 134/2021)",
        "fatti": "commessi dal 01/01/2020",
        "fonte": "art. 161-bis c.p. (L. 134/2021, gia' art. 159 co. 2 nel testo della L. 3/2019); art. 344-bis c.p.p.",
        "descrizione": "La prescrizione decorre solo fino alla sentenza di primo grado, poi cessa definitivamente; nei gradi di impugnazione opera l'improcedibilita' per superamento dei termini di durata (2 anni in appello, 1 anno in Cassazione; 3 anni e 1 anno e 6 mesi per le impugnazioni proposte entro il 31/12/2024), prorogabili dal giudice nei casi dell'art. 344-bis co. 4 c.p.p.",
    }


@mcp.tool(tags={"calcolo", "penale"})
def prescrizione_reato(
    pena_massima_anni: float,
    data_commissione: str,
    interruzioni_giorni: int = 0,
    sospensioni_giorni: int = 0,
    tipo_reato: str = "delitto",
    recidiva: str = "nessuna",
    data_sentenza_primo_grado: str | None = None,
    data_sentenza_appello: str | None = None,
    data_impugnazione: str | None = None,
    aumento_effetto_speciale_pct: float = 0,
) -> dict:
    """Calcola il termine e la data di prescrizione del reato applicando il regime che dipende
    dalla data del fatto, e per i fatti dal 2020 i termini di improcedibilità dell'impugnazione.

    Termine base: massimo edittale, aumentato del massimo previsto per le aggravanti ad effetto speciale
    (oltre un terzo, artt. 157 co. 2 e 63 co. 3 c.p.), compresa la recidiva dell'art. 99 co. 2-4 c.p.;
    minimo 6 anni per i delitti, 4 per le contravvenzioni.
    Le interruzioni prolungano il termine fino al massimo dell'art. 161 co. 2 (un quarto; la metà,
    due terzi o il doppio in caso di recidiva o abitualità); le sospensioni lo spostano in avanti.
    Attenzione: per reati con pena perpetua, reati ex art. 51 co. 3-bis e 3-quater c.p.p. e ipotesi
    di raddoppio ex art. 157 co. 6 c.p. il calcolo standard non è applicabile.
    Leggere `esito`: 'prescritto', 'non prescritto', 'da verificare' (la data è passata ma dipende da
    qualcosa che il tool non sa) o 'prescrizione cessata'. `prescritto` è True solo nel primo caso;
    `prima_data_sostenibile` lascia fuori recidiva e aumento per le interruzioni, `data_prudente` conta
    tutto, anche le interruzioni non indicate: tra le due l'esito è 'da verificare'.
    `giorni_alla_prescrizione` arriva alla prima. `non_verificato` elenca ciò che resta da controllare. La prescrizione si compie alla fine
    del giorno indicato (il giorno iniziale non si conta, art. 14 c.p.).
    Vigenza: artt. 157-161 c.p. (L. 251/2005) per i fatti fino al 02/08/2017; art. 159 co. 2 c.p. nel
    testo della L. 103/2017 per i fatti dal 03/08/2017 al 31/12/2019; art. 161-bis c.p. (L. 3/2019,
    poi L. 134/2021) e art. 344-bis c.p.p. per i fatti dal 01/01/2020. Le riforme del 2019-2021 sono
    di legge ordinaria, non del D.Lgs. 150/2022. Verificare con cite_law() eventuali modifiche
    successive di artt. 159 e 161-bis c.p. e 344-bis c.p.p.
    Precisione: INDICATIVO (il calcolo esatto dipende da interruzioni e sospensioni specifiche del
    processo; la decorrenza dell'improcedibilità è stimata sul termine ordinario di deposito della
    motivazione).
    Chaining: → cite_law() per verificare il testo della norma incriminatrice

    Args:
        pena_massima_anni: Pena massima edittale del reato in anni (es. 5.0; range tipico: 0.25-30)
        data_commissione: Data di commissione del reato (formato YYYY-MM-DD)
        interruzioni_giorni: Giorni totali di atti interruttivi (> 0 fa scattare l'aumento massimo
                             dell'art. 161 co. 2; il termine prolungato è quello massimo)
        sospensioni_giorni: Giorni totali di sospensione della prescrizione (spostano la data in avanti)
        tipo_reato: Tipo di reato: 'delitto' (minimo 6 anni) o 'contravvenzione' (minimo 4 anni)
        recidiva: Recidiva ritenuta dal giudice, ai fini degli artt. 157 co. 2 e 161 co. 2: 'nessuna'
                  (anche per la recidiva semplice dell'art. 99 co. 1: +1/4 per le interruzioni),
                  'aggravata' (art. 99 co. 2 e 3: base +1/2, interruzioni +1/2), 'reiterata' (art. 99
                  co. 4: base +2/3, o +1/2 se era recidivo semplice; interruzioni +2/3), 'abituale'
                  (artt. 102, 103, 105: base invariata, interruzioni il doppio)
        data_sentenza_primo_grado: Data della sentenza di primo grado (YYYY-MM-DD), opzionale: per i
                  fatti dal 2020 ferma la prescrizione e fa decorrere l'improcedibilità in appello
        data_sentenza_appello: Data della sentenza di appello (YYYY-MM-DD), opzionale: fa decorrere
                  l'improcedibilità in Cassazione (fatti dal 2020)
        data_impugnazione: Data di proposizione dell'impugnazione (YYYY-MM-DD), opzionale: entro il
                  31/12/2024 valgono i termini transitori di 3 anni (appello) e 1 anno e 6 mesi (Cassazione)
        aumento_effetto_speciale_pct: Aumento massimo, in percentuale, della più grave tra le altre
                  aggravanti ad effetto speciale contestate (es. 50 = fino alla metà); deve superare un
                  terzo, 0 = nessuna. Se la legge fissa per l'aggravante una pena autonoma, indicare
                  invece quel massimo in pena_massima_anni
    """
    if pena_massima_anni < 0:
        raise ValueError("pena_massima_anni non può essere negativa")
    if interruzioni_giorni < 0:
        raise ValueError("interruzioni_giorni non può essere negativo")
    if sospensioni_giorni < 0:
        raise ValueError("sospensioni_giorni non può essere negativo")

    tr = tipo_reato.strip().lower()
    if tr not in {"delitto", "contravvenzione"}:
        raise ValueError(
            "tipo_reato non valido: usare 'delitto' o 'contravvenzione'"
        )
    rec = recidiva.strip().lower()
    if rec not in _AUMENTO_INTERRUZIONE:
        raise ValueError("recidiva non valida: usare 'nessuna', 'aggravata', 'reiterata' o 'abituale'")

    dt_commissione = _parse_date(data_commissione)
    dt_primo = _parse_date(data_sentenza_primo_grado) if data_sentenza_primo_grado else None
    dt_appello = _parse_date(data_sentenza_appello) if data_sentenza_appello else None
    dt_impugnazione = _parse_date(data_impugnazione) if data_impugnazione else None
    regime = _regime_prescrizione(dt_commissione)

    if aumento_effetto_speciale_pct and aumento_effetto_speciale_pct <= 100 / 3 + 0.01:
        raise ValueError(
            "aumento_effetto_speciale_pct deve superare un terzo (33,33): sotto quella soglia l'aggravante "
            "non e' ad effetto speciale (art. 63 co. 3 c.p.) e non cambia il termine (art. 157 co. 2 c.p.)"
        )
    minimo = 6 if tr == "delitto" else 4
    frazione, frazione_descr = _AUMENTO_INTERRUZIONE[rec]
    aumenti_recidiva = _AUMENTO_BASE_RECIDIVA.get(rec, ())
    recidiva_su_contravvenzione = tr == "contravvenzione" and bool(aumenti_recidiva)
    if recidiva_su_contravvenzione:  # art. 99 c.p. concerns only intentional or preterintentional crimes
        frazione, frazione_descr = _AUMENTO_INTERRUZIONE["nessuna"]
        aumenti_recidiva = ()
    altro_aumento = aumento_effetto_speciale_pct / 100
    interrotta = interruzioni_giorni > 0

    def _calcola(aumento: float, quota: float) -> tuple[float, float, date]:
        base, totale = _termine_prescrizione(pena_massima_anni, minimo, aumento, quota if interrotta else 0)
        return base, totale, _data_prescrizione(dt_commissione, totale, sospensioni_giorni)

    # With several special circumstances only the most serious counts (art. 63 co. 4 c.p.)
    aumento_base = max((altro_aumento, *aumenti_recidiva))
    termine_base_anni, termine_con_interruzione_anni, dt_prescrizione = _calcola(aumento_base, frazione)
    aumento_interruzione_anni = termine_con_interruzione_anni - termine_base_anni
    # The two ends of what can be maintained on these data: "non prescritto" is said only before the
    # first, "prescritto" only after the second. The first leaves out what may not hold: the increase for
    # interruptions (art. 160 c.p.: the term starts again from the last act, whose date is unknown, and
    # may end before the maximum) and the recidivism, if the judge excludes it. The last counts both.
    dt_minima = _data_prescrizione(
        dt_commissione, _termine_prescrizione(pena_massima_anni, minimo, altro_aumento, 0)[1], sospensioni_giorni)

    def _calcola_massimo(aumento: float) -> date:
        totale = _termine_prescrizione(pena_massima_anni, minimo, aumento, frazione)[1]
        return _data_prescrizione(dt_commissione, totale, sospensioni_giorni)

    dt_prudente = _calcola_massimo(aumento_base)

    oggi = _clock.today()
    avvertenze = []
    if recidiva_su_contravvenzione:
        avvertenze.append(
            "La recidiva dell'art. 99 c.p. riguarda solo i delitti non colposi: per la contravvenzione non e' stata applicata."
        )
    if aumenti_recidiva:
        senza = _calcola(altro_aumento, _AUMENTO_INTERRUZIONE["nessuna"][0])[2]
        avvertenze.append(
            "Recidiva qualificata: conta come aggravante ad effetto speciale nel termine base (artt. 157 co. 2, "
            "63 co. 3 e 99 c.p.) e di nuovo nell'aumento per le interruzioni (art. 161 co. 2 c.p.). Vale solo se "
            f"il giudice la ritiene: se la esclude, la data e' {senza.isoformat()}."
        )
        if len(aumenti_recidiva) > 1 and max(altro_aumento, aumenti_recidiva[1]) != aumento_base:
            meta = _calcola(max(altro_aumento, aumenti_recidiva[1]), frazione)[2]
            avvertenze.append(
                "Recidiva reiterata: l'aumento e' di due terzi nei casi dell'art. 99 co. 2 c.p. (usato qui) e della "
                f"meta' se l'imputato era recidivo semplice (art. 99 co. 4 c.p.): in tal caso la data e' {meta.isoformat()}."
            )
        avvertenze.append(
            "Il tetto dell'art. 99 co. 6 c.p. (l'aumento non supera il cumulo delle pene precedenti) non e' applicato: "
            "il tool non conosce le condanne precedenti e tiene la data piu' lontana."
        )
    if altro_aumento and aumenti_recidiva:
        # Art. 63 co. 4 c.p.: the judge may raise further the penalty of the most serious circumstance;
        # the measure is taken at a third (art. 64 c.p.), the longest reading.
        dt_prudente = _calcola_massimo((1 + aumento_base) * 4 / 3 - 1)
        avvertenze.append(
            "Piu' aggravanti ad effetto speciale: si applica solo la piu' grave, ma il giudice puo' aumentarla ancora "
            f"(art. 63 co. 4 c.p.). Se si conta anche quell'aumento, fino a un terzo, la data puo' arrivare al {dt_prudente.isoformat()}."
        )
    if rec == "abituale":
        avvertenze.append(
            "Art. 161 co. 2 c.p., casi degli artt. 102, 103 e 105: l'aumento «del doppio» e' letto come termine "
            "raddoppiato; alla lettera potrebbe voler dire un aumento pari a due volte il termine."
        )
    if interrotta:
        avvertenze.append(
            "La data calcolata e' il termine massimo dell'art. 161 co. 2 c.p. Il termine ricomincia da ogni atto "
            f"interruttivo (art. 160 c.p.): se dopo l'ultimo sono passati {numero_it(termine_base_anni)} anni, il reato si e' prescritto "
            "prima. Il tool non conosce le date degli atti."
        )
    else:
        avvertenze.append(
            "Nessun atto interruttivo indicato. Se ce n'e' stato almeno uno (art. 160 c.p.: per esempio l'interrogatorio, "
            "la richiesta di rinvio a giudizio o il decreto di citazione) il termine puo' arrivare al "
            f"{dt_prudente.isoformat()} (art. 161 co. 2 c.p.)."
        )
    prescrizione_cessata = False
    improcedibilita = None

    if dt_commissione >= _BLOCCO_DAL:
        # Art. 161-bis c.p.: il corso della prescrizione cessa con la sentenza di primo grado
        if dt_primo is not None:
            if dt_primo <= dt_minima:
                prescrizione_cessata = True
                avvertenze.append(
                    f"Fatto dal 01/01/2020: la sentenza di primo grado del {dt_primo.isoformat()} e' "
                    "intervenuta prima della scadenza, quindi il corso della prescrizione e' cessato "
                    "definitivamente (art. 161-bis c.p.); nei gradi successivi rileva solo "
                    "l'improcedibilita' ex art. 344-bis c.p.p."
                )
            elif dt_primo <= dt_prudente:
                avvertenze.append(
                    f"La sentenza di primo grado del {dt_primo.isoformat()} cade tra la prima ({dt_minima.isoformat()}) e "
                    f"l'ultima data sostenibile ({dt_prudente.isoformat()}): se il termine era ancora aperto, il corso e' "
                    "cessato (art. 161-bis c.p.); se era gia' scaduto, il reato era prescritto. Una sentenza presuppone "
                    "di solito atti interruttivi: controllarne le date."
                )
            else:
                avvertenze.append(
                    f"La sentenza di primo grado del {dt_primo.isoformat()} e' successiva all'ultima data "
                    "sostenibile: il reato risulta prescritto prima del primo grado."
                )
        else:
            avvertenze.append(
                "Fatto dal 01/01/2020: la data calcolata vale solo fino alla sentenza di primo grado; "
                "dopo, la prescrizione non decorre piu' (art. 161-bis c.p.) e si applica "
                "l'improcedibilita' ex art. 344-bis c.p.p. Passare data_sentenza_primo_grado."
            )
        # Improcedibilita' (art. 344-bis c.p.p.): i termini decorrono dal 90° giorno successivo
        # alla scadenza del termine per il deposito della motivazione (art. 544 c.p.p.; qui il
        # termine ordinario di 15 giorni), prorogabili ex co. 4.
        transitorio = dt_impugnazione is not None and dt_impugnazione <= _TRANSITORIO_FINO_AL
        termini = {"appello": (36 if transitorio else 24), "cassazione": (18 if transitorio else 12)}
        improcedibilita = {
            "riferimento": "Art. 344-bis c.p.p. (L. 134/2021)" + ("; termini transitori art. 2 co. 5 L. 134/2021" if transitorio else ""),
            "regime_termini": "transitorio (impugnazione proposta entro il 31/12/2024)" if transitorio else "ordinario (impugnazioni dal 01/01/2025, o data di impugnazione non indicata)",
            "durata_massima_mesi": termini,
            "proroghe": "prorogabili con ordinanza motivata di 1 anno in appello e 6 mesi in Cassazione per giudizi complessi; per i reati ex art. 344-bis co. 4 le proroghe non hanno limite",
            "nota_decorrenza": "decorrenza stimata: 90° giorno dopo la scadenza del termine ordinario di 15 giorni per il deposito della motivazione (art. 544 co. 2 c.p.p.); con termini piu' lunghi o prorogati (art. 154 disp. att.) la decorrenza slitta",
        }
        if dt_primo is not None:
            decorrenza_app = dt_primo + timedelta(days=15 + 90)
            scadenza_app = _add_months(decorrenza_app, termini["appello"])
            improcedibilita["appello"] = {
                "decorrenza_stimata": decorrenza_app.isoformat(),
                "scadenza_stimata": scadenza_app.isoformat(),
                "mesi": termini["appello"],
            }
        if dt_appello is not None:
            decorrenza_cass = dt_appello + timedelta(days=15 + 90)
            scadenza_cass = _add_months(decorrenza_cass, termini["cassazione"])
            improcedibilita["cassazione"] = {
                "decorrenza_stimata": decorrenza_cass.isoformat(),
                "scadenza_stimata": scadenza_cass.isoformat(),
                "mesi": termini["cassazione"],
            }
    elif dt_commissione >= _ORLANDO_DAL and (dt_primo is None or dt_primo <= dt_prudente):
        dt_prudente = _add_months(dt_prudente, 36)
        avvertenze.append(
            "Fatto tra il 03/08/2017 e il 31/12/2019: dopo una condanna in primo grado il corso e' sospeso fino alla "
            "sentenza di appello per non oltre 18 mesi, e di altri 18 mesi al massimo dopo una condanna in appello "
            f"(art. 159 co. 2 c.p. nel testo della L. 103/2017): la data puo' arrivare al {dt_prudente.isoformat()}. "
            "Non si applica se non c'e' stata condanna prima della scadenza."
        )
    grado_ignoto = dt_commissione >= _BLOCCO_DAL and dt_primo is None
    grado_incerto = dt_commissione >= _BLOCCO_DAL and dt_primo is not None and dt_minima < dt_primo <= dt_prudente
    regime_incerto = dt_commissione < _CIRIELLI_DAL
    if regime_incerto:
        avvertenze.append(
            "Fatto anteriore alla L. 251/2005 (in vigore dall'08/12/2005): il conto usa i termini nuovi, ma per l'art. 10 "
            "di quella legge possono valere quelli precedenti, non calcolati qui: anche la data prudente puo' non essere l'ultima."
        )

    # The term is complete at the end of the day given: the first day is not counted (art. 14 c.p.)
    if prescrizione_cessata:
        esito = "prescrizione cessata"
    elif regime_incerto or grado_incerto:
        esito = "da verificare"
    elif oggi <= dt_minima:
        esito = "non prescritto"
    elif oggi <= dt_prudente or grado_ignoto:
        esito = "da verificare"
        avvertenze.append(
            f"La prima data sostenibile ({dt_minima.isoformat()}) e' passata, ma il reato non si puo' dire prescritto "
            + ("senza sapere se c'e' stata la sentenza di primo grado, e quando." if grado_ignoto
               else f"con certezza prima del {dt_prudente.isoformat()}: verificare i punti segnalati.")
        )
    else:
        esito = "prescritto"
        avvertenze.append("Prima di farlo valere controllare le voci di `non_verificato`, a cominciare dalle sospensioni.")
    prescritto = esito == "prescritto"
    non_verificato = [
        "cause di sospensione diverse dai giorni indicati (art. 159 c.p.)",
        "raddoppio dei termini per i reati dell'art. 157 co. 6 c.p.",
        "aumento della meta' per interruzione nei delitti elencati dall'art. 161 co. 2 c.p. (es. artt. 318-322-bis e 640-bis)",
        "decorrenza diversa dal giorno del fatto (reato permanente, continuato o con vittima minorenne, art. 158 c.p.)",
        "rinuncia alla prescrizione (art. 157 co. 7 c.p.)",
    ]
    non_verificato.append("pena dell'ergastolo, anche per effetto di aggravanti (art. 157 co. 8 c.p.): il reato non si prescrive")
    non_verificato.append("reati dell'art. 51 co. 3-bis e 3-quater c.p.p.: termini raddoppiati e interruzioni senza tetto (artt. 157, 160 e 161 c.p.)")
    if not interrotta:
        non_verificato.insert(0, "atti interruttivi (artt. 160 e 161 c.p.)")
    if not altro_aumento:
        non_verificato.insert(0, "altre aggravanti ad effetto speciale o con pena autonoma (art. 157 co. 2 c.p.)")
    if rec == "nessuna" and tr == "delitto":
        non_verificato.insert(0, "recidiva dell'art. 99 co. 2-4 c.p. (alza il termine base e l'aumento per interruzioni)")

    result = {
        "tipo_reato": tipo_reato,
        "pena_massima_anni": pena_massima_anni,
        "data_commissione": data_commissione,
        "regime": regime,
        "termine_base_anni": round(termine_base_anni, 2),
        "aumento_effetto_speciale_pct": round(aumento_base * 100, 2),
        "recidiva": rec,
        "aumento_massimo_interruzioni": frazione_descr,
        "aumento_interruzione_anni": round(aumento_interruzione_anni, 2),
        "termine_totale_anni": round(termine_con_interruzione_anni, 2),
        "sospensioni_giorni": sospensioni_giorni,
        "data_prescrizione": dt_prescrizione.isoformat(),
        "prima_data_sostenibile": dt_minima.isoformat(),
        "data_prudente": dt_prudente.isoformat(),
        "esito": esito,
        "prescrizione_cessata_con_primo_grado": prescrizione_cessata,
        "prescritto": prescritto,
        "giorni_alla_prescrizione": (dt_minima - oggi).days if esito == "non prescritto" else 0,
        "non_verificato": non_verificato,
        "riferimento_normativo": "Art. 157-161 c.p." + ("; art. 161-bis c.p. e art. 344-bis c.p.p." if dt_commissione >= _BLOCCO_DAL else ""),
    }
    if improcedibilita:
        result["improcedibilita"] = improcedibilita
    if avvertenze:
        result["avvertenze"] = avvertenze
    return result


@mcp.tool(tags={"calcolo", "penale"})
def pena_concordata(
    pena_base_mesi: float,
    attenuanti_generiche: bool = True,
    diminuente_rito: bool = True,
    esclusione_comma_1_bis: bool | None = None,
) -> dict:
    """Simula la pena patteggiata (art. 444 c.p.p.) con attenuanti generiche e diminuente di rito.

    Calcola la pena finale applicando -1/3 per attenuanti generiche (art. 62-bis c.p.) e
    -1/3 per la diminuente di rito del patteggiamento (art. 444 c.p.p.).
    Il patteggiamento è ammissibile se la pena finale è ≤ 5 anni (60 mesi); oltre due anni dipende anche dal reato e
    dalla recidiva (`esclusione_comma_1_bis`). `sospendibile` guarda solo alla misura della pena: `esito_patteggiamento`, `nota_sospensione` e
    `condizioni_da_verificare` dicono che cosa il tool non sa (reato, recidiva, età, precedenti).
    Per calcolare la pena base con aggravanti/attenuanti specifiche usare aumenti_riduzioni_pena.
    Vigenza: Art. 444 c.p.p. — Art. 62-bis c.p.
    Precisione: INDICATIVO (le riduzioni sono soggette a valutazione discrezionale del giudice).

    Args:
        pena_base_mesi: Pena base in mesi da cui partire (es. 36 per 3 anni; range tipico: 1-240)
        attenuanti_generiche: True per applicare attenuanti generiche art. 62-bis c.p. (-1/3 sulla pena base)
        diminuente_rito: True per applicare diminuente di rito art. 444 c.p.p. (-1/3 sulla pena dopo attenuanti)
        esclusione_comma_1_bis: True se il reato è tra quelli dell'art. 444 co. 1-bis c.p.p. o l'imputato è
            delinquente abituale, professionale, per tendenza o recidivo ex art. 99 co. 4 c.p.; False se è accertato
            che non lo è. Conta solo oltre due anni: se omesso `patteggiamento_possibile` resta vuoto (null)
    """
    if pena_base_mesi < 0:
        raise ValueError("pena_base_mesi non può essere negativa")

    pena = pena_base_mesi
    dettaglio = [{"step": "Pena base", "mesi": round(pena, 2)}]

    if attenuanti_generiche:
        riduzione = pena / 3
        pena -= riduzione
        dettaglio.append({
            "step": "Attenuanti generiche art. 62-bis c.p. (-1/3)",
            "riduzione_mesi": round(riduzione, 2),
            "mesi": round(pena, 2),
        })

    if diminuente_rito:
        riduzione = pena / 3
        pena -= riduzione
        dettaglio.append({
            "step": "Diminuente rito art. 444 c.p.p. (-1/3)",
            "riduzione_mesi": round(riduzione, 2),
            "mesi": round(pena, 2),
        })

    pena = round(max(0.0, pena), 2)
    anni = int(pena // 12)
    mesi_residui = round(pena % 12, 2)

    # Patteggiamento limits
    patteggiamento_possibile: bool | None = pena <= 60  # 5 years max
    # Art. 163 c.p.: two years; two and a half for ages 18-20 and from 70. The three years for minors
    # do not matter here: plea bargaining is excluded before the juvenile court (art. 25 D.P.R. 448/1988).
    sospendibile = True if pena <= 24 else None if pena <= 30 else False

    condizioni = []
    if not patteggiamento_possibile and not diminuente_rito and pena * 2 / 3 <= 60:
        esito_patteggiamento = (
            "da verificare: la pena supera cinque anni senza la diminuzione dell'art. 444 c.p.p.; con la riduzione fino a un "
            f"terzo scende a {numero_it(round(pena * 2 / 3, 2))} mesi e rientra nel limite"
        )
        condizioni.append(
            "Oltre due anni il patteggiamento è escluso per i delitti e i recidivi dell'art. 444 co. 1-bis c.p.p."
        )
        condizioni.append(
            "Servono il consenso delle parti, la congruità della pena e, per i delitti dell'art. 444 co. 1-ter c.p.p., la "
            "restituzione del prezzo o del profitto."
        )
    elif not patteggiamento_possibile:
        esito_patteggiamento = "non ammissibile: la pena detentiva supera cinque anni (art. 444 co. 1 c.p.p.)"
    else:
        esito_patteggiamento = "da verificare: la misura della pena lo consente"
        if pena > 24:
            condizioni.append(
                "Pena oltre due anni: patteggiamento escluso per i delitti elencati dall'art. 444 co. 1-bis c.p.p. (es. art. 51 "
                "co. 3-bis e 3-quater c.p.p., violenza sessuale) e per delinquenti abituali, professionali, per tendenza o "
                "recidivi ex art. 99 co. 4 c.p."
            )
        condizioni.append(
            "Per i delitti contro la pubblica amministrazione dell'art. 444 co. 1-ter c.p.p. serve la restituzione integrale "
            "del prezzo o del profitto."
        )
        condizioni.append("Servono il consenso delle parti e la valutazione di congruità del giudice (art. 444 co. 2 c.p.p.).")
    if sospendibile is False and not diminuente_rito and pena * 2 / 3 <= 30:
        sospendibile = None
        nota_sospensione = (
            f"Pena > 2 anni e 6 mesi senza la diminuzione dell'art. 444 c.p.p.; con la riduzione fino a un terzo scende a "
            f"{numero_it(round(pena * 2 / 3, 2))} mesi: sospensione possibile fino a 2 anni, o fino a 2 anni e 6 mesi per chi aveva tra "
            "18 e 21 anni al momento del fatto o ha compiuto 70 anni (art. 163 c.p.)"
        )
    elif sospendibile is False:
        nota_sospensione = (
            "Pena > 2 anni e 6 mesi: sospensione condizionale non applicabile a una pena patteggiata (art. 163 c.p.; il limite di "
            "tre anni vale per i minorenni, per i quali il patteggiamento è escluso, art. 25 D.P.R. 448/1988)"
        )
    elif sospendibile is None:
        nota_sospensione = (
            "Pena > 2 anni: sospensione condizionale possibile solo per chi aveva tra 18 e 21 anni al momento del fatto o ha "
            "compiuto 70 anni (fino a 2 anni e 6 mesi, art. 163 c.p.)"
        )
    else:
        nota_sospensione = (
            "Pena ≤ 2 anni: la misura della pena consente la sospensione condizionale; la decide il giudice, con i limiti "
            "dell'art. 164 c.p. (precedenti condanne, sospensioni già concesse)"
        )

    # Over two years the length of the sentence is not enough: the offence and the recidivism decide (co. 1-bis).
    # Without the reduction applied what counts is the sentence after it, and the reduction is «up to» a third.
    pena_ridotta = pena if diminuente_rito else pena * 2 / 3
    if pena_ridotta <= 60:
        patteggiamento_possibile = True
        if pena > 24 and esclusione_comma_1_bis is False:
            condizioni.pop(0)  # the line on co. 1-bis, answered by the caller
        elif pena_ridotta > 24:
            patteggiamento_possibile = False if esclusione_comma_1_bis else None
            if esclusione_comma_1_bis:
                esito_patteggiamento = (
                    "non ammissibile: oltre due anni il patteggiamento è escluso (art. 444 co. 1-bis c.p.p.)"
                )
                condizioni = []
        elif pena > 24:
            patteggiamento_possibile = None
            condizioni.insert(0, (
                ("Possibile" if esclusione_comma_1_bis else "Se ricorre l'esclusione dell'art. 444 co. 1-bis c.p.p.: possibile")
                + f" solo se la riduzione, che è FINO A un terzo, porta la pena a non più di due anni (con un terzo "
                f"pieno: {numero_it(round(pena_ridotta, 2))} mesi)."
            ))

    return {
        "esito_patteggiamento": esito_patteggiamento,
        "condizioni_da_verificare": condizioni,
        "pena_base_mesi": pena_base_mesi,
        "pena_finale_mesi": pena,
        "pena_finale_formato": f"{anni} anni e {mesi_residui} mesi" if anni else f"{mesi_residui} mesi",
        "attenuanti_generiche": attenuanti_generiche,
        "diminuente_rito": diminuente_rito,
        "patteggiamento_possibile": patteggiamento_possibile,
        "sospendibile": sospendibile,
        "nota_sospensione": nota_sospensione,
        "dettaglio": dettaglio,
        "riferimento_normativo": "Art. 444 c.p.p. — Art. 62-bis c.p.",
    }
