"""The cases where 3.0.2 only added a warning: with the missing fact the answer changes, without it the draft says so."""

import pytest

from mcp_legal_it.tools import atti_giudiziari as ag
from mcp_legal_it.tools import diritto_penale as dp
from mcp_legal_it.tools import proprieta_successioni as ps
from mcp_legal_it.tools import rivalutazioni_istat as ri
from mcp_legal_it.tools import tassi_interessi as ti


def _f(tool):
    return getattr(tool, "fn", tool)


PRECETTO = {"creditore": "Alfa", "debitore": "Beta", "titolo_esecutivo": "ordinanza di convalida", "importo_capitale": 0}


def test_precetto_di_rilascio_ordina_il_rilascio():
    r = _f(ag.atto_di_precetto)(**PRECETTO, spese=500, tipo="rilascio", beni="appartamento in Roma, via X 1",
                                termine_titolo="31/03/2027")
    testo = r["testo"]
    assert "di rilasciare" in testo and "appartamento in Roma, via X 1" in testo and "31/03/2027" in testo
    assert testo.index("di rilasciare") < testo.index("di pagare")
    assert "500,00" in testo and "605" in r["riferimento_normativo"]


def test_precetto_di_consegna_senza_somme_ne_beni():
    r = _f(ag.atto_di_precetto)(**PRECETTO, tipo="consegna")
    assert "di consegnare" in r["testo"] and "di pagare" not in r["testo"]
    assert "[DA COMPLETARE: descrizione sommaria" in r["testo"]
    assert "descrizione sommaria" in r["da_verificare_prima_della_notifica"][0]
    assert any("termine_titolo" in v for v in r["da_verificare_prima_della_notifica"])


def test_precetto_di_pagamento_dice_che_non_ordina_il_rilascio():
    senza = _f(ag.atto_di_precetto)(**PRECETTO, spese=500)
    assert "intima SOLO il pagamento" in senza["testo"]
    assert "tipo='rilascio'" in senza["da_verificare_prima_della_notifica"][0]
    detto = _f(ag.atto_di_precetto)(**PRECETTO, spese=500, tipo="pagamento")
    assert "intima SOLO" not in detto["testo"]


@pytest.mark.parametrize("extra", [{"tipo": "sfratto"}, {"beni": "un'auto"}, {"tipo": "pagamento", "termine_titolo": "x"},
                                   {"tipo": "rilascio", "spese": -1}])
def test_precetto_rifiuta_argomenti_incoerenti(extra):
    assert "errore" in _f(ag.atto_di_precetto)(**PRECETTO, **extra)


SOLLECITO = {"creditore": "Alfa", "debitore": "Mario Rossi", "importo": 10000, "data_scadenza": "2025-12-31",
             "data_sollecito": "2026-12-31"}


def test_sollecito_a_un_consumatore_usa_il_saggio_legale():
    r = _f(ag.sollecito_pagamento)(**SOLLECITO, rapporto="non_commerciale")
    legale = _f(ti.interessi_legali)(capitale=10000, data_inizio="2025-12-31", data_fine="2026-12-31")
    assert r["calcoli"]["interessi_mora"] == pytest.approx(legale["totale_interessi"], abs=0.01)
    assert "40,00" not in r["testo_lettera"] and "231/2002" not in r["testo_lettera"]
    assert "DA VERIFICARE" not in r["testo_lettera"]


def test_sollecito_senza_rapporto_porta_l_avviso_nella_lettera():
    r = _f(ag.sollecito_pagamento)(**SOLLECITO)
    assert r["testo_lettera"].startswith("[DA VERIFICARE PRIMA DELL'INVIO")
    c = _f(ag.sollecito_pagamento)(**SOLLECITO, rapporto="commerciale")
    assert c["testo_lettera"].startswith("Egr.") and "da_verificare_prima_dell_invio" not in c
    assert c["calcoli"] == r["calcoli"]
    assert "errore" in _f(ag.sollecito_pagamento)(**SOLLECITO, rapporto="privato")


@pytest.mark.parametrize("tipo", ["generale", "speciale", "appello"])
def test_ogni_procura_esclude_la_cassazione(tipo):
    r = _f(ag.procura_alle_liti)("Alfa", "Bianchi", "BNCMRA80A01H501U", "Roma", "credito", tipo=tipo)
    assert "escluso il ricorso per cassazione" in r["testo"]


@pytest.mark.parametrize("base, diminuente, escluso, atteso", [
    (63, True, None, None), (63, True, False, True), (63, True, True, False),
    (42, True, True, True),       # 18.67 months: co. 1-bis does not matter
    (45, False, True, True),      # 30 months, 20 after the reduction
    (90, False, True, False),     # 60 months, 40 after the reduction
    (200, True, False, False),    # over five years
])
def test_patteggiamento_oltre_due_anni(base, diminuente, escluso, atteso):
    r = _f(dp.pena_concordata)(base, diminuente_rito=diminuente, esclusione_comma_1_bis=escluso)
    assert r["patteggiamento_possibile"] is atteso
    if escluso is False:
        assert not any("1-bis" in c for c in r["condizioni_da_verificare"])


def test_affitti_brevi():
    f = _f(ps.cedolare_secca)
    assert f(10000, "brevi", unita_individuata=True)["cedolare_secca"] == {"aliquota_pct": 21.0, "imposta": 2100.0}
    assert f(10000, "brevi", unita_individuata=False)["cedolare_secca"]["imposta"] == 2600.0
    aperta = f(10000, "brevi")
    assert aperta["cedolare_secca"]["imposta"] == 2600.0 and aperta["cedolare_unita_individuata"]["imposta"] == 2100.0
    # 23% marginal: 2,375 euro of IRPEF, between 2,100 and 2,600
    assert f(10000, "brevi", irpef_marginale=23)["opzione_conveniente"].startswith("da verificare")


def test_istat_con_cedolare_secca():
    base = {"data_stipula": "2024-01-01", "data_adeguamento": "2025-01-01"}
    lettera = {"locatore": "A", "conduttore": "B", "indirizzo_immobile": "Roma", "canone_attuale": 800, **base}
    assert "cedolare secca" in _f(ri.adeguamento_canone_locazione)(9600, **base, cedolare_secca=True)["errore"]
    assert "cedolare secca" in _f(ri.lettera_adeguamento_canone)(**lettera, cedolare_secca=True)["errore"]
    aperta = _f(ri.lettera_adeguamento_canone)(**lettera)
    assert aperta["lettera"].startswith("[DA VERIFICARE PRIMA DELL'INVIO")
    chiusa = _f(ri.lettera_adeguamento_canone)(**lettera, cedolare_secca=False)
    assert chiusa["lettera"].startswith("Egr.") and chiusa["canone_nuovo"] == aperta["canone_nuovo"]
    assert not any("cedolare" in v for v in chiusa["da_verificare_prima_dell_invio"])


def test_maggior_danno_delle_sezioni_unite():
    # 2023: legal rate 5%, 365 days from 31/12/2022
    f, periodo = _f(ti.calcolo_maggior_danno), {"data_inizio": "2022-12-31", "data_fine": "2023-12-31"}
    r = f(10000, **periodo, rendimento_titoli_stato_pct=6)
    assert (r["interessi_legali"], r["rendimento_titoli_stato"], r["maggior_danno"]) == (500.0, 600.0, 100.0)
    assert r["totale_dovuto"] == 10600.0
    basso = f(10000, **periodo, rendimento_titoli_stato_pct=3)
    assert basso["maggior_danno"] == 0 and basso["totale_dovuto"] == 10500.0
    assert "criterio_da_non_usare_in_giudizio" in f(10000, **periodo)
