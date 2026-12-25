"""Terms recomputed by hand from the statute, found by the blind double check of 25 December 2026.

- Dismissal (art. 6 L. 604/1966): the 60 days are a forfeiture term. The holiday rule of art. 2963 co. 3
  c.c. is written for limitation and art. 2964 does not say whether it covers forfeiture: a term ending on
  a holiday keeps the prudent date and warns, and a challenge sent on the next working day is a doubt, not
  a forfeiture. The later terms do the same: they move only if they are procedural (art. 155 co. 4-5 c.p.c.).
- Limitation of offences (art. 157 co. 2 c.p.): aggravating circumstances "ad effetto speciale" (over a
  third, art. 63 co. 3 c.p.) raise the base term by their maximum increase; qualified recidivism
  (art. 99 co. 2 and 4 c.p.) is one of them, on top of its effect on interruptions (art. 161 co. 2 c.p.).
"""

import pytest

from mcp_legal_it.tools import diritto_lavoro, diritto_penale


def _call(modulo, nome, **kw):
    fn = getattr(modulo, nome)
    return getattr(fn, "fn", fn)(**kw)


def _lic(**kw):
    return _call(diritto_lavoro, "scadenze_licenziamento", **kw)


def _pres(**kw):
    return _call(diritto_penale, "prescrizione_reato", **kw)


class TestLicenziamento:
    def test_sixtieth_day_on_a_sunday_is_a_doubt_not_a_forfeiture(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2026-10-05")
        r = _lic(data_licenziamento="2026-08-05", data_impugnazione="2026-10-05")
        s = r["scadenze"]["impugnazione_stragiudiziale"]
        assert (s["data"], s["data_se_prorogata_per_festivo"]) == ("2026-10-04", "2026-10-05")
        assert s["stato"].startswith("DUBBIO")
        assert any(a.startswith("DUBBIO") for a in r["avvertimenti"])
        assert not any("inviata oltre" in a for a in r["avvertimenti"])
        aperta = _lic(data_licenziamento="2026-08-05")["scadenze"]["impugnazione_stragiudiziale"]
        assert "impugnare subito" in aperta["stato"]

    def test_the_day_after_the_moved_term_is_late(self):
        r = _lic(data_licenziamento="2026-08-05", data_impugnazione="2026-10-06")
        assert any("inviata oltre" in a for a in r["avvertimenti"])

    @pytest.mark.parametrize("licenziamento,data,prorogata", [
        ("2026-03-02", "2026-05-01", "2026-05-02"),  # Friday 1 May -> Saturday: Saturday is not a holiday
        ("2026-10-27", "2026-12-26", "2026-12-28"),  # Saturday 26 December (holiday), then Sunday
        ("2026-04-03", "2026-06-02", "2026-06-03"),
        ("2026-03-10", "2026-05-09", None),          # an ordinary Saturday does not move
    ])
    def test_holidays_and_saturdays(self, licenziamento, data, prorogata):
        s = _lic(data_licenziamento=licenziamento)["scadenze"]["impugnazione_stragiudiziale"]
        assert (s["data"], s.get("data_se_prorogata_per_festivo")) == (data, prorogata)

    @pytest.mark.parametrize("kw,voce,data,limite", [
        # Sunday 30 May 2027, Saturday 16 January 2027, Sunday 29 November 2026 from the refusal
        (dict(data_licenziamento="2026-10-27", data_impugnazione="2026-12-01"), "deposito_ricorso", "2027-05-30", "2027-05-31"),
        (dict(data_licenziamento="2026-07-15", data_impugnazione="2026-07-20"), "deposito_ricorso", "2027-01-16", "2027-01-18"),
        (dict(data_licenziamento="2026-07-15", data_impugnazione="2026-07-20", data_rifiuto_conciliazione="2026-09-30"),
         "post_conciliazione", "2026-11-29", "2026-11-30"),
    ])
    def test_filing_terms_keep_the_prudent_date_and_warn(self, monkeypatch, kw, voce, data, limite):
        monkeypatch.setenv("LEGAL_TODAY", limite)
        r = _lic(**kw)
        s = r["scadenze"][voce]
        assert (s["data"], s["data_se_termine_processuale"]) == (data, limite)
        assert s["stato"].startswith("DUBBIO")
        assert not any("già scaduto" in a for a in r["avvertimenti"])
        avviso = next(a for a in r["avvertimenti"] if a.startswith("DUBBIO") and data in a)
        assert ("richiesta di conciliazione no" in avviso) is (voce == "deposito_ricorso")
        assert not any("{" in a for a in r["avvertimenti"])

    def test_filing_term_counts_a_challenge_sent_on_the_extended_day(self, monkeypatch):
        # 60th day Sunday 4 October 2026; a challenge of the 5th leads to Saturday 3, then Monday 5 April 2027
        monkeypatch.setenv("LEGAL_TODAY", "2027-04-05")
        r = _lic(data_licenziamento="2026-08-05")
        s = r["scadenze"]["deposito_ricorso"]
        assert s["data"] == "2027-04-02" and "data_se_termine_processuale" not in s  # a Friday
        assert s["stato"].startswith("DUBBIO")
        avviso = next(a for a in r["avvertimenti"] if a.startswith("I 180 giorni"))
        assert "2027-04-03" in avviso and "2027-04-05" in avviso
        assert not any("cade di sabato (2027-04-02)" in a for a in r["avvertimenti"])
        assert not any("già scaduto" in a for a in r["avvertimenti"])

    def test_the_240_days_are_not_silently_moved(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
        assert any("2026-12-26" in a for a in _lic(data_licenziamento="2026-04-30")["avvertimenti"])

    def test_filing_term_is_over_after_the_doubtful_days(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2027-01-19")
        r = _lic(data_licenziamento="2026-07-15", data_impugnazione="2026-07-20")
        assert r["scadenze"]["deposito_ricorso"]["stato"].startswith("SCADUTA")

    def test_refusal_term_replaces_the_180_days(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
        r = _lic(data_licenziamento="2026-02-01", data_impugnazione="2026-02-10",
                 data_rifiuto_conciliazione="2026-11-30")
        assert not any("già scaduto" in a for a in r["avvertimenti"])
        assert r["scadenze"]["deposito_ricorso"]["stato"].startswith("rispettata se")
        assert r["scadenze"]["post_conciliazione"]["data"] == "2027-01-29"

    def test_refusal_term_is_not_hidden_by_the_saturday_warning(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2026-10-20")
        r = _lic(data_licenziamento="2026-07-15", data_impugnazione="2026-07-20",
                 data_rifiuto_conciliazione="2026-09-30")
        assert r["scadenze"]["post_conciliazione"]["data"] == "2026-11-29"
        assert not any("2027-01-16" in a for a in r["avvertimenti"])

    def test_late_challenge_does_not_show_a_filing_term(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
        r = _lic(data_licenziamento="2026-03-02", data_impugnazione="2026-07-01")
        stato = r["scadenze"]["deposito_ricorso"]["stato"]
        assert "non operano" in stato and "2026-10-28" in stato
        assert r["scadenze"]["deposito_ricorso"]["data"] is None
        r = _lic(data_licenziamento="2026-06-15", data_impugnazione="2026-09-01", data_rifiuto_conciliazione="2026-11-30")
        assert "incapace" in r["scadenze"]["post_conciliazione"]["stato"]

    def test_challenge_before_the_dismissal_is_refused(self):
        with pytest.raises(ValueError, match="precedere"):
            _lic(data_licenziamento="2026-08-05", data_impugnazione="2026-07-01")
        with pytest.raises(ValueError, match="precedere"):
            _lic(data_licenziamento="2026-08-05", data_rifiuto_conciliazione="2026-08-01")

    def test_a_timely_challenge_is_not_expired(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
        r = _lic(data_licenziamento="2026-08-05", data_impugnazione="2026-08-10")
        assert r["scadenze"]["impugnazione_stragiudiziale"]["stato"].startswith("RISPETTATA")

    def test_incapable_worker_is_mentioned(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
        assert any("111/2025" in a and "240" in a for a in _lic(data_licenziamento="2026-08-05")["avvertimenti"])


class TestPrescrizioneRecidiva:
    def test_aggravata_raises_base_and_interruption(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
        r = _pres(pena_massima_anni=6, data_commissione="2016-03-01", interruzioni_giorni=1, recidiva="aggravata")
        assert (r["termine_base_anni"], r["termine_totale_anni"]) == (9, 13.5)
        assert r["data_prescrizione"] == "2029-09-01" and r["prescritto"] is False
        assert any("2023-09-01" in a for a in r["avvertenze"])

    def test_reiterata_uses_two_thirds_and_shows_the_half(self):
        r = _pres(pena_massima_anni=6, data_commissione="2015-05-10", interruzioni_giorni=1, recidiva="reiterata")
        assert r["termine_base_anni"] == 10 and r["data_prescrizione"] == "2032-01-10"
        assert any("2030-05-10" in a for a in r["avvertenze"])

    def test_the_six_year_minimum_applies_after_the_increase(self):
        r = _pres(pena_massima_anni=3, data_commissione="2016-03-01", recidiva="aggravata")
        assert r["termine_base_anni"] == 6

    @pytest.mark.parametrize("recidiva,totale", [("nessuna", 7.5), ("abituale", 12)])
    def test_other_states_leave_the_base_alone(self, recidiva, totale):
        r = _pres(pena_massima_anni=6, data_commissione="2015-05-10", interruzioni_giorni=1, recidiva=recidiva)
        assert (r["termine_base_anni"], r["termine_totale_anni"]) == (6, totale)

    def test_contravention_has_no_recidivism(self):
        r = _pres(pena_massima_anni=2, data_commissione="2016-03-01", tipo_reato="contravvenzione", recidiva="aggravata")
        assert r["termine_base_anni"] == 4 and any("art. 99" in a for a in r["avvertenze"])

    def test_other_special_circumstance_raises_the_base(self):
        r = _pres(pena_massima_anni=8, data_commissione="2016-03-01", aumento_effetto_speciale_pct=50)
        assert r["termine_base_anni"] == 12

    def test_ordinary_circumstance_is_refused(self):
        with pytest.raises(ValueError, match="un terzo"):
            _pres(pena_massima_anni=8, data_commissione="2016-03-01", aumento_effetto_speciale_pct=33.33)

    def test_only_the_most_serious_counts_and_the_longest_date_is_shown(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2024-01-02")
        r = _pres(pena_massima_anni=6, data_commissione="2012-01-01", recidiva="aggravata", aumento_effetto_speciale_pct=100)
        assert r["termine_base_anni"] == 12 and r["data_prescrizione"] == "2024-01-01"
        assert r["data_prudente"] == "2036-01-01"  # 6 x 2 x 4/3 = 16 years, + 1/2 for interruptions = 24
        assert r["esito"] == "da verificare" and r["prescritto"] is False

    def test_thirty_years_cap(self):
        r = _pres(pena_massima_anni=24, data_commissione="2016-03-01", recidiva="reiterata")
        assert r["termine_base_anni"] == 30

    def test_orlando_facts_are_not_flatly_time_barred(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
        r = _pres(pena_massima_anni=5, data_commissione="2018-03-01")
        assert r["data_prescrizione"] == "2024-03-01" and r["data_prudente"] == "2028-09-01"
        assert r["esito"] == "da verificare" and r["prescritto"] is False
        # a judgment presupposes interrupting acts: with them the term was still open on that day
        r = _pres(pena_massima_anni=5, data_commissione="2018-03-01", data_sentenza_primo_grado="2024-06-01")
        assert r["esito"] == "da verificare" and r["data_prudente"] == "2028-09-01"
        # after the last date with interruptions it cannot suspend a term already over
        r = _pres(pena_massima_anni=5, data_commissione="2018-03-01", data_sentenza_primo_grado="2025-10-01")
        assert r["esito"] == "prescritto" and r["data_prudente"] == "2025-09-01"

    def test_facts_from_2020_need_the_first_instance_date(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
        assert _pres(pena_massima_anni=5, data_commissione="2020-03-01")["esito"] == "da verificare"
        r = _pres(pena_massima_anni=5, data_commissione="2020-03-01", data_sentenza_primo_grado="2023-01-10")
        assert r["esito"] == "prescrizione cessata"
        r = _pres(pena_massima_anni=5, data_commissione="2020-03-01", data_sentenza_primo_grado="2026-06-01")
        assert r["esito"] == "da verificare" and r["data_prudente"] == "2027-09-01"

    def test_unknown_interruptions_are_never_a_flat_answer(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
        r = _pres(pena_massima_anni=8, data_commissione="2017-01-01")
        assert (r["esito"], r["prescritto"], r["data_prudente"]) == ("da verificare", False, "2027-01-01")

    def test_the_last_day_is_still_open(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2024-12-25")
        kw = dict(pena_massima_anni=6, data_commissione="2017-06-25", interruzioni_giorni=1)
        assert _pres(**kw)["esito"] == "da verificare"
        monkeypatch.setenv("LEGAL_TODAY", "2023-06-25")
        r = _pres(**kw)  # six years without counting the increase: the first day it may be over is the next
        assert r["esito"] == "non prescritto" and r["giorni_alla_prescrizione"] == 0
        monkeypatch.setenv("LEGAL_TODAY", "2024-12-26")
        assert _pres(**kw)["esito"] == "prescritto"

    def test_reiterata_between_the_half_and_the_two_thirds(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
        r = _pres(pena_massima_anni=6, data_commissione="2011-01-01", interruzioni_giorni=1, recidiva="reiterata")
        assert r["esito"] == "da verificare" and any("2026-01-01" in a for a in r["avvertenze"])

    def test_known_interruptions_do_not_make_the_maximum_certain(self, monkeypatch):
        # art. 160 c.p.: with a single act on 1 January 2018 the offence is time-barred from 1 January 2026
        monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
        r = _pres(pena_massima_anni=8, data_commissione="2017-01-01", interruzioni_giorni=1)
        assert (r["esito"], r["prima_data_sostenibile"], r["data_prudente"]) == ("da verificare", "2025-01-01", "2027-01-01")
        r = _pres(pena_massima_anni=5, data_commissione="2020-03-01", interruzioni_giorni=1,
                  data_sentenza_primo_grado="2026-06-01")
        assert r["esito"] == "da verificare" and r["prescrizione_cessata_con_primo_grado"] is False

    def test_recidivism_may_be_excluded_by_the_judge(self, monkeypatch):
        monkeypatch.setenv("LEGAL_TODAY", "2026-12-25")
        r = _pres(pena_massima_anni=6, data_commissione="2016-03-01", interruzioni_giorni=1, recidiva="aggravata")
        assert r["esito"] == "da verificare" and r["data_prescrizione"] == "2029-09-01"

    def test_facts_before_the_2005_reform_are_flagged(self):
        r = _pres(pena_massima_anni=10, data_commissione="2004-06-01", interruzioni_giorni=1)
        assert r["esito"] == "da verificare" and any("251/2005" in a for a in r["avvertenze"])


def test_company_deadline_on_a_midweek_holiday_is_flagged():
    from mcp_legal_it.tools import diritto_societario
    # 120 days from 1 January 2026 end on Friday 1 May
    r = _call(diritto_societario, "scadenze_societarie", data_chiusura_esercizio="2026-01-01")
    assert r["scadenze"]["termine_approvazione_bilancio"]["festivo"] == "Festa dei Lavoratori"
    assert any("termine_approvazione_bilancio" in a and "festivo" in a for a in r["avvertenze"])


def test_siblings_only_leave_the_whole_estate_disposable():
    from mcp_legal_it.tools import proprieta_successioni
    r = _call(proprieta_successioni, "calcolo_eredita", massa_ereditaria=300000,
              eredi={"coniuge": False, "figli": 0, "ascendenti": False, "fratelli": 2})
    assert r["quota_disponibile"] == 300000 and r["percentuale_disponibile"] == "100.0%"


def test_invoice_total_is_before_the_withholding():
    from mcp_legal_it.tools import fatturazione_avvocati
    r = _call(fatturazione_avvocati, "fattura_avvocato", imponibile=1000)
    assert (r["totale_fattura"], r["netto_a_pagare"]) == (1268.8, 1068.8)
    r = _call(fatturazione_avvocati, "fattura_avvocato", imponibile=1000, regime="forfettario")
    assert r["totale_fattura"] == r["netto_a_pagare"] == 1042
