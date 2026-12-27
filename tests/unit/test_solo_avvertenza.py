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
    assert "entro il termine fissato dal titolo esecutivo (31/03/2027)" in testo and "non prima" not in testo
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
    assert c["testo_lettera"].startswith("Egr.") and len(c["da_verificare_prima_dell_invio"]) == 1
    assert "da_verificare_prima_dell_invio" not in _f(ag.sollecito_pagamento)(
        **SOLLECITO, rapporto="commerciale", data_contratto="2024-01-01")
    assert c["calcoli"] == r["calcoli"]
    assert "errore" in _f(ag.sollecito_pagamento)(**SOLLECITO, rapporto="privato")


@pytest.mark.parametrize("tipo", ["generale", "speciale", "appello"])
def test_ogni_procura_esclude_la_cassazione(tipo):
    r = _f(ag.procura_alle_liti)("Alfa", "Bianchi", "BNCMRA80A01H501U", "Roma", "credito", tipo=tipo)
    assert "escluso il ricorso per cassazione" in r["testo"]


@pytest.mark.parametrize("base, diminuente, escluso, atteso", [
    (63, True, None, None), (63, True, False, True), (63, True, True, False),
    (42, True, True, True),       # 18.67 months: co. 1-bis does not matter
    (45, False, True, None),      # 30 months, 20 with a full third: the reduction is «up to» a third
    (45, False, False, True), (99, False, False, True), (99, False, None, None),  # 66 months, 44 after the reduction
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


def test_maggior_danno_delle_sezioni_unite_anno_per_anno():
    f = _f(ti.calcolo_maggior_danno)
    biennio = {"data_inizio": "2021-12-31", "data_fine": "2023-12-31"}
    r = f(10000, **biennio, rendimenti_titoli_stato={"2022": 2.0, "2023": 3.3})  # legal rate 1.25% and 5%
    assert [a["maggior_danno"] for a in r["per_anno"]] == [75.0, 0]
    assert (r["interessi_legali"], r["maggior_danno"], r["totale_dovuto"]) == (625.0, 75.0, 10700.0)
    assert "criterio_da_non_usare_in_giudizio" in f(10000, **biennio)


@pytest.mark.parametrize("fine, dati, parola", [
    ("2023-12-31", {"2022": 2.0}, "2023"), ("2022-12-31", {"2022": 240}, "plausibile"),
    ("2022-12-31", {"2022": float("nan")}, "plausibile"), ("2099-12-31", {"2022": 2.0}, "Saggio legale"),
])
def test_maggior_danno_rifiuta_dati_mancanti_o_non_plausibili(fine, dati, parola):
    r = _f(ti.calcolo_maggior_danno)(10000, "2021-12-31", fine, rendimenti_titoli_stato=dati)
    assert parola in r["errore"]


def test_argomenti_ignorati_in_silenzio_sono_rifiutati():
    assert "errore" in _f(ag.sollecito_pagamento)(**SOLLECITO, rapporto="non_commerciale", data_contratto="2024-01-01")
    assert "errore" in _f(ps.cedolare_secca)(10000, "libero", unita_individuata=True)
    assert "365" in _f(ag.procura_alle_liti)("A", "B", "C", "Roma", "credito", tipo="cassazione")["errore"]


def test_tasso_pattuito_tra_imprese_non_toglie_i_40_euro():
    f = _f(ag.sollecito_pagamento)
    assert "40,00" in f(**SOLLECITO, tasso_mora=5, rapporto="commerciale")["testo_lettera"]
    assert "40,00" not in f(**SOLLECITO, tasso_mora=5, rapporto="commerciale", data_contratto="2012-01-01")["testo_lettera"]
    assert "40,00" not in f(**SOLLECITO, tasso_mora=5, rapporto="non_commerciale")["testo_lettera"]


@pytest.mark.parametrize("unita", [None, True, False])
def test_affitti_brevi_ricordano_il_limite_di_due_appartamenti(unita):
    assert any("due appartamenti" in c for c in _f(ps.cedolare_secca)(10000, "brevi", unita_individuata=unita)["condizioni_da_verificare"])


def test_il_catalogo_manda_alla_procura_solo_tipi_accettati():
    from mcp_legal_it.tools.modelli_atti import _CATALOGO

    voci = {k: v for k, v in _CATALOGO.items() if isinstance(v, dict) and v.get("routing", {}).get("tool") == "procura_alle_liti"}
    assert len(voci) == 7 and "procura_incarico_professionale" not in voci
    for nome, voce in voci.items():
        r = _f(ag.procura_alle_liti)("A", "B", "C", "Roma", "credito", **voce["routing"]["parametri_fissi"])
        assert "testo" in r, nome


def test_tasso_pattuito_senza_rapporto_dice_dei_40_euro():
    avvisi = _f(ag.sollecito_pagamento)(**SOLLECITO, tasso_mora=5)["da_verificare_prima_dell_invio"]
    assert any("40 euro" in a and "rapporto='commerciale'" in a for a in avvisi)
    vecchio = _f(ag.sollecito_pagamento)(**SOLLECITO, tasso_mora=5, data_contratto="2012-01-01")
    assert not any("40 euro" in a for a in vecchio["da_verificare_prima_dell_invio"])


def test_la_riduzione_fino_a_un_terzo_conta_solo_se_ricorre_l_esclusione():
    prima = lambda e: _f(dp.pena_concordata)(45, diminuente_rito=False, esclusione_comma_1_bis=e)["condizioni_da_verificare"][0]
    assert prima(None).startswith("Se ricorre l'esclusione") and prima(True).startswith("Possibile solo se")
