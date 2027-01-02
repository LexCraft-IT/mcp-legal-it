# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed
- `verifica_usura`: average rates and limits of the first quarter of 2027, from the decree of 23 December 2026 (GU n. 303
  of 31 December 2026, 26A06782). The quarters of 2026 are unchanged.
- Late-payment interest, first half of 2027: the ECB rate in force on 1 January is 2.90%, read on the ECB Data Portal; the
  rate stays 10.90%.
- `calcolo_usufrutto`: coefficients of 2027 at the legal rate of 3.40%, from the decree of 17 December 2026 (GU n. 303 of
  31 December 2026, 26A06806), for deeds, successions and gifts from 1 January 2027. Those of 2026 stay for `anno: 2026`.
  The prospetto stops at 99 years: from 100 on the tool says so instead of giving a figure.
- `pensione_reversibilita` and `pignoramento_stipendio` (pensions): minimum treatment of 8,208.59 euro a year and social
  allowance of 563.72 euro a month for 2027, provisional, from INPS circular 134 of 30 December 2026.
- From 2027 the answers cite the testi unici that apply (D.Lgs. 117/2026, 33/2025, 173/2024) for deductions, instalments, late
  payment and cedolare secca; the amounts are the same. New notices from L. 242/2026 and d.l. 244/2026: application for legal
  aid, terms of the first-home relief, social contributions owed by public bodies.
- `cedolare_secca`: contracts signed in 2027 (art. 1 co. 23 L. 242/2026): 5% at an agreed rent, 1% with a tenant under 36, and
  the new `negozio` type for C/1 shops, 21% or 10% in the chief towns of the metropolitan cities. New optional `anno_stipula`,
  `conduttore_under_36`, `citta_metropolitana`; the exclusions of the law are listed. Older contracts are unchanged.
- IRPEF of 2027: the second bracket (33%) runs up to 55,000 euro, for that year only (art. 1 co. 29 L. 242/2026, GU n. 302 of
  30 December 2026). It applies to `calcolo_irpef` and `calcolo_tfr`, and to `costo_lavoro`, which
  refuses 2027 until the INPS circulars of the year are out; the years up to 2026 are unchanged.
- `regime_forfettario`: from 2027 the limit is 100,000 euro for income tax, while for VAT it stays 85,000 (art. 1 co. 30-31
  L. 242/2026). The optional `anno` asks for a past year. An invoice under the regime says when VAT may be due.
- FOI index without tobacco through November 2026: 105.1 (base 2025=100), +5.2% on 12 months and +6.2% on 24, from the
  ISTAT notice in GU n. 299 of 24 December 2026 (26A06674).

### Fixed
- Registration tax, inheritance and gift tax, usufrutto: the notice of a corrective decree still to come is gone. The decree
  is out (D.Lgs. 243/2026, GU n. 302 of 30 December 2026) and changes no rate, allowance, threshold or date used here.

### Security
- Pillow 13.1.0, which fixes GHSA-rr9w-vmjp-9cg9 and other defects in opening and saving images: the temporary exception of
  the vulnerability check is removed (#221).
- **`calcolo_usufrutto` gives no figure from 100 years of age on, for 2026 too.** Earlier versions applied a coefficient of 2
  that is not in the official prospetto (D.Lgs. 139/2024, annex 1), which stops at 99 years, as the one of 2027 does. Check
  again any value of an usufrutto or of a bare ownership worked out for a person of 100 or more.

## [3.0.3] - 2026-12-27

### Added
- `atto_di_precetto` drafts the precetto for delivery or release (art. 605 c.p.c.) with the optional `tipo`, `beni` and
  `termine_titolo`.
- `sollecito_pagamento` takes an optional `rapporto`: `non_commerciale` applies the legal rate and leaves out the 40 euro.
- `calcolo_maggior_danno` takes the optional `rendimenti_titoli_stato`, one yield per year, and then applies the criterion
  of Cass. SU 19499/2008. `cedolare_secca` takes `unita_individuata` (short lets at 21%), `adeguamento_canone_locazione` and
  `lettera_adeguamento_canone` take `cedolare_secca`, `pena_concordata` takes `esclusione_comma_1_bis`.

### Fixed
- **`leggi_sentenza` says when the text of a Cassazione decision is cut at the source.** Many texts of the public archive
  stop before the end, some before the outcome, and the Dispositivo field is cut at the same point. The answer says so
  first and last, tells the model not to infer the outcome and links the court's PDF (the official search only, when the text shows that a
  name is hidden). A search result marks a short
  operative part that is cut. In the library `leggi_decisione` adds the warning `testo_incompleto`.
- **Where 3.0.2 only added a warning, the answer changes once the missing fact is given;** without it the warning is
  in the draft or among the points to check. A precetto for payment says that it does not order a delivery or a
  release; the reminder at the commercial rate and the rent letter open with a line to check and remove. With cedolare
  secca the rent increase is refused. `patteggiamento_possibile` is null between two and five years when the offence
  and the recidivism are not known. Every `procura_alle_liti` excludes the Cassazione, and an unknown `tipo` is
  refused; five types of the catalogue sent one: four now send `speciale`, the professional engagement no longer uses
  this tool. Short lets recall the limit of two flats (art. 1 co. 595 L. 178/2020).
- `atto_di_precetto` refuses negative amounts. An agreed rate between businesses no longer leaves out the 40 euro when
  `rapporto="commerciale"`. `cedolare_secca` no longer advises IRPEF for short lets when the choice depends on the
  rate. `pena_concordata` looks at the sentence after the reduction when it was not applied. The catalogue says what
  to take out of the drafts it routes to.

## [3.0.2] - 2026-12-25

### Changed
- **The four TAR / Consiglio di Stato tools are suspended.** Since 24 December 2026 the portal answers 403 to
  automated searches, and its robots.txt excludes the search form's addresses. `cerca_giurisprudenza_amministrativa`,
  `giurisprudenza_amm_su_norma`, `ultimi_provvedimenti_amm` and `leggi_provvedimento_amm` keep their names and
  arguments, send nothing, and answer with the link to the official search, to open in a browser. The unified search
  reports the source as not consulted, and so does the weekly digest. The library functions answer `errore_fonte`.
  The citation gate no longer asks to read those decisions with the suspended tools.
- **The three trademark tools are suspended.** Asked once under the program's own name, TMview answered «Request
  Rejected»: the search had worked only by posing as a browser. `cerca_marchi`, `leggi_marchio` and
  `verifica_anteriorita_marchio` keep their names and arguments, send nothing, and answer with the link to the
  official page, saying that no check on the name was made.
- **Garante, CONSOB, Gazzetta Ufficiale, Cassazione and Corte costituzionale are asked under the program's own name**
  (`LegalIT/<version>` and the project's address), no longer as if by a browser. A test refuses a browser's name in
  any new client; the remaining ones move one source at a time.
- **A site that answers 403 is left alone for five minutes** (not for the Corte dei conti and suppliers' sites), and the answer says so with the link to its
  official page, instead of being asked again at every question. `verifica_citazioni` no longer reports a norm as
  «non trovata» when Normattiva refused the request. In the library a 403 is no longer `errore_fonte`:
  it is `fonte_non_raggiungibile` for decisions and `verifica_non_disponibile` for norms. CONSOB is asked at most once every 3 seconds, as its robots.txt says.
- The clients of the suspended sources (TAR / Consiglio di Stato, TMview) carry the program's own name instead of a browser's, for when reading resumes.

### Added
- `valutazione_data_breach` takes an optional `dati_incomprensibili`; `scadenze_licenziamento` and
  `scadenze_societarie` take the optional `accetta_precisione`, because they now read the table of holidays.
- `fattura_professionista` takes an optional `prestazione_sanitaria`: for psychologists and doctors it says whether the
  service is exempt from IVA (art. 10 no. 18 DPR 633/1972). Not given, the service is treated as health care and the
  answer says so.
- `relata_notifica_pec` takes an optional `materia="penale"`: the relata of art. 56-bis disp. att. c.p.p., with the
  list of the required items not given and a warning that an appeal is filed, not sent by PEC.

### Fixed
- **`prescrizione_reato`: qualified recidivism now raises the base term too.** Artt. 157 co. 2, 63 co. 3 and 99 c.p.: a
  circumstance that adds more than a third counts in the term itself, not only in the increase for interruptions. With a
  six-year maximum, interruptions and art. 99 co. 2 the term is 13 years and 6 months, not 9: the tool could say
  «prescritto» years too early. New optional `aumento_effetto_speciale_pct` for the other circumstances of that kind.
  The answer now has `esito`, «prescritto» only after the last date that can be maintained and «non prescritto» only
  up to the first (`prima_data_sostenibile`, `data_prudente`); in between it is «da verificare». Interrupting acts not
  given, a conviction for facts of 2017-2019, the first-instance judgment for facts from 2020 and facts before L. 251/2005
  count as doubts; `non_verificato` lists the rest. `prescritto` follows `esito`. The first date leaves out recidivism and the increase for
  interruptions, since the term starts again from the last act (art. 160 c.p.) and the tool does not know its date.
  **Check again every «prescritto» obtained so far, and every date obtained with `recidiva` set to `aggravata` or
  `reiterata`.**
- **`scadenze_licenziamento` no longer calls out of time a challenge sent on the first working day after a sixtieth day
  that is a Sunday or a holiday.** The extension of art. 2963 co. 3 c.c. is written for limitation, and the law does not say
  whether it covers this forfeiture: the answer keeps the sixtieth day as the prudent date and reports the doubt. The same for
  the later terms of 180 and 60 days when they end on a Saturday or a holiday: they move only if they are procedural terms
  (art. 155 co. 4-5 c.p.c.). A timely challenge reads «rispettata», the 180 days are no longer called expired when the refusal
  of conciliation is given, and a late or missing challenge mentions the incapable worker's 240 days (Corte cost. 111/2025).
- `fattura_avvocato`: `totale_fattura` is the invoice total (fee, CPA and VAT); it repeated `netto_a_pagare`, which was
  and stays right. `calcolo_eredita`: with siblings only, the whole estate is disposable (art. 536 c.c.), not zero.
- **Answers no longer state as certain what depends on something the tool was not told.** `pena_concordata`: over two years
  the plea bargain is excluded for the offences and the recidivists of art. 444 co. 1-bis c.p.p., and the suspended
  sentence reaches 30 months by age (art. 163 c.p.). `tasso_alcolemico`: below 0.5 g/l novice, under-21 and
  professional drivers are still fined (art. 186-bis). `prescrizione_diritti`: interruptions, longer terms when the act is
  an offence (art. 2947 co. 3 c.c.), presumptive terms. `concordato_preventivo`: the percentage is not enough, the external
  contribution and the liquidation value are listed. `soglie_organo_controllo_srl`: two years below the limits do not
  end an obligation (art. 2477 co. 3 c.c.). `valutazione_data_breach`: encrypted data depend on the key.
  `termini_separazione_divorzio`: the judgment or the approval of the separation is needed too. `assegno_unico`:
  conditions from 18 to 21. `test_crisi_impresa`: signals without data were not assessed.
  `obbligo_nomina` and `sospendibile` may now be null instead of false.
- **`valutazione_data_breach` read «dati non cifrati» as encryption** and excluded the communication to the people
  concerned. No wording of a measure excludes it any more, not even «cifratura AES-256»: art. 34(3)(a) GDPR applies only if the
  data are unintelligible to whoever has them, which the caller states with the new optional `dati_incomprensibili=True`.
  The notification to the Garante (art. 33) is assessed apart. **Check again any assessment where the measures mentioned
  encryption.**
- **The privacy documents report a free text, they no longer build a statement on it.** DPO, transfers to third countries,
  automated decisions and sub-processors appear under a neutral heading with the caller's words: «trasferimenti: nessuno» no
  longer becomes a transfer. In `genera_informativa_privacy` a plain «nessuno» or «n/d» is an empty field, and the
  answer says so; «da verificare» is a point to complete. `genera_dpa` authorises only
  the sub-processors identified by name in the list. `genera_dpia` says that the residual risk assumes measures already adopted;
  `"adottata": false` in a measure leaves it out. `genera_notifica_data_breach` needs an e-mail or a phone number for the contact.
  `analisi_base_giuridica` does not choose a basis from a word denied next to it, and says when the text has a denial.
  `calcolo_sanzione_gdpr` counts only the mitigating factors of its table (`non_contati` lists the others).
- `verifica_dpa_fornitore`: a page must state at least two duties of art. 28(3) to pass for an agreement of its own, the usual
  ways of saying that there is none are read, and `avvertenza` says to open and read the document before leaving out the
  appointment.
- `decurtazione_punti_patente`: for red light, seat belt, right of way and collision for lack of distance the licence is
  suspended from the second violation in two years, not from the first; short suspension of art. 218-ter, art. 222 for
  serious injuries and the current fine for driving uninsured added.
- `scadenze_societarie` flags midweek holidays too, not only Saturdays and Sundays.
- **`relata_pec_penale` no longer leads to the wrong act.** It spoke of «opposizione, impugnazione», which the defence
  files and does not serve, and sent to a relata under L. 53/1994, which does not cover criminal matters (art. 1). It now
  gives the relata of art. 56-bis and says that an appeal sent by PEC is inadmissible where telematic filing is
  mandatory (art. 3 D.M. 217/2023; Cass. pen. 29757/2026, 31244/2026 and 44447/2026). The criminal-law agent says so too.
- READMEs: the category tables add up to the 233 tools exposed by default (`stato_server` was not counted; the
  plugin's table also lacked `storia_norma`), the installation guide is described as the Claude Code guide it is,
  and the plugin archive names the script that builds it.
- **Installation guide and privacy page: the fonts are served from the site.** They came from Google Fonts, which
  received the IP address of every reader.

Every calculator never tried before was recomputed blind from the law (243 cases), and the drafts were read against the
law by someone who had not seen the code.
- **Flat-rate coefficients of seven ATECO codes** follow annex 4 of L. 190/2014: letting of own property was 40%
  instead of 86%, nurseries 67% instead of 78%, vehicle repair 67% instead of 40%; also 01, 25, 77 and 79.
- **`fattura_professionista`**: ENPAP is 2% until 31/12/2026 and 4% from 2027 (it was 5%), CIPAG 5% (it was 4%), and doctors charge no ENPAM contribution. Health services carried 22% IVA: they are exempt.
- **`note_iscrizione_ruolo`** read any unknown rite as an ordinary case: an eviction got the full contributo instead of
  half. Unknown values are now refused with the list; `sfratto`, `cognizione` and `decreto_ingiuntivo` are understood.
- **`calcolo_maggior_danno`** says that the FOI comparison is an estimate, not the criterion of Cass. SU 19499/2008.
- **`sollecito_pagamento`, `cedolare_secca`, `sfratto_morosita`, `interessi_tasso_fisso`, `calcolo_surroga_mutuo`,
  `adeguamento_canone_locazione`, `quorum_assembleari`, `compenso_occ`, `compenso_mediatore_familiare`,
  `rivalutazione_tfr`, `spese_trasferta_avvocati`** state the facts the answer rests on and that were not asked.
  The amounts do not change: a payment reminder still carries the commercial rate and the 40 euro, not due by a consumer.
- `lettera_adeguamento_canone` writes no letter when the index falls: it announced a lower rent.
- `risarcimento_inail`: the daily pay of temporary disability is a sixth of the week (artt. 116-117 DPR 1124/1965).
- `rendimento_bot` and `rendimento_btp` refuse a quote per 100 given as an amount: they answered thousands per cent.
- `verifica_partita_iva` accepts the IT prefix; `cerca_codice_tributo` matches the words in any order;
  `danno_parentale` accepts cohabitants; `decodifica_codice_fiscale` says when the century is open or the code invalid.
- **Court drafts**: `atto_di_precetto` is refused without a sum, asks for the transcription of the title and for the act
  that made a payment order enforceable (art. 654 co. 2 c.p.c.), and no longer says that the opposition to enforcement has
  no time limit (art. 615 co. 2 c.p.c.). A precetto for delivery or eviction is not supported: with a sum, the draft
  still only demands payment;
  `procura_alle_liti` excludes the Cassazione; `relata_notifica_pec` does not certify an address taken from a source
  that is not a public register; `note_trattazione_scritta` flags a term under fifteen days.
- **Privacy documents** no longer state agreements, durations, suppliers or places nobody gave; the video surveillance
  notice stops at the monitoring of workers and at private places; `genera_dpia` never drops the text of a risk.
- **Catalogue of deeds**: 45 types state the terms and requirements whose loss is final (constitution of the opponent,
  grounds of appeal, registration of attachments, forty-five days for the sale) and no longer say that the old rules on
  certified copies apply to the cases pending on 28/02/2023. `termine_efficacia_titolo` said that the title loses effect:
  it is the precetto (art. 481 c.p.c.); `istanza_esecutorieta` added ten days that no rule provides.

### Security
- pypdf 7.2.0 in the plugin's lock (CVE-2026-150312: a crafted PDF could take too much memory). Only the bar
  council's code of conduct is read with it, from the council's own site.

## [3.0.1] - 2026-12-22

### Fixed
- **`tassazione_atti`: conciliation records up to 51.645,69 euro are exempt** (art. 9 co. 9 L. 488/1999; from
  2027 note IV to art. 8 of the new tariffa, 51.646). The tool charged 3%, or the rate of the transfer.
- **Yearly figures no longer outlive their year in silence.** `assegno_unico`, `fattura_enasarco`,
  `ricevuta_prestazione_occasionale`, `pensione_reversibilita` and `pignoramento_stipendio` had the amounts of
  2026 in the code and would have gone on using them from 1 January 2027. They are now in tables with an end
  date (`assegno_unico`, `enasarco_limiti`, `inps_occasionali`, `inps_pensioni`): once it has passed the tool
  refuses, or answers with a warning where part of the result still stands (the Enasarco rate, the 20%
  withholding). A salary garnishment, or a survivor's pension with no income to cumulate, does not depend on
  those amounts and keeps answering.
- **A year the table does not have is refused, whatever day it is.** `calcolo_irpef` with `anno_fiscale=2027`
  and `calcolo_tfr` with `anno_cessazione=2027` applied the brackets of 2026. Conversely a year the table
  covers (2026 asked in 2027) no longer carries the «PERIODO SCADUTO» warning. New state
  `periodo_non_coperto` in `avvisi_dati`.
- `fattura_enasarco` and `ricevuta_prestazione_occasionale` keep `anno=2026` as default for the 3.x series:
  from 2027 an answer for a past year says so in `avvertenza`.
- **`accetta_precisione` takes only ESATTO, INDICATIVO or STIMATO.** An invented value was reported back as
  accepted; it is now an error that lists the valid ones.
- **The biological damage table has an end date.** The art. 139 amounts are revalued every year from April;
  from 1 September 2027, without the new decree, the three tools that use them warn.
- `calcolo_tfr` for a year before 2024 says that the brackets applied are not those of that year;
  `pensione_reversibilita` refuses a year before 2024 when the reduction depends on it.
- `scripts/refresh_data.py` moves the end date of the default-interest table with the semester it adds, and
  checks a semester entered ahead against the ECB instead of taking it for granted.

### Added
- **Default interest of the first half of 2027: 10,90%** (ECB 2,90%, in force from 23 December 2026).
- `assegno_unico` takes an optional `anno`.
- **The testo unico of registration tax (D.Lgs. 123/2025) from 1 January 2027.** `imposte_compravendita`,
  `imposta_registro_locazioni`, `tassazione_atti` and `costi_costituzione` refused from that day; they now apply
  and cite it. Rates and fixed amounts, read in the annexed tariffa and in D.Lgs. 141/2026, are the same.
  `imposte_successione`, which went on citing the abrogated D.Lgs. 346/1990, follows the same date.
- **`calcolo_usufrutto` takes the year of the deed or of the opening of the succession (`anno`).** The
  coefficients of 2026 stay available for those; 2027 is refused until the MEF decree is out.
- `tests/unit/test_dati_annuali.py`: every tool reading a periodic table is called past its end and must refuse
  or warn; a yearly figure written in the code fails the suite.

## [3.0.0] - 2026-12-22

3.0 is 2.17.0 plus the work below. Every 2.x change from 2.13.0 to 2.17.0 is
included (the benchmark corrections of 2.15.x, paged reading of long texts with
`da_carattere`, the `cite_law` guard against an article the act does not have,
the `Regime: PREVIGENTE` flag, the directory-ready plugin, TEGM Q4 2026…) and is
described in those sections, not repeated here. Upgrading from 2.x:
[`docs/migration/2.x-to-3.0.md`](../docs/migration/2.x-to-3.0.md).

### Added
- **Stable names and arguments for the whole 3.x series.** `tests/unit/test_stable_surface.py` holds the
  tools, their arguments, types, defaults and accepted values to `tests/fixtures/surface/3.x.json`: only new
  tools and new optional arguments can be added before 4.0.
- **`LEGAL_TOOLS`: the tools to expose, by name**, for an application whose user picks them one by one. It
  replaces the profile. Unknown names are ignored and reported on stderr; none known, the server does not start.
- **Legal interest rate of 2027: 3,40%** (DM MEF 14 December 2026, GU n. 291 of 15 December 2026, 26A06595).
- **`interessi_acconti` chooses the rate (#202).** `saggio="1284_co4"` applies the legal rate up to
  `data_domanda` and the art. 1284 co. 4 c.c. rate from the day after, with the art. 1194 c.c. imputation
  of the part payments running across both; `saggio="mora_commerciale"` applies D.Lgs. 231/2002, with `contratto_ante_2013` as in `interessi_mora`. The
  default is unchanged. The precetto model says when the co. 4 rate may be used: only if the title grants it.
- **`MCP_OUTPUT_DIR` chooses the folder of the generated documents.** Created private to the user; an
  existing one is tightened to 0700. PDFs in a chosen folder are never cleaned up.
- **«legge cambiaria» and «legge assegni» (#209).** Both names («l. camb.», «l. ass.», «legge sull'assegno»…)
  and «r.d. 1669/1933», «r.d. 1736/1933» now reach the annexed law, not the two articles of the decree.
  Normattiva dates the first 5 December 1933.
- **`docs/future-projects.md`** collects the work put off (#196, #197, what is left of #177).
- **Daily new-version notice in the `.mcpb` (LI-096).** Who installs the Claude Desktop extension
  by hand now learns when a newer stable release is out. With `LEGAL_UPDATE_CHECK=on` the server
  asks GitHub (`api.github.com`, `releases/latest`) at most once a day, with a generic User-Agent
  and nothing about the user or their queries, and when the running version is older (a
  `3.0.0-beta.5` is older than `3.0.0`) it says so, in Italian with a link to the release page, in
  the server instructions and on stderr, never in a tool answer (LI-045). Startup waits at most 2
  seconds for the check; a check that does not answer in time finishes in the background for the
  next start. A network failure, a timeout, a rate limit or a bad payload produce no notice and no
  message. The day and the result live in `MCP_CACHE_DIR/update_check.json` (declared in
  `docs/cache-inventory.md`); with `LEGAL_CACHE=off` nothing is written and the check runs once per
  start. Off by default: only `dxt/manifest.json` turns it on, through the `user_config` boolean
  «Avviso di nuova versione» (default true) that a Claude Desktop user switches off in the
  extension settings. `api.github.com` joins the allowlist (`_egress.py`, `SECURITY.md`) and the
  privacy notice describes the connection.
- **Sigle and nicknames of testi unici and laws, second pass (G-440).** «TUED» / «T.U.E.D.» (testo
  unico edilizia, so «art. 36-bis TUED» reads), «TUEs» / «TUEspr» (espropri), «TUSG» and «T.U. spese
  di giustizia» (d.P.R. 115/2002), «TUDA» (d.P.R. 445/2000), «T.U. accise» (d.lgs. 504/1995), «TULD»
  (d.P.R. 43/1973, repealed), «TUSMA» (d.lgs. 208/2021), «TUSMAR» (d.lgs. 177/2005), «TUOM» (d.P.R.
  90/2010), «TUIMM», «TUStup», «TU ambiente» / «TUAmb», «St. lav.», «L.F.», «l. proc. amm.», «cod.
  ass.», «cod. priv.», «codice Urbani» / «CBCP», «legge Madia», «legge Balduzzi», «decreto
  whistleblowing», «decreto dignità», «decreto Salva Casa»; every identity checked on Normattiva.
  Names more than one act answers are refused on purpose with «nome ambiguo» and no near-miss
  suggestion (`NOMI_AMBIGUI`): «TUS» («TUIVA» and «T.U. registro» were refused here too, until
  the date rule of LI-086 below), «T.U. rinnovabili», «decreto FER» / «CER»,
  «decreto trasparenza», «decreto Semplificazioni», «riforma Cartabia», «S.L.», «TUI»,
  «L.P.A.», «cod. app.» (three codes, 2006, 2016, 2023), the short «testo unico dei servizi di media
  audiovisivi» (2021 or 2005). «TUE» stays the Treaty on European Union.
- **The act types of the Luogotenenze and of the Capo provvisorio dello Stato (G-440).** Decreti
  luogotenenziali («D.Lgt.», «d. lgt.»), decreti del Capo provvisorio dello Stato («D.C.P.S.») and
  decreti legislativi del Capo provvisorio dello Stato («D.Lgs.C.P.S.»), with the URN kinds
  Normattiva's own exports give them, each checked against its page's heading; `risolvi_atto` dates
  them from the heading (`INDICATIVO`, as the d.lgs.lgt.). «legge Basevi» is the D.Lgs.C.P.S. 14
  dicembre 1947, n. 1577. Cited as another type («d.lgs. 1577/1947», «r.d.lgs. 512/1946») the act
  stays refused, and the refusal names it. A year the type cannot bear (a D.Lgt. outside 1915-1919
  and 1944-1946, the two Luogotenenze, or a D.C.P.S. or D.Lgs.C.P.S. outside 1946-1948) names no
  act.
- **Act spellings from an external citation corpus (G-440).** EU regulations by name: «MAR» (also «Regolamento
  MAR», «Regolamento europeo sugli abusi di mercato»), «MiCAR», «MiFIR», «Regolamento Prospetto»,
  «Regolamento DLT», «CSDR», «Regolamento SAFE», «Regolamento sull'IA»; any «Regolamento <nickname>»
  whose nickname is already an EU regulation of the table («Regolamento DORA», «Regolamento eIDAS»),
  never a «regolamento condominiale» or a directive. «MAR» is never read from a date's «mar.».
  Testi unici written «t.u. …» («t.u. edilizia», «T.U. bancario»), more spellings of the codes
  («codice della crisi e dell'insolvenza», «cod. contratti pubblici», «preleggi al codice civile»,
  «Costituzione italiana»), «Codice Rosso» (l. 69/2019), «Legge Capitali» (l. 21/2024), and the act
  type «regio decreto legislativo» / «r.d.lgs.», which `api.risolvi_atto` now dates from the page's
  title (`TIPI_ATTO_VERIFICATI`, `ESATTO`). Declared uncovered sources, each with its identity
  and no near-miss suggestion: the Consob regulations Emittenti (delibera 11971/1999), OPC (17221)
  and Mercati (20249); the CEDU and its Protocols 1, 4 and 7 (not served from the 1955 law: its text
  is the original one, renumbered since); the Carta sociale europea and the treaties of Aarhus,
  ICCPR, the Convention on the Rights of the Child, CEDAW and MARPOL. The citation gate flags them;
  a «protocollo d'intesa» or a «regolamento condominiale» stays out.
- **CCD2 and the testo unico della giustizia tributaria by name (G-440).** «CCD2», «CCD 2», «CCD II»
  resolve to dir. (UE) 2023/2225; «testo unico della giustizia tributaria», «TU giustizia tributaria»,
  «TUGT» resolve to the annex of d.lgs. 175/2024 (part :1). The «Norme integrative per i giudizi
  davanti alla Corte costituzionale», a deliberation Normattiva does not publish, are a declared
  uncovered source: `cite_law` says so without suggesting a nearby act, and the citation gate
  flags them as out of coverage.
- **The codice deontologico forense in `cite_law`**, read live from the consolidated PDF
  the Consiglio nazionale forense publishes (the code is a CNF act: Normattiva and Brocardi
  do not carry it). `"art. 68 codice deontologico forense"`, `"art. 25-bis NCDF"`
  resolve («CDF» does not: it may be the Carta dei diritti fondamentali);
  `fetch_law_article` and `verifica_citazioni` read it too.
  - **What is served.** The article in force, its commi and letters, and the CNF's own
    notes on each amendment (deliberation, Gazzetta, date in force, often the previous
    text) as `note_aggiornamento`; their marks stay in the text («riscossione⁽³⁾.»), so
    the reader sees which comma each note is about. Grade `INDICATIVO`, with the notice
    that the deliberations published in the Gazzetta Ufficiale are authentic (art. 3 c. 4
    l. 247/2012). `versione="originale"`/`"futura"`, the index, the whole act, the PDF
    download, `storia_norma` and Brocardi are refused with a pointer to `cite_law`.
  - **Untrusted input.** The PDF is read only from the CNF's host, up to 10 MB and 150
    pages, text only (`lib/cnf`). The extraction stops itself past 50,000 text runs,
    2 million characters or 30 s, checked at every run and every page (the 2026 edition:
    1,770 runs, half a second); past 35 s the call gives up, though a stall inside pypdf
    between two runs cannot be stopped and its thread runs on. The reading checks itself:
    the document must name itself as the code, headings must be in order, the index must
    list exactly the body's articles with the same headings, every note mark must have its
    one note, a bold line must be an upper-case title, a note may go on only at the head
    of the next page's notes (below that page's text, never a running header), text set
    apart from an article is not taken as its own, the last article may go on to a new
    page only mid-sentence or with its next comma (an annex or a signature after it is
    refused), and no line may fall outside the shapes the code uses. Anything else is a
    refusal (`verifica_non_disponibile`, said again for ten minutes without a new
    download), never another article's text.
  - **Provenance and cache.** New host `www.consiglionazionaleforense.it` (`_egress.py`,
    `SECURITY.md`), dataset `cnf` in `fonti_consultate`; the code read is kept a day in
    `cnf_codice_deontologico/` (`docs/cache-inventory.md`). New dependency:
    `pypdf>=7.0` (BSD-3-Clause; locked at 7.0.0, no known advisory — the DoS fixes on
    malformed PDFs end at 6.21.4).
  - **Not in force yet.** The CNF may publish an amended text before it comes into force
    (sixty days after the Gazzetta): when the page's «in vigore dal» date is later than
    today, the article is served as `not_in_force` with `upcoming.valid_from`, and
    `verifica_citazioni` answers «non in vigore»; a date the page does not give readably
    is said in a notice.
  - **Offline test on the real layout.** `tests/fixtures/cnf/runs.json.gz` keeps the text
    runs of the CNF's 2026 PDF (regenerated by `scripts/cnf_runs_fixture.py`), so the
    suite reads the real typography, not only PDFs built for the tests.
  - **Citation gate.** The codice deontologico forense is no longer an uncovered source:
    a `cite_law` of its article covers the citation (other professions' codes, and «CDF»
    or «c.d.f.», still are).
- **`storia_norma`: an article's history as an MCP tool** (#115; 235 tools). A thin
  wrapper (ADR-001) over `api.modifiche_articolo`: `storia_norma(riferimento, dal, al,
  max_versioni=20, formato="testo"|"json")`.
  - **Text.** One table, one row per version: the window in force (GG/MM/AAAA) and the
    amendments that produced it, grouped by amending act as Normattiva words it. The
    first line gives the number of versions, whether the history is complete and the
    grade (`ESATTO` only with the whole history). The library's avvisi sit above the
    table, in its order: a version not in force yet, the ceiling reached, versions left
    unread after a failure (ask again), the `data_gu` fallback. With `dal`/`al` only the
    versions that came into force in the period are listed.
  - **JSON.** `come_dict(ModificheArticolo)`, as `cite_law(formato="json")` does.
  - **Citation.** The same resolver as `cite_law`: an act it cannot identify is refused
    with the nearest names, never guessed. EU acts, whole acts and annex articles are
    refused (`non_supportata`).
  - **Says what it is not.** The description and every answer say that vigenza is not
    applicability: a text in force may not apply to an earlier fact.
  - **Tags and profiles.** `normativa` plus the new area `vigenza`, so it is in every
    profile that has `normativa` (sinistro, credito, penale, normativa, privacy,
    redattore, cowork). It writes only the Normattiva caches: among the cache-only
    writers (`readOnlyHint: false`, open world).
  - **Tests.** Unit tests on the recorded pages of art. 2-ter d.lgs. 196/2003, art.
    64-bis CCII, art. 612-bis c.p. (the rest of its pages captured for this), art. 1
    d.P.R. 131/1986 and art. 2740 c.c.; a polite serial live test (23 requests).
- **`LEGAL_IT_GATE_SKIP_PATHS`: folders whose sessions the citation gate
  skips.** A list of absolute folders (separated by `:` on macOS/Linux, `;` on
  Windows, or by commas): a session whose `cwd` (from the hook input, else the
  process's) is one of them or inside one ends the Stop/SubagentStop hook at
  once, so software-development sessions under, say, `~/CODE` are not gated
  while legal work elsewhere still is. It is a deny-list: a folder not listed
  stays gated, relative entries are ignored, and `/a/CODE2` is not inside
  `/a/CODE`. Brings upstream the lane separation a local 2.9.0 patch had, which
  2.16.1 no longer carried.
- **The citation gate reads VisuaLex's dossier** (`omnilex_crea_dossier`, VisuaLex
  1.10.7 and later). The dossier verifies each reference and decision it is given
  against the sources, so they count as read.
  - **What is credited.** The `riferimenti` and `sentenze` given to the tool, under any
    connector prefix (`mcp__<connector>__omnilex_crea_dossier`, or the bare name), less the
    lines its answer lists in `non_entrate` (compared byte for byte, as VisuaLex echoes
    them). A `sentenze` line counts only when it names exactly one decision: VisuaLex
    reads one per line.
  - **When unsure, nothing.** Lists that are not arrays, a malformed `non_entrate` item
    and an `in_sospeso` value other than «norme» or «sentenze» credit nothing.
  - **When the answer has `errore`.** The lists named in `in_sospeso` («norme»,
    «sentenze») are not credited. An `errore` without `in_sospeso`, from a VisuaLex before
    1.10.7, credits nothing.
  - **Never whole.** VisuaLex verifies the article and drops the comma clause; for an
    article Normattiva splits it enters part 1 (commi 1-100). So after a partial
    `cite_law`, a comma outside the parts read is still asked for.
  - **Known limit.** A VisuaLex dossier verifies the article, not the comma: for an article
    split into parts, a comma outside the first part may be credited if no `cite_law` read
    it. To be tightened when VisuaLex keys the parts.
  - **Both readers.** The server's and the hook's fallback read the dossier's lines with
    the readers they already have; the tests run every case with both. The fallback knows
    the Cassazione only, so it credits no `sentenze` line with two numbers/years («Cass.
    n. 100/2020 richiamata da Corte cost. n. 238/2014»), where the server sees two
    decisions.
  - **Server instructions.** One line: «Se crei un dossier con VisuaLex, non verificare
    prima i riferimenti con questi strumenti».
- **`api.modifiche_articolo(riferimento, *, dal=None, al=None, max_versioni=20)`:
  an article's versions and the amendments that produced them.** It returns a
  `ModificheArticolo` with:
  - `versioni` (`VersioneArticolo`: `version_number`, `valid_from`, `valid_to`,
    VisuaLex's keys);
  - `modifiche` (`Modifica`: the amending act as an `AttoModificante`, `tipo`,
    `disposizione`, `parti`, `in_vigore_dal`, `versione`, `data_gu`, `precisione`,
    `testo`);
  - `completa`, `precisione`, `avvisi` and `versioni_non_lette`.
  - **Source.** Normattiva gives each version of an article its own page and its own
    update table, and the table of version *k* lists the amendments that produced it.
    So `in_vigore_dal` is read from that version's window, not deduced from the
    Gazzetta date, and is `ESATTO`.
  - **Filters.** `dal`/`al` are inclusive and filter on `in_vigore_dal`, never on
    `data_gu`. Where the window cannot be read, the `data_gu` fallback is `INDICATIVO`,
    with an avviso.
  - **Walk.** Newest version first, at most `max_versioni` versions, at most
    2·`max_versioni` requests (2V for V versions).
  - **Never filling a gap.** A version that cannot be read (429, 5xx, an error or session
    page) stops the walk: `completa=False` and an avviso naming the versions to ask again.
    An unreadable article page is `verifica_non_disponibile`, never «not found» and never
    «no amendments».
  - **What it shows.**
    - A decree-law and its conversion law stay two amendments; only identical rows
      within one table are merged.
    - A version Normattiva already serves but that is not in force yet (art. 1 d.P.R.
      131/1986, abrogated from 2027) has its future `in_vigore_dal` and an avviso.
    - A code's article is read in the code.
    - An act without an article, or an article without a number, is `non_supportata`.
    - Version 1's table is the article's whole history: only its row introducing the
      article is taken, so the act that introduced it is version 1's `Modifica`
      (d.lgs. 101/2018 for art. 2-ter d.lgs. 196/2003).
    - An empty table, the page of another version, a page without the update links
      are never taken for complete.
  - **Cache.** Past versions are kept 90 days through `_cache.py`
    (`normattiva_aggiornamenti/`, declared in the cache inventory). The article page
    and the current version are read every time.
  - Documented in `docs/api.md` §3.
- **`api.risolvi_atto(tipo_atto, numero_atto, anno_o_data)`: an act's full date
  and NIR URN.** One call per act, from the act's own Normattiva page (never its
  art. 1). It returns an `AttoRisolto`: `data` («1993-09-01»), `urn`, `url`,
  `precisione` and `esito`, in the new closed vocabulary `EsitoAtto`.
  - **Precisione.** The date is `ESATTO` when the page's title names this act's
    type, year and number, for the eight types the new constant
    `api.TIPI_ATTO_VERIFICATI` declares (legge, d.lgs., d.l., d.P.R., r.d., r.d.l.,
    r.d.lgs., l. cost.). VisuaLex's title reader knows one more, the bare «decreto»,
    which this constant leaves out. It is
    `INDICATIVO` when it comes from the page's ELI date (DPCM, decreto ministeriale).
  - **Esiti.**
    - A full date whose day is not the act's is `ambiguo`, with the act Normattiva
      has under that type, year and number. It never comes from a year alone.
    - Another act's page is `atto_non_trovato`.
    - EU acts and codici are `non_supportata`.
  - **Error page.** Normattiva serves one error page for an act it does not
    have and for a page asked without a session (byte-identical on 29 Oct). So
    that page is `atto_non_trovato` only when a known act (L. 241/1990, asked by
    its year as every act is) reads right after it; otherwise it is
    `fonte_non_raggiungibile`. The residual risk is documented: within five minutes
    of a successful check, a session error on one act's page reads as missing.
  - **Transient failures.** These are `fonte_non_raggiungibile`, never `trovato`
    without a date, and neither they nor their page are kept (only a page with a
    date is kept):
    - a 429, 403 or 5xx;
    - a network error;
    - an expired session or a maintenance page;
    - any other answer without an act, such as a WAF's empty 202;
    - a shared read whose first caller was cancelled.

    Any other HTTP error is `errore_fonte`, which is transient too.
  - **Cache parity.** A cached answer equals the live one but for `fonti=None`.
    The date file follows `MCP_CACHE_DIR` and `LEGAL_CACHE=off`.
  - **Cost.** One request per act, plus one for the check on the error page.
    The check is shared by concurrent calls, and its answer is kept five minutes
    (success) or one minute (failure). None from the disk cache of act dates
    (`act_dates.json`). Concurrent calls for one act share one request. The
    library's Normattiva limits apply: 3 in flight, 0.5 s apart, documented in
    `docs/api.md`.
  - Documented in `docs/api.md` §3. The batch form stays planned (§6).
- **The sigle of VisuaLex's source convention**: «cod.
  post.» and «c.g.c.» name their codes, and an annex of a code's decree with a
  sigla of its own reads as that code and annex, as VisuaLex keys it: «art. 1
  disp. att. c.p.a.» is the c.p.a.'s decree at annex 3 (`;104:3~art1`, `allegato`
  `"3"`), never the c.p.a. Also `disp. trans.` and `disp. coord. c.p.a.`, `disp.
  att.` and `disp. trans. c.g.c.`, `reg. nav. mar.`; a sigla of more than one word
  is read however dotted or spaced («disp att cpa», «cod nav», «disp.att.c.c.»).
  «1° settembre 1993» is read as the first of the month. Every label of the
  convention with a Normattiva identity reads back to it, three known exceptions
  aside (`tests/unit/test_sigle_convenzione.py`, adapted from VisuaLex's tests).
- **`verifica_citazioni` says a coming repeal or amendment.** An article in force
  today with a later version already published stays «verificata», and the note
  adds «abrogato con effetto dal …» or «modificato con effetto dal …» (art. 3
  d.P.R. 131/1986, repealed from 1 January 2027).
- **An EU act's index, tree and recitals** (`api`). `indice_atto` and
  `albero_atto` now answer for EU regulations, directives and treaties: VisuaLex's
  EU tree reader (`lib/visualex/eurlex_tree.py`) on the page of the text in force,
  the same page the articles are read from (one request, kept a day), with
  `consolidato` saying which text it is. A key keeps its ordinal («Articolo 15 bis»
  is `15-bis`), and a heading an amending act quotes is not one of its articles.
  The new `api.considerando(atto)` gives every recital, VisuaLex's
  `/fetch_recitals`: `{number, text}` from the Official Journal page (a consolidation,
  which has no preamble, is refused before any request). A page with articles but no
  rubriche (dir. 2002/58's legacy page) is `testo_assente` with an `errore`, never an
  empty «trovato».
- **ANAC acts** (#51): `cerca_atti_anac`, `leggi_atto_anac` and
  `ultimi_atti_anac` search the acts of the Autorità Nazionale Anticorruzione
  (delibere, pareri di precontenzioso and sulla normativa, linee guida, bandi
  tipo, comunicati del Presidente, regolamenti…) on www.anticorruzione.it's
  public «Consulta i documenti» search, newest first, by type and year (the
  portal's own «Anno» filter). An act is read by the reference the search
  returns or by type, number and year (the number searched within the type
  and the year: one result for delibera 444/2025): its
  particulars (year, topic, category, type, recipients), subject, «Riferimenti
  normativi», «Parole chiave» and the link to the official PDF. The full text is
  published only in that PDF and is not extracted. A page the client cannot
  read is an error, never «no results». New host `www.anticorruzione.it`
  (robots.txt allows every agent); the open-data portal refuses automated
  requests and is not used. New authority tag `anac`, in the `normativa`
  profile.
- **Corte dei conti: deliberazioni of the control sections** (#51, LI-054):
  `cerca_deliberazioni_corte_conti` (by words, number, year and section),
  `leggi_deliberazione_corte_conti` (by the id the search returns, such as
  `SRCCAM/29/2025/PREV`, or by number, year and section: a number several
  sections used is listed, never picked) and `ultime_deliberazioni_corte_conti`
  read the Court's banca dati. The answer gives the section, number, dates,
  outcome, president, rapporteur, recipients, subject, the full text as the
  banca dati holds it (25,000 characters per answer, `da_carattere` for the
  rest) and the public link to the official PDF. The search service runs on the
  Court's vendor's host and asks for the HTTP Basic pair the site's public
  configuration hands every visitor: the client reads that configuration at
  runtime, keeps the pair in memory only, re-reads it once when refused, and
  never writes it to code, logs, disk caches, error messages or the replay tapes
  (`scripts/replay_mcp_outputs.py` scrubs the recorded configuration; a test
  records a tape and checks it). One request at a time, 1 s apart, and at most
  5 documents per search, the public service's own limit (it answers an empty
  204 from 6). The sentenze of the jurisdictional sections are not covered: the
  public service counts them but returns none. New hosts
  `banchedati.corteconti.it` and `corteconti-iit.almawave.cloud`, new court tag
  `giurisprudenza_conti`; 234 tools.
- **EU consolidated versions** (`api`): `riferimento_da_parametri(...,
  celex_consolidated="02002L0058-20091219")` and `NormaDati.celex_consolidated`
  (VisuaLex's key, last in the dataclass) ask for the text of an EU regulation or
  directive as amended, instead of the Official Journal text. The CELEX must have
  the shape and be the act's own; the text is VisuaLex's reader on CELLAR's copy of
  the consolidated page: no «▼M2» markers, one line per lettered point, «14 bis»
  found in either spelling. A recital or an annex of a consolidation is
  `non_supportata` (a consolidated text has no preamble: its «(N)» are footnotes).
- **The text not in force yet** (`api`, `cite_law`; VisuaLex's `upcoming: true`).
  `versione="futura"` asks for the text Normattiva has published and not in force
  yet: the undated page, with `not_in_force=True` (a new `TestoArticolo` field, and a
  `cite_law` JSON key always present), `precisione` `INDICATIVO`, a first `avviso`
  with the day it comes into force, `upcoming` describing it (`inserted`,
  `amended` or `abrogated`; `None` when today's page cannot be read), and
  `norma_data` dated to that day, so it never reads as the text in force. An
  optional `data_versione` after today is the latest day it may start. None
  published, or none by that day, is `articolo_non_trovato`; an unreadable
  validity is `verifica_non_disponibile`. Normattiva acts only; an annex is
  `non_supportata`.
- **An article inserted from a later day** (nothing of it in force today) is
  served as VisuaLex serves it: its later text, `not_in_force`, `INDICATIVO`,
  `upcoming` `{change: "inserted", …}` and a first `avviso` that it is not in
  force yet, instead of «testo non leggibile» after a needless export request.
  `verifica_citazioni` gives it the verdict «non in vigore», with the day it comes
  into force, never «verificata».
- **The text of an article at a date, and the original text** (`api`).
  `riferimento_da_parametri(..., data_versione="2010-01-01")` (or «1 gennaio
  2010») and a `NormaDati` with `data_versione` ask for the text in force on that
  day: the page at that date (`!vig=`) and the export at that day.
  `versione="originale"` asks for the original text, from the page only
  (`@originale`), never the export. An article that did not exist yet on that day
  is `articolo_non_trovato`; a version of a year-only act whose full date could
  not be read is `verifica_non_disponibile`, never today's text. A date always
  means the text in force on that date, with or without `versione="vigente"`, as
  VisuaLex does since `4aa59a9d` (before, it served today's text under the date
  asked for when the date came without `"vigente"`). A future date, a date with
  `"originale"` or another `versione` is `riferimento_non_valido`; a version of an EU act or of an annex,
  and the whole act, its index or its tree at a date, are `non_supportata`. A
  page whose window misses the date is `INDICATIVO`, with an `avviso`
  (`validity.request_in_window`).
- **Normattiva's two channels checked against each other** (`api.testo_articolo`,
  `cite_law`), with no request: when the page kept a day and the export in its
  cache disagree on the repeal, an `avviso` says which says what; the export's
  text says the day it was consolidated (`consolidato`, from its ELI alias), and
  an `avviso` says when the act's page was updated at another day.
- **`LEGAL_CITATION_GATE=off` switches off the plugin's citation gate** (also
  `0`, `false`, `no`, any case). Only the Stop/SubagentStop hook stops; the
  plugin's tools stay. Meant for software-development sessions, for example
  `"env": {"LEGAL_CITATION_GATE": "off"}` in a project's
  `.claude/settings.local.json`; legal work should keep it on.
- **Network rules per source, from VisuaLex** (`core/_http`). Every request
  the readers send, redirects included, is checked before it leaves: scheme,
  no credentials, and a host the source may reach; until now the host list was
  only checked statically, in the tests. Per source and per process: at most 3
  requests in flight, 0.5 s between two, shared by every thread and event loop,
  and a `Retry-After` stated by a 429 or 503 pauses that source for every
  caller, for at most 30 s (a longer statement refuses that call at once with
  `FontePausata` and never holds the source longer). The limits hold within one
  process: N processes on one machine make N times the cap. `retry_request`
  now retries a 429 too, waiting what the source asked, with jitter. Optional circuit breaker,
  `LEGAL_CIRCUIT_BREAKER=on` (off by default): 3 consecutive failures suspend
  the source for 5 minutes; a 404 never counts. A library caller with its own
  `client_factory` keeps the host guard and can put the limits under its own
  cache with `con_regole`. Measured on VisuaLex's 19 timing requests: the same
  requests as before, row by row (`scripts/measure_requests.py`).
- **Article suffixes and act types from VisuaLex.** One suffix table,
  VisuaLex's, imported byte for byte and pinned to it (it runs from `bis` to
  `vicies` and its spelling variants): the private copies that stopped at
  `decies` read "art. 25-terdecies d.lgs. 231/2001" as art. 25-ter in the
  Cassazione searches (`giurisprudenza_su_norma` looked for the wrong article)
  and built a URN with a space for "25 terdecies". `api.SUFFISSI_ARTICOLO`
  now runs to the 20th and `api.ARTICLE_SUFFIX_ALTERNATION` is VisuaLex's
  (`tredecies`, which no source was found to print, is no longer listed).
  `normalize_act_type` reads case and spacing as VisuaLex does, and the act
  tables gain VisuaLex's rows: "d.l.", "l. cost.", "r.d.l.", "d.lgs.lgt."
  given as the act type (`fetch_law_article`, `api.riferimento_da_parametri`)
  built `urn:nir:stato:d.l.:…` and `l..cost.`; "c.p.a."; the implementing
  regulations of the c.p.p. and of the industrial property code. The citation
  parser reads these short forms too (`cite_law("art. 1 l. cost. 3/2001")`, see
  Fixed). VisuaLex's source
  convention (`golden.json`) is a pinned fixture: the norm identities
  mcp-legal-it builds already must match it, the others are listed with the
  step that closes them.
- **Normattiva articles are read from their page, with VisuaLex's extractor.**
  `cite_law`, `fetch_law_article` and `verifica_citazioni` now read the
  article's Normattiva page (the HTML channel, `api.testo_articolo(...,
  canale="html")`) instead of the Akoma Ntoso export first. The text is
  VisuaLex's `article_text`, byte for byte (`lib/visualex/normattiva_html.py`,
  imported unchanged; 11 of 11 texts identical to a live VisuaLex run, its
  frozen hashes pass): real accents ("è", "attività", not "e'", "attivita'"),
  Normattiva's «(( … ))» marks of amended words, no `### Art. N` heading, and
  the source line says "Normattiva" instead of "Normattiva-Akn". The export
  is the last resort, when the page cannot be read, and the answer says so.
  A page's reading is kept 24 hours (`normattiva_pagine/`, `LEGAL_CACHE=off`
  switches the disk copy off): no request more than before when warm, one
  fewer for an article of a code when cold. Articles of one act cited with
  the year only share one lookup of its date.
- **The act's index and tree, as VisuaLex serves them.** `api.indice_atto`
  now reads the Akoma Ntoso export: the act's title as a heading, the
  rubriche of its main text, the repealed articles, and every part (an
  annex, the preleggi, a code's Dispositivo) with its own keys, rubriche,
  repealed articles and Normattiva number (`allegato`). It was Normattiva's
  `vediRubriche` list, two requests every time; it is now two requests the
  first time and none after (`vediRubriche` stays the fallback when the
  export cannot be read). New `api.albero_atto`: Normattiva's article tree
  (VisuaLex's `/fetch_tree`, its parser imported), every article with the
  part it belongs to, one request a day per act; `api.articolo_nell_albero`
  and `api.dove_altrove` are VisuaLex's existence check as functions. An
  `articolo_non_trovato` answer now says where else in the act the article
  is ("su Normattiva l'art. 32-ter si trova nell'allegato 8"), read from the
  export already fetched; never for a code's own part (art. 40 of the
  preleggi is not art. 40 of the codice civile).
- **The Akoma Ntoso parser merged with VisuaLex's, and tables in the text.**
  VisuaLex's parser is the base (its XML settings resolve no entity and open
  no connection; rubriche, repealed articles, act titles and each article's
  date are read from the export, for the act index that comes next), with
  mcp-legal-it's choice of which text an act serves on top. Tables are now in
  the text, as Markdown tables: the rates of the Tariffa of d.P.R. 131/1986
  ("9 per cento", "2 per cento"…) were missing from both parsers. Every other
  article text is byte for byte what it was (checked on 9 exports). The export
  is parsed off the event loop, and its access counter is no longer rewritten
  on every article served from cache.
- `docs/migration/visualex-inventory.md`: the function-by-function inventory of
  the VisuaLex readers that move into mcp-legal-it, with the choice for each.
- **`mcp_legal_it.api`: mcp-legal-it as a library, and its only stable surface.**
  Pure `async` functions with typed returns (frozen dataclasses), no Markdown,
  errors as data (`esito` from a closed vocabulary, plus `errore`). Norms:
  `leggi_riferimento`, `riferimento_da_parametri`, `testo_articolo` (with a
  required `canale`), `testi_articoli`, `indice_atto`, `testo_atto`,
  `annotazioni_brocardi`, `catalogo_alias`. Decisions, in one shape for every
  court: `leggi_decisione` (Cassazione, Corte costituzionale; a number found in
  both archives is `ambigua`; a miss says whether it is outside the archive
  window), the readers by source key for CeRDEF, TAR/CdS and the CJEU, and the
  searches (`cerca_decisioni_*`, `giurisprudenza_su_articolo`,
  `pronunce_costituzionali_su_norma`, `giurisprudenza_ue_su_articolo`,
  `cerca_giurisprudenza_unificata`). Field names follow VisuaLex's JSON where
  VisuaLex answers the same question; `come_dict` gives JSON-ready data; every
  network result carries its `fonti`. Importing it loads neither FastMCP nor the
  server and opens no connection (tested with FastMCP blocked and sockets
  blocked). `configurazione(client_factory=…, cache_dir=…, cache=…, brocardi=…)`
  injects the HTTP client factory, the cache settings and the Brocardi switch;
  the environment's *off* still wins. Reference, deprecation policy and the
  operations planned for the VisuaLex migration: `docs/api.md`. The public
  names and signatures are frozen by `tests/unit/test_api_surface.py`.
- `scripts/replay_mcp_outputs.py`: records the real HTTP exchanges of 36 MCP
  tool calls once, then replays them offline against a git ref and the working
  tree and compares every answer, `_meta` included, so a refactor can prove
  the tools' outputs did not change. The tape stays local.
- **`LEGAL_BROCARDI=off`: the server without Brocardi.** Brocardi.it, the only
  private source (doctrinal notes and case-law abstracts, never the text of a
  norm), stays on by default and can now be switched off in one place. Off
  means: `cerca_brocardi` and `fetch_law_annotations` (tag `solo_brocardi`) are
  not listed (234 → 232 tools); no request reaches brocardi.it, because the two
  scrapers that build Brocardi URLs ask `lib/_brocardi_switch.py` before any
  I/O (and `_egress.is_allowed()` reports the host as refused); `cite_law(include_annotations=True)`,
  `giurisprudenza_articolo` and `mappa_orientamento` (tag `brocardi`) answer
  without it and say so. In code: `crea_server(brocardi=False)` for one server,
  `_brocardi_switch.disabled()` / `set_default(False)` for library calls (these
  two stop every request but do not change a server's tool list); an
  *off* set in the environment cannot be switched back on from code.
  `stato_server` reports the state. `tests/unit/test_brocardi_switch.py` mocks
  the network and fails if any Brocardi-tagged tool, or either scraper, sends a
  request to a Brocardi host, and walks the call graph of `tools/` so that a
  new tool reaching the scrapers without the `brocardi` tag fails too.
- **`crea_server(include_tags=None, exclude_tags=None, brocardi=True, *, name, prompts)`**
  in `mcp_legal_it.server`: a FastMCP server exposing only the selected tools,
  for a host that mounts mcp-legal-it into its own surface. It mounts the stock
  server and narrows it with visibility filters, so the tools keep names,
  schemas, annotations, `_meta` and middleware; an excluded tool is absent from
  `list_tools` and answered as unknown. Unknown tags raise `ValueError` with
  the vocabulary, and so does an empty `include_tags` (it would select
  nothing; `None` keeps every tool). The server's instructions are the stock
  ones without the tools it hides, so the model is never pointed at a tool it
  cannot call; the stock server does the same under `LEGAL_BROCARDI=off`, and
  the skills, agents and prompts now say `cerca_brocardi` (se disponibile).
  The stock server and the plugin are unchanged. Example and parameters in
  `docs/tool-tags.md`.

### Changed
- **The sigle of the fiscal testi unici follow the date (decision LI-086).** «TUIR», «TUR» / «T.U.
  registro», «TUIVA» / «TU IVA» / «testo unico iva» name the old act until the new testo unico
  applies, with a one-line notice («dal 1° gennaio 2027 si applica il d.lgs. 19 giugno 2026, n. 117
  (testo unico delle imposte sui redditi)»), and the new testo unico (the annex of its decree) from
  that day: d.lgs. 117/2026 (TUIR), 123/2025 (registro), 10/2026 (IVA), all from 1 January 2027,
  each date read on Normattiva. «TUIVA» and «T.U. registro» are no longer refused as ambiguous.
  «TU successioni» keeps naming d.lgs. 346/1990, with the registro notice until 2027 (the new testo
  unico repeals most of it, but the sigla is not its own). «TUGT» / «testo unico della giustizia
  tributaria» keeps naming d.lgs. 175/2024 and says it applies from 1 January 2027 (art. 4 co. 3 d.l.
  200/2025). The notice reaches `cite_law` (first line; first in `avvisi` in JSON),
  `verifica_citazioni`, `fetch_full_act`, `fetch_act_index`, `download_law_pdf`,
  `giurisprudenza_su_norma`, `orientamento_su_norma` and `api.testo_articolo`. The date is today
  (`LEGAL_TODAY` pins it); the resolver also takes one (`resolve_atto(name, data=…)`), which no
  MCP tool passes yet; a malformed one is refused with `ValueError` whatever the name. With a
  date, «codice dei contratti pubblici», «codice degli appalti» and «cod. app.» name the code in
  force that day (d.lgs. 163/2006, 50/2016, 36/2023); without one they resolve as before.
  **Library** (additive): `EsitoRiferimento.avvisi` and `IndiceAtto.avvisi` carry the notice, so
  `api.leggi_riferimento`, `api.indice_atto` and `api.testo_atto` say it as `api.testo_articolo`
  does; `api.catalogo_alias()` gives each dated sigla with today's act, and a preset whose text
  is an annex of its decree carries `allegato` («tugt» now, «tuir» from 2027).
- **«TUA» is now refused as ambiguous (decision LI-086).** It names both the codice dell'ambiente
  (d.lgs. 152/2006) and the testo unico accise (d.lgs. 504/1995) at the same date; the refusal
  names both. «codice dell'ambiente», «testo unico ambientale», «TU ambiente» and «d.lgs.
  152/2006» resolve as before.
- **Regional laws are a source not covered (decision LI-086).** «l.r. Toscana 65/2014», «legge
  regionale 12 marzo 2015, n. 3», «L.R. n. 3/2015» answer «fonte non coperta» and are never read as
  a State law, in any spelling of «legge» the State patterns read: «legge 10 novembre 2014, n. 65
  della Regione Toscana», «L. 65/2014 (Toscana)», «legge 65/2014 Reg. Toscana» no longer resolve
  to the legge 65/2014. No Normattiva address is built or fetched for a regional act type. The citation
  gate warns on every regional law an answer cites, with the advice to check it on the Region's
  official bulletin or database («fuori copertura» on the line lets it through). README, server
  instructions and the `fonti-diritto-italiano` reference state the limit. The laws of the Province
  autonome di Trento e di Bolzano have the same guard: «l.p. 13/1997», «legge 13/1997 della
  Provincia autonoma di Trento», «L. 13/1997 Prov. Trento», «… PAT», «… TN», «… (BZ)» answer «fonte
  non coperta» (TN and BZ only right after the number or in brackets) and
  no longer resolve to the State's legge 13/1997; the gate warns on them too. «l.p.a.» and «l.
  proc. amm.» keep their meaning. Both guards read a dash, a slash or a bracket before the Region
  or province and «dell'», «del», «di» («L. 65/2014 – Toscana», «legge 13/1997 dell'Alto Adige»).
- **`opposizione_decreto_ingiuntivo`: the art. 645 co. 3 c.p.c. warning (decision LI-086).** The
  provision is still quoted as written, and the warning adds that on Normattiva the art. 163-bis,
  secondo comma, it refers to is shown as repealed by d.lgs. 149/2022, as amended by l. 197/2022.
- **Brocardi.it is off by default (decision LI-079).** Brocardi.it is the server's only
  private source (doctrinal notes and case-law abstracts, never the text of a norm), and it is
  now off unless switched on; every other source stays on. With nothing set no request reaches
  brocardi.it, `cerca_brocardi` and `fetch_law_annotations` are not listed (233 tools instead
  of 235), and `cite_law(include_annotations=True)`, `giurisprudenza_articolo` and
  `mappa_orientamento` say in one line, where the Brocardi part would have been, «Brocardi non
  attivo in questa installazione». The server instructions, skills, agents and commands take
  the Italgiure path by default (`giurisprudenza_su_norma`, `cerca_giurisprudenza` →
  `leggi_sentenza`) and use Brocardi only if available. **To switch it on:**
  `LEGAL_BROCARDI=on` (or `1`, `true`, `yes`) in the environment of the server or of Claude
  Code (also the `env` block of `~/.claude/settings.json`), or in code
  `crea_server(brocardi=True)`, `configurazione(brocardi=True)` or
  `_brocardi_switch.set_default(True)`; `crea_server()` now follows the process
  (`brocardi=None`). `LEGAL_BROCARDI=off` (or `0`, `false`, `no`) keeps it off and code cannot
  switch it back on (`ValueError`); any other value counts as off, is reported on stderr at
  start-up and named by `stato_server`, whose `brocardi.stato` says `spento_per_default`,
  `acceso`, `spento_esplicito` or `valore_non_riconosciuto`. The stock server now hides the
  `solo_brocardi` tools per request (a visibility transform), so a server built with
  `crea_server(brocardi=True)` lists and calls them. `release.py` counts the default surface
  (233) for the manifests.
- **`analisi-sinistro`: patrimonial danno differenziale in workplace accidents (decision
  LI-072).** Section 2-bis now says that, against the employer, only the patrimonial
  differential is due, computed on homogeneous heads: the civil-law lucro cessante minus the
  capital value of the INAIL rendita quota that indemnifies the patrimonial consequences
  (art. 13, co. 2, lett. b, D.Lgs. 38/2000, impairments from 16%), the excess only; proved
  danno emergente is not covered by the rendita and is not reduced (Cass. civ., sez. lav.,
  n. 21196/2025). It closes a gap left by LI-070: section 1-bis deducted only the biological
  quota, so the new patrimonial head could have counted the lett. b quota twice.
- **`analisi-sinistro`: capacità lavorativa specifica split by nature (decision LI-070).**
  The skill (and the `analisi_sinistro` prompt generated from it) used to list the
  incidence on the capacità lavorativa specifica among the personalisation criteria of
  the danno biologico without saying which part. It now keeps there only the non-income
  incidence (greater wear, fatigue and difficulty at work, the so-called cenestesi
  lavorativa, Cass. civ., sez. III, ord. n. 16844/2023), and states in a new section 2-bis
  that the reduced earning capacity (lucro cessante) is a separate patrimonial head of
  damage, to be proved and liquidated apart: the CTU percentage alone does not prove a loss
  of income (Cass. civ., sez. III, ord. n. 25467/2025). The output table shows the
  patrimonial head as its own row. No calculator changes.
- **Imposta di registro calculators: D.P.R. 131/1986 until 31/12/2026 (decision
  LI-061).** The D.P.R. still governs the tax today; from 1 January 2027 the testo
  unico of D.Lgs. 123/2025 applies (art. 205, as amended by art. 4, comma 5, d.l.
  200/2025; art. 204 co. 1 lett. f abrogates the D.P.R.'s articles, tariffa and
  prospetto dei coefficienti from that date).
  - **The five tools that apply it** (`imposta_registro_locazioni`,
    `imposte_compravendita`, `calcolo_usufrutto`, `tassazione_atti`,
    `costi_costituzione`) keep their figures and their declared grade, and add a
    fixed notice in `avviso_disciplina`: the rule applies until 31/12/2026, and for
    acts with effects from 1 January 2027 the calculation has to be redone. Until it
    is final, the notice also names the correttivo of the testi unici, registro
    included, approved in preliminary examination by the Consiglio dei ministri on
    13/10/2026 and not yet in force (LI-062).
  - **From 1 January 2027 they refuse** (`errore: disciplina_non_applicabile`, no
    figure) until they implement the testo unico. The date is the calculation date,
    read through the server clock (`LEGAL_TODAY` pins it). `accetta_precisione`
    cannot unlock the refusal: a figure under a rule that no longer applies is
    wrong, not imprecise. The refusal's `precisione` block is also stamped in
    `_meta` (`mcp-legal-it/precisione`), for hosts that read only that.
  - `calcolo_valore_catastale` is not guarded: art. 52 D.P.R. 131/1986 is not
    among the provisions art. 204 D.Lgs. 123/2025 abrogates (the tool's docstring
    already names where its multipliers go from 2027).
- **`rendimento_btp` reports the yield to maturity (TIR), gross and net, as the MEF does**
  (LI-059). It used to give a simple yield only: on the 50-year BTP of the 10/09/2026
  auction (cedola 2,15%, prezzo 53,94) it said a net 5,15%, above the MEF gross 4,61%.
  - **Main figures.** `rendimento_effettivo_lordo_pct` and `rendimento_effettivo_netto_pct`.
    They use the convention of the MEF «Risultati Asta» («base annua 365 gg»): an annual
    compound rate discounting coupons and redemption at 100, at actual days/365 from
    settlement, to the tel-quel price (clean price plus the accrued interest, counted Act/Act
    ICMA). The net figure taxes coupons at
    12,5% for the part accrued while held (the first one less the accrued interest paid),
    and the discount to par. The 50-year BTP now gives 4,6102% gross and 4,1065% net.
  - **New optional parameters `data_regolamento` and `data_scadenza`** (AAAA-MM-GG). With
    them the coupon calendar is built back from maturity and the accrued interest is counted
    (`giorni_rateo`, `rateo_cedolare`, `prezzo_tel_quel`, a date for each coupon).
    Without them, settlement falls on a coupon date and `anni_scadenza` (now optional) gives
    the life. Old calls still work.
  - **The simple yield stays as a secondary field, named for what it is.** It is
    `rendimento_semplice_netto_pct`, with `nota_rendimento_semplice` («rendimento semplice
    (non composto)»). **Breaking:** the old key `rendimento_netto_annuo_pct` is gone, because
    keeping it would have kept the simple yield under the headline name.
  - **Checked on 10 MEF auctions.** These are the fixed-rate BTP auctions of 10/09/2026 and of
    October 2026 (fixture with the source URL of each PDF). The gross TIR is within 0,01
    points of every published «Rendimento Lordo», and at most 0,008 points off. The grade
    stays INDICATIVO: two auctions are off by slightly more than the MEF's two-decimal
    rounding, and a short first coupon of a new issue is not modelled (the answer says so; on
    the TIR the effect is negligible). Only the gross figure is checked against the MEF: its
    auction results publish no net yield. The live MEF gate,
    red on purpose on the 50-year BTP, is green again.
  - **Reopenings are flagged** (LI-062). Below par, the answer warns that on a reopening, or a
    purchase on the market, only the part of the discount down to the issue price («prezzo
    fiscale» in the MEF results) is scarto di emissione. The rest is a plusvalenza (art. 67
    co. 1 lett. c-ter) TUIR). The 12,5% at maturity is the same, but only the plusvalenza is
    netted against minusvalenze (art. 68 co. 5 TUIR). Every auction in the test set is a
    reopening; the 50-year BTP was first issued on 01/03/2021.
  - **Out-of-range inputs are refused.** A yield that cannot be bracketed answers «rendimento
    fuori scala» instead of a made-up figure, and dates outside 1900-2200 are refused.
  - **Not the parameter of the maggior danno.** The description says so: Cass. SS.UU.
    19499/2008 (art. 1224 co. 2 c.c.) uses State securities with a maturity of up to twelve
    months.
- **Legal content review (LI-062).** Twelve corpus entries re-read against the norms and
  decisions, each fact checked with the project's own tools:
  - *Non-pecuniary damage tables (LI-062, LI-067)* (`analisi-sinistro`, `quantificazione-danni`):
    the national single table (D.P.R. 12/2025, in force 5 March 2025, for sinistri after that
    date; updated by DM 10/12/2025 and DM 28/9/2026) for road traffic and healthcare;
    outside that scope the liquidation is equitable (artt. 1226, 2056 c.c.) and the choice of
    table is checked and motivated; the table in force at the decision applies; the
    tools' value for macro-permanents is flagged as an estimate.
  - *Accidents at work* (`analisi-sinistro`): INAIL indemnity, differential damage computed
    item by item, art. 139 CdA only when the accident is also a road accident (INAIL
    subrogation).
  - *Art. 171-ter memorie* (`procedura-civile`, `termini-processuali`): contents follow the
    three numbers of the article (evidence belongs to the second); backward terms get the
    summer suspension and move back from a holiday.
  - *Art. 348-bis* (`procedura-civile`): the 2022 text, with the old filter kept for appeals
    lodged by 28/02/2023.
  - *Mediation* (`termini-processuali`): first meeting 20-40 days, six-month duration
    (D.Lgs. 216/2024).
  - *Simplified procedure* (`causa-civile`): replaces the abrogated summary procedure.
  - *Abuso d'ufficio* (`penalista`): abolitio criminis by L. 114/2024 (art. 2 c.p., art. 673
    c.p.p.), Corte cost. 95/2025, continuity with art. 314-bis, directive (EU) 2026/1021.
  - *CONSOB keys* (`consob-delibere`): the reference lists the keys the client knows, without
    numeric ids.
  - *Labour consultant* (`analisi-fornitori`): processor for the client's payroll (Garante,
    2019); autonomous controller when assisting the client in litigation (art. 4(7) GDPR).
  - *Art. 1224 c.c. greater damage* (`interessi`, `recupero-credito`): the SS.UU. 19499/2008
    criterion stated in full; SS.UU. 12449/2024 on «interessi legali» in an enforcement title.
  - *Compensatory interest* (`analisi-sinistro`, `quantificazione-danni`, docstring of
    `interessi_vari_capitale_rivalutato`): a table value is already current, so it is devalued
    to the date of the fact (`calcolo_devalutazione`) instead of being revalued again, and the
    interest runs on the sum revalued year by year; the average is a practice shortcut;
    art. 1284, co. 4, c.c. does not apply to a debt of value.
  - *Conforming interpretation vs disapplication* (`analisi-giurisprudenza-europea`): Mangold
    and Kücükdeveci moved to disapplication; Dansk Industri, Egenberger, Bauer and the
    Italian double preliminarity added.
- **CONSOB filter keys are an enum (LI-062).** `cerca_delibere_consob` and
  `ultime_delibere_consob` declare the valid `tipologia` and `argomento` keys as an `enum` in
  their input schema (case and spaces are still normalised first). An unknown key is refused
  with an error listing the valid keys (the schema's validation error over MCP, «Chiave non
  valida» from the implementation functions), instead of reaching the portal as a meaningless
  filter and coming back as «Nessuna delibera». A raw Liferay id is no longer accepted for
  `argomento`.
- **The time-limit tools take the matter of the case for the August suspension**
  (decision G-406). `scadenza_processuale`, `termini_processuali_civili`,
  `scadenze_impugnazioni`, `termini_memorie_repliche`,
  `termini_procedimento_semplificato`, `termini_183_190_cpc`,
  `termini_deposito_atti_appello` and `termini_deposito_ctu` accept an optional
  `materia`, with closed values: `ordinaria` or one of the ten matters that art. 3
  L. 742/1969 and art. 92 R.D. 12/1941 exclude from the suspension
  (`lavoro_previdenza`, `alimenti`, `cautelare`, `amministrazione_sostegno`,
  `ordini_protezione`, `sfratto`, `opposizione_esecuzione`, `fallimento`,
  `materia_corporativa`, `urgenza_dichiarata`).
  - **Excluded matter.** The suspension is switched off and the answer says why, with
    its source (`sospensione_feriale_esclusa`).
  - **No matter given.** Nothing changes in the calculation. When the suspension is
    applied the answer says the matter was not given (`nota_materia`). When August moved
    a deadline, each deadline that moved carries `scadenza_se_materia_esclusa`, the date
    that holds for an excluded matter; a summary of dates (`riepilogo_*`) gets a parallel
    `riepilogo_*_se_materia_esclusa` with the entries that change, and the warning is
    added even when only the summary moved.
  - **Codes in the warning.** `avviso_sospensione_feriale` lists the matters with their
    `codice`. `materia` is the last parameter, so positional calls are unchanged.
  - **Matters made precise** (decision G-414). `mantenimento` is accepted and keeps the
    suspension, with a note: maintenance and divorce allowances are not «alimenti» (Cass.
    SS.UU. 12946/2024). `alimenti` says so too, and `cautelare` covers only the
    precautionary phase, not the trial on the merits.
- **Backward terms and a start day in August state their rule and source** (decision
  G-327). The calculation was already right: a backward deadline falling on a Saturday,
  Sunday or holiday goes back to the previous working day, more than one day if needed
  (Sunday to Friday, and Thursday when Friday is a holiday; art. 155 co. 4-5 c.p.c., Cass.
  14767/2014). A start day in August counts as 31 August, so 1 September is the first day
  counted (art. 1 L. 742/1969). The note of `termini_memorie_repliche` now cites the
  ruling.
- **`termini_esecuzioni` states the reading applied for art. 617 c.p.c.** (decision
  LI-060). The August suspension is still not applied to the 20 days; the field that
  said the point was debated (`avvertenza_sospensione_feriale`) becomes
  `nota_sospensione_feriale`, which says that the opposizione agli atti esecutivi is
  excluded together with the other enforcement oppositions, that art. 92 R.D. 12/1941
  (via art. 3 L. 742/1969) names only the «opposizione all'esecuzione», and cites
  Cass. n. 26443/2024, n. 25666/2025 and n. 13797/2022. The calculation is unchanged.
- Concurrent cold requests for the same act now share one download of its
  Akoma Ntoso export (before, N callers downloaded it N times).
- **Text answers are sent once.** The 63 tools that answer plain text (the
  norm, case-law, authority and register readers, and a few writers) used to
  send each answer twice: as the text block and again as `structuredContent`
  `{"result": <the same text>}`, because FastMCP gives a `-> str` function a
  wrapped output schema. They are now declared with `output_schema=None`: the
  answer is the text block only, and `tools/list` no longer carries their
  `outputSchema`. The text the model reads is unchanged; the tools that return
  a dict keep their `structuredContent`. A test keeps every new text tool in
  line. For a FastMCP Python client, `CallToolResult.data` is now `None` for
  these tools: read the answer from `result.content[0].text`.
- **`fetch_full_act` reads a long act in windows.** It used to return the whole
  act in one answer: L. 300/1970 alone was about 52,000 characters (~15k
  tokens), the Codice civile about two million. It now returns windows of
  30,000 characters and takes the optional `da_carattere` parameter that the
  other reading tools already have: the final note gives the range, the total
  and the `da_carattere` to read on from. An act that fits in one window gets
  the same answer as before, and calls without the parameter keep working.
  The windows of one act are cut from one complete reading of it, kept in
  memory for the Italian day (Europe/Rome, also in a UTC container): a later
  window sends no request (without the Akoma Ntoso export a code is rebuilt
  article by article, thousands of requests), and concurrent first reads of
  one act share a single reading. A reading with articles missing is served
  but not kept, and such readings still run one at a time. A later window whose reading is gone is served only from the
  same text or from a complete Akoma Ntoso export, and then says it was read
  again; otherwise it is refused with a pointer to `da_carattere=1`, never
  served shifted. Known limit: windows carry no reading id, so if the text
  leaves memory and another caller reads the act again first, a later window
  is cut from that reading (refused only when the text differs). The citation
  gate does not credit an article heading that a window cut at either end
  («Art. 4» of «Art. 41» at the end, «art. 7» of «vedi art. 7» at the start).
  Known limit: a genuine heading on a window's first or last line is not
  credited either, so the gate may ask to read an article the window served
  (it never credits one it did not); cutting the windows on a line boundary
  would remove it, and departs from the shared paging contract.
- **A shorter `tools/list`, same contract.** A middleware
  (`mcp_legal_it/_listing.py`) changes only what the listing says:
  - an optional parameter is published as `type: [X, "null"]` with
    `default: null` instead of `anyOf [{"type": X}, {"type": "null"}]` (164
    parameters); hosts that read a property's top-level `type` now find it, and
    null stays legal, so a client that converts the schema to OpenAI's strict
    mode does not force the model to invent a value;
  - `additionalProperties: false` is left out of the input schemas;
  - descriptions lose the indentation docstrings leave at the start of their
    continuation lines (words and line breaks stay);
  - tools are listed by name, the same order for every profile and subset.

  What a tool accepts does not change: FastMCP validates each call against the
  function's signature, so an unknown argument is still refused by the server
  with the same «Unexpected keyword argument» error. The difference is only for
  a client that checks arguments against the schema before sending: it no
  longer refuses an unknown argument itself, and leaves it to the server.
- **Cassazione search snippets without `<em>` tags.** Italgiure's highlighter
  wraps every matched term in `<em>…</em>`, and the passages of
  `cerca_giurisprudenza`, `giurisprudenza_su_norma`, `giurisprudenza_articolo`
  and the unified search reached the model with them (362 tags in one
  `giurisprudenza_articolo` answer). The «Estratto» and «Dispositivo (match)»
  lines now carry the plain passage. The request to Italgiure is unchanged, and
  so is `mcp_legal_it.api`, whose search results keep the fragment as the
  source serves it. The other search sources already returned plain text.
- **The installer configures a local server only.** `install.py` no longer
  offers the «remoto (SSE)» plugin mode (`--mode local|remote` and the
  interactive question are gone): it pointed at a tunnel address
  written in the code. The plugin always runs the server on the user's
  machine; a test keeps remote endpoints out of the installer.
- **`indennita_licenziamento` returns the range, not an amount** (#76). After
  C.Cost. 194/2018 struck the words «di importo pari a due mensilità … per ogni
  anno di servizio» from art. 3 co. 1 d.lgs. 23/2015, the amount is set by the
  judge between 6 and 36 mensilità, weighing seniority and the other criteria of
  art. 8 L. 604/1966; the tool still computed years × 2 (years × 1 for small
  employers) and returned it as `mensilita` and `importo`. The indemnity branch
  now returns `minimo_mensilita`/`massimo_mensilita`, `importo_minimo`/
  `importo_massimo` and the `criteri`, and no single figure: 6-36, or 3-18 for an
  employer below the art. 18 St. lav. threshold (halved by art. 9 co. 1, with no
  six-month cap after C.Cost. 118/2025). **Breaking**: the indemnity no longer
  has `mensilita`/`importo`, because no single figure follows from the law; a
  caller that read them reads the range. `tipo="reintegra"` is unchanged. The
  answer also warns that Normattiva still prints the words struck down by
  194/2018 in art. 3.
- **A recital's text is VisuaLex's** (`considerando 42 GDPR`): without its «(42)»,
  and on a modern Official Journal page without its footnote calls (a legacy page
  keeps them in the text: «dati(4)» in recital 1 of dir. 2002/58). `cite_law` still prints «(42)»
  before it, as the label. A legacy page's recitals are read in their sequence, so a
  footnote numbered like a recital is never taken for one.
- **EU article text: VisuaLex's reader, from CELLAR, one page per act.** The text
  of an article of an EU act is read by VisuaLex's extractor
  (`lib/visualex/eurlex_text.py`, `eurlex_scraper.py`, first imported at
  `493a8dd1`), whose text is frozen. Before the switch, the two readers were compared on every article of the
  GDPR, the AI Act, directive 2002/58 and the TFUE: 591 of 591 identical, so the
  Official Journal texts served do not change. VisuaLex reads EUR-Lex through a
  browser; a serial A/B check showed CELLAR's copy gives the same bytes, so no
  browser enters the package. The page is kept a day (`eurlex_pagine`, declared in
  the cache audit): one request serves every article of an act. An empty or error
  page is not kept. On an Official Journal page, art. 15 is not served art. 15-bis
  when the act has no art. 15 (a check outside the imported code).
- **VisuaLex's readers re-pinned, one component at a time.** Each imported file
  names the VisuaLex commit it comes from in its header.
  - **EUR-Lex readers**, first imported at `493a8dd1`, then re-pinned to
    `36ed6942`, `b2f7a30f`, `02ebc80a` and `d067f710`:
    - a heading «Articolo 15 bis» no longer answers a request for art. 15 on any
      markup, «Articolo 15 bisTesto» included, and the article opens in any
      spelling («15 bis», «15-bis», «15bis»);
    - a heading an amending act quotes (in a table cell, or opening with «) is
      never one of its articles, in the text, the index and the rubriche;
    - on a legacy class-less Official Journal page, a heading glued to the end of
      the paragraph before it («… della prescrizione. Articolo 11») is read as the
      next article's when a body follows it, and never in a quoted paragraph or a
      table cell (no «phantom» article). Dir. 85/374's art. 11 was «non trovato»
      and its text was served at the end of art. 10; both are right now, and the
      act's index has 22 articles;
    - old Official Journal titles (85/374, 64/221) are read; the title comes from
      the Italian ELI metadata of a legacy page and from `title-doc-first` of the
      consolidated GDPR;
    - the consolidated-text regexes and the old title regex are linear on long
      runs of blanks;
    - the checks this package kept in its wrapper for these cases are gone:
      VisuaLex's reader does the same.

    Checked on whole pages (GDPR, AI Act, TFUE, Official Journal and
    consolidated, 85/374) and every fixture: apart from 85/374's art. 10 and 11,
    the article texts, the trees, the rubriche and the titles are unchanged.
  - **Validity reader, codes table and sources golden**, re-pinned to
    `4aa59a9d`, `f47ac1b6` and `02ebc80a`:
    - `normattiva_validity` gains the later-text helpers and compares the page's
      article label as the tree does («135 sex decies» is «135-sexdecies»); an
      unreadable date, or a date with «originale», is refused before any request;
    - `upcoming` carries `versions_between: n` when other versions not in force
      yet come before the one Normattiva shows; `versione="futura"` with a day
      before the latest of them is `verifica_non_disponibile` («Non so dire quale
      versione …»);
    - the codes approved as an annex of their decree (codice del turismo, norme di
      attuazione del c.p.p., navigazione marittima, codici penali militari) and the
      acts whose articles are their annex 1 (TULPS, c.p.p. minorile, TU
      successioni, and the legge fallimentare, r.d. 267/1942, `;267:1`; VisuaLex's
      `ANNEXED_ACTS`) are filed in `norma_data` with their part (`allegato` `"1"`,
      `"2"` for the codice penale militare di guerra), as VisuaLex files them; the
      provisional `allegato=None` for them is gone;
    - «cod post telecom», without dots, is the codice postale (as «cod. post.
      telecom.»);
    - the divergences the 3.0 line kept until VisuaLex followed (a date always the
      text in force on it; the text in force today when the undated page is a
      later one) are closed;
    - the new rows of VisuaLex's source convention match the identities built
      here, and VisuaLex's validity tests are imported.
  - **Akoma Ntoso parser, suffix table and tree reader**, re-pinned to
    `0f1477c2`. The parser takes VisuaLex's linear patterns, the rubriche an
    amendment wrote without brackets and `comparable_article_key`: a suffix
    written in two words is keyed as the act writes it again («135-sex-decies»,
    as VisuaLex answers it) and joined only to compare, so «135 sex decies» and
    «135-sexdecies» are one article in the tree and in the «elsewhere in the act»
    check. The tree also reads the links an annex writes «art 1», without the dot
    (d.lgs. 36/2023, Allegato I.4), which it used to drop. The cached exports are
    read again once (cache schema 5). VisuaLex's tests for these pieces are
    imported with their fixtures.
- **Python 3.11 or later.** The article-number patterns now imported from
  VisuaLex use possessive quantifiers, which Python's `re` reads only from
  3.11. `requires-python`, the two manifests, `install.py`, the CI matrix
  (3.11 and 3.12 × FastMCP 3 and 4) and the docs say so; the package declares
  its Python classifiers. The plugin and the Docker image already run 3.12.
- **The August suspension says when it moved a deadline, and what it does not
  cover (decision LI-042).** When the suspension changed the result, the nine
  deadline tools that apply it (`scadenza_processuale`,
  `termini_processuali_civili`, `scadenze_impugnazioni`, `scadenze_multe`,
  `termini_memorie_repliche`, `termini_procedimento_semplificato`,
  `termini_183_190_cpc`, `termini_deposito_atti_appello`,
  `termini_deposito_ctu`) add `avviso_sospensione_feriale`: a line telling the
  lawyer to recompute with `sospensione_feriale=False` if the case is excluded,
  and the excluded matters with their source (art. 3 L. 742/1969: labour and
  social security; art. 92 R.D. 12/1941: alimenti, procedimenti cautelari,
  amministrazione di sostegno, interdizione e inabilitazione, ordini di
  protezione, sfratto, opposizione all'esecuzione, dichiarazione e revoca dei
  fallimenti, materia corporativa, cases declared urgent). When it changed
  nothing there is no notice. The fixed sentence on exclusions that
  `termini_memorie_repliche` and `termini_procedimento_semplificato` appended to
  every answer is gone (it also said "opposizioni esecutive" where art. 92
  says "opposizione all'esecuzione"); the `scadenza` command and the
  `procedura-civile` reference carry the same list. `termini_esecuzioni` keeps
  computing the art. 617 opposition without the suspension and, when August falls in its 20 days, adds
  `nota_sospensione_feriale` (see Changed).
- **The citation gate reads like the server, and checks decisions too.** The
  plugin's Stop hook, now also registered on `SubagentStop`, extracts citations
  with the server's own parser and resolver (moved, unchanged, into the
  stdlib-only `core/riferimenti.py` and `core/citazioni.py`, re-exported where
  they were): an act is identified by the URL `cite_law` would fetch, so
  aliases of one act coincide and "art. 2 Cost." no longer covers "art. 2 c.p.".
  Credit comes from what a tool returned — a `cite_law`/`fetch_law_article`
  result that served that article, a `fetch_full_act` text that contains it, a
  `leggi_*`/`cerca_*` result of the same court naming a decision's number and
  year in its heading (never the precedents cited in a decision's body) — anywhere in the session, its subagents included and other sessions
  never. It reads every text block of the turn plus the prose written with
  Write/Edit and the inputs of `esporta_atto_docx`/`genera_*`, finds acts away
  from the article ("D.Lgs. 196/2003, art. 13", "art. 6, par. 1, lett. f), del
  Regolamento (UE) 2016/679", "artt. 1218 e 1223 c.c.", TUB/TUF) and no longer
  reads "atto di costituzione" as the Costituzione. Still advisory and
  fail-open: one block per turn at most, "fuori copertura" on the line as the
  escape for sources no tool covers, a stdlib fallback reader if the server's
  code does not import; about 0.25 s on a 40 MB transcript.
- **Tool tags follow one taxonomy, and some desktop profiles change.** Every
  tool now carries exactly one *kind* — `normativa` (19), `giurisprudenza` (27),
  `autorita` (9), `registri` (5), `calcolo` (141), `redazione` (30),
  `diagnostica` (3) — plus, for case law, its court (`giurisprudenza_cass`,
  `giurisprudenza_cost`, `giurisprudenza_trib`, `giurisprudenza_amm`,
  `giurisprudenza_ue`, `giurisprudenza_conti`) and, for an authority, `garante`,
  `consob` or `anac`. The
  vocabulary is data (`mcp_legal_it/tool_taxonomy.py`), the table is
  `docs/tool-tags.md`, and `tests/unit/test_tool_taxonomy.py` fails on a tool
  without a kind or with a tag outside the vocabulary. Renamed or moved tags:
  TAR/CdS and CGUE tools are `giurisprudenza` (no longer `normativa`);
  `costituzionale` → `giurisprudenza_cost`; the Garante tools are
  `autorita` + `garante` + `privacy`, CONSOB `autorita` + `consob`; TMview is
  `registri` + `marchi` and the diagnostics `diagnostica` (none of them
  `normativa` any more); the EU-transposition tools are `normativa` +
  `recepimento_ue` (no longer `giurisprudenza_ue`). Hosts filtering on the old
  tags must update them.

  `LEGAL_PROFILE` now names kinds and areas, and every profile carries
  `diagnostica`. Tools per profile in 3.0, and what the taxonomy changed:

  | Profile | Tools | What the taxonomy changed |
  |---|---|---|
  | `full` | 234 | — |
  | `sinistro` | 82 | − TMview (3), + `stato_server` |
  | `credito` | 92 | − TMview (3), + `stato_server` |
  | `penale` | 54 | − TMview (3), + `stato_server` |
  | `fiscale` | 66 | — |
  | `normativa` | 76 | + `stato_server` (TMview kept through `registri`) |
  | `privacy` | 67 | − TMview (3), + `stato_server`; Garante kept (now named by `garante`) |
  | `studio` | 76 | + `stato_server`, `verbale_mensile`, `backlog_riconciliazione` |
  | `redattore` | 76 | − TAR/CdS (4), CGUE (4), TMview (3), + `stato_server` |
  | `cowork` | 80 | − TMview (3), + `stato_server` |
  | `calcoli` | 144 | new: the calculators and the diagnostics, none online (see Fixed, #76) |

  The other differences from 2.x are the tools added since (ANAC, Corte dei conti).

  The tools that leave a profile were in it only by the stray `normativa` tag:
  trademarks are not a subject of any profile except the all-sources
  `normativa` one, and `redattore` never included case law (no Cassazione),
  so TAR/CdS and CGUE do not belong there either. With `LEGAL_BROCARDI=off`
  every profile containing `normativa` shows two tools fewer.
- **BREAKING — the import package is now `mcp_legal_it`, no longer `src`.**
  A published package must not own the name `src`: installed next to any
  project whose own code is a `src` package, one of the two shadowed the
  other. The sources moved from `plugin/server/src/` to
  `plugin/server/mcp_legal_it/` and the `src` symlink at the repository root
  is gone (the library build reads the package from `plugin/server/`). The
  distribution name and the console script stay `mcp-legal-it`; the script
  now points at `mcp_legal_it.cli:main`, and `python -m mcp_legal_it` replaces
  `python -m src`. There is no `src` compatibility shim, since a shim would keep
  owning the colliding name: code that imports `src.*` (for example
  `from src.tools.varie import ...`) has to switch to `mcp_legal_it.*`. The
  MCP surface (tool names, parameters, outputs) does not change, except that
  `backlog_riconciliazione` now names a table as `mcp_legal_it/data/<name>.json`.
  The generated bindings are keyed on the new module names, and a new test
  fails when any of their keys stops naming a module that imports, because
  the runtime ledger skips an unknown module silently and every result would
  lose `dati_applicati`.
- License: from 3.0.0 the project is distributed under the Mozilla Public
  License 2.0 (`LICENSE`, every manifest and `pyproject.toml`). Up to the 2.x
  line it was Apache-2.0; those releases, and the contributions received
  under that license, stay available under it (`NOTICE`).
- The plugin keeps the 2.17.0 layout on the 3.0 line: the server starts with
  `uv run --frozen --no-sync` from `plugin/server/uv.lock` through
  `plugin/server/bootstrap.py`; `start_server.sh` and `plugin/settings.json`
  are gone. `scripts/build_targets.py` packages that layout: no launcher
  script in the plugin zip or the `.mcpb`, no `server/.venv`, and the
  claude.ai web-skills zips are built into `dist/web-skills/` and released as
  one asset instead of living in the plugin folder.
- The generated slash commands list each MCP tool under both prefixes, the manual
  `mcp__legal-it__` and the plugin's `mcp__plugin_legal-it_legal-it__`, as 2.16.1's
  hand-written ones do: `command_tool_namespace` in `content/targets.yaml` accepts a list.
- `termini_separazione_divorzio`: the 6/12-month separation period before
  divorce is no longer extended under art. 155 c.p.c. when it ends on a
  Saturday or a holiday. It is a minimum duration, not a deadline for an act.
  Example: 12 months from 15/03/2025 now end on
  Sunday 15/03/2026 instead of Monday 16/03/2026. The result carries a `nota`.

### Security
- **Three dependencies of the plugin lock past advisories published on 16 November 2026.**
  dnspython 2.9.0 → 2.9.2 (CVE-2026-128089), opentelemetry-api 1.45.1 → 1.45.2
  (CVE-2026-126360), soupsieve 3.0.3 → 4.0.1 (CVE-2026-126190, fixed in 4.0). All three are
  transitive (email-validator, fastmcp-slim, beautifulsoup4), so only `plugin/server/uv.lock`
  moves, and only in those three entries: the lock was written with uv 0.11.24, which keeps its
  format (revision 3) and markers. soupsieve 4 is a major: its breaking changes concern
  `<template>` contents and `iframe` documents, which none of the scraped pages and none of our
  selectors rely on; every scraping test passes with it. The README now states the minimum uv
  the plugin needs, 0.4.16 (the first with `--project`, which the launcher passes to `uv run`
  and `uv sync`).
- **The citation hook and the local server no longer use the opened folder's Python
  environment.** The hook and the server's launchers (the `.mcpb`, the Codex
  configuration of the OpenAI bundle, the documented examples) started `uv` from the
  folder the user had opened. A Python environment found there could run its own code
  when the hook or the server started, and that folder's `uv` configuration was read.
  Every launcher now starts `uv` from the plugin's or the server's own folder, isolated
  from the user's configuration; `plugin/.mcp.json` was already safe. Tests build a new
  environment for every run and check that its code never runs, and
  `check_directory_readiness.py` reads only the options before the command it launches
  (grouped short options too), counts a script with inline metadata as an install, and
  refuses a `--directory` or `--project` outside the plugin's own folder. The guard tests
  also cover the server's own `.mcpb` manifest and the documented `uvx` launcher, and the
  Codex example in the docs must equal the generated configuration.
  Still used, because the user controls them: an active virtual environment
  (`VIRTUAL_ENV`) and a `.venv` in a folder that contains the plugin's.
  - **`MCP_CACHE_DIR` must be absolute.** `~` is expanded; a relative path, which would
    now resolve against the server's folder, is ignored with a line on stderr, and the
    default directory is used.
- **The FastMCP floor excludes the vulnerable releases.** Every declaration now asks for
  `fastmcp>=3.4.11,!=4.0.*,!=4.1.0,!=4.1.1,<5` (library installs: `pyproject.toml`,
  `plugin/server/pyproject.toml` and the plugin lock's metadata) or `fastmcp>=3.4.11,<4`
  (the `.mcpb` and the OpenAI bundle's launcher, whose floor was 2.0 on the 2.x line).
  Before, `>=3.4` still admitted 3.0–3.4.9 and 4.0–4.1.1, affected by
  GHSA-7xgj-8392-5q4r («post-transform component authorization is skipped on direct
  calls», medium, fixed in 3.4.10) and, on 4.x, GHSA-vqqp-x5qm-5qp4. The plugin's lock
  resolves 3.4.11 (it was 3.4.9). The floor now holds that against an older cache or a
  pinned environment. `scripts/check_deps_sync.py` checks the new ranges. The `.mcpb`
  launcher string changes, so Claude Desktop rebuilds its `uv` environment once on the
  first start of 3.0.
- `certifi` 2026.10.19 in the plugin lock (2026.10.18 is affected by
  PYSEC-2026-4320).
- **`leggi_sentenza_cgue` fetches only CELLAR.** The `cellar_uri` came from the
  caller and was fetched as is: on the HTTP transport any client could read
  pages reachable from the server (localhost, cloud metadata, intranet). Only
  `http(s)://publications.europa.eu/resource/...` is accepted now, refused as
  `bad_input` before any request.
- **Italgiure over verified TLS.** The server sends the wrong intermediate
  certificates, so the client ran with `verify=False`. The missing one ("TI
  Trust Technologies OV CA", signed by the USERTrust RSA root in certifi) ships
  in `lib/italgiure/ti_trust_ov_ca.crt`, is checked against its SHA-256 pin every
  time the TLS context is built, as VisuaLex does (a file swapped inside an
  installed package is refused instead of trusted), and is added to certifi's
  roots. A test fails if `verify=False` appears anywhere in the package, and
  raises a renewal alarm 180 days before the intermediate expires (2029-07-29).
- `lib/_egress.is_allowed` refuses a backslash, a control character,
  credentials and any scheme but http(s), the URLs that a browser and Python
  read as different hosts.
- **Generated documents are private.** Procure, quotazioni, atti, supplier
  reports and law PDFs are saved to `<tempdir>/mcp-legal-it` created 0700 (on
  Linux it was a world-readable `/tmp/mcp-legal-it`); a symlink or a folder
  owned by another user is refused. `esporta_atto_docx` used a hard-coded
  `/tmp` instead of the temp dir.
- The Docker image runs as an unprivileged user (uid 10001). An `mcp-cache`
  volume created by an older image is root-owned: chown or recreate it, or the
  server runs without the disk cache.

### Fixed
- **Days past the last known legal or ECB rate are never counted as zero in silence.** `interessi_legali`,
  `interessi_acconti` and `interessi_corso_causa` say that the total is partial. `ravvedimento_operoso`
  without dates uses the rate in force today, not the last row of the table, and says when a period runs
  past it. The `legal://riferimenti/interessi-legali` page tells the rate in force from the one already fixed.
- **`competenza_giudice` sent servitude causes to the giudice di pace at any value (#178).** That matter
  (art. 7 co. 3 n. 3-novies c.p.c.) is added by art. 27 D.Lgs. 116/2017, in force from 31/10/2027 (art. 32
  co. 3, read again on 22 December 2026). Until then: tribunale at any value, with a note on the change. The
  `condominio` note cites the n. 2 in force. Accents are accepted («servitù», «stato_capacità»).
- **Deferred entries into force, for a text at a date and on the export (#177).** Art. 7 c.p.c. asked at
  1 January 2026 is the version then in force, with the notice; the Akoma Ntoso export carries the notice. A
  comma that cites an act by its date, or lists several articles, no longer hides the deferral's date.
- **The live check of the art. 7 c.p.c. deferral reads art. 32 D.Lgs. 116/2017 (#207)**: the date stands,
  the giudice di pace thresholds are right.
- **Server instructions follow `LEGAL_PROFILE` with Brocardi on too (#189)**, and a reduced profile says so.
- **Skills: a parameter value equal to a tool name is not prefixed (#200)**, as in
  `tipo_procedimento="decreto_ingiuntivo"`.
- **`genera_procura_liti_docx` agrees with its parties and drops the pre-GDPR privacy clause.**
  With one defender the text was still plural («conferendo loro», «il loro operato», «dei suoi
  difensori»): it now agrees in number, always as «difensore» / «difensori», and in gender with the
  firmatario («La sottoscritta … stata informata»), read from the codice fiscale. The privacy
  declaration no longer cites «dati personali, anche sensibili» with an «autorizzando» consent: it is
  an art. 13 GDPR statement resting on art. 6, par. 1, lett. b) (and lett. f) for who signs for a
  company or body), art. 9, par. 2, lett. f) for the categorie particolari, and art. 2-octies D.Lgs.
  196/2003 as the limit for data on criminal convictions (art. 10 GDPR). Company or natural person is
  read from the data given; when it is not certain the tool asks for `mandante_ente`. A person who signs
  for themselves is «residente in», not the «legale rappresentante» of themselves. The procura may take
  two pages; the signatures never stand alone on the second. The clause refers to the full notice «consegnata separatamente», and the tool and
  the skill say that the notice must really be handed over. The mediation and negoziazione assistita
  notices stay (art. 4, co. 3, D.Lgs. 28/2010; art. 2, co. 7, D.L. 132/2014).
- **CeRDEF answers again (#217).** `def.finanze.it` sends only its leaf certificate, without the
  *Sectigo Public Server Authentication CA OV R36* intermediate: Python cannot build the chain and
  every CeRDEF tool failed with `CERTIFICATE_VERIFY_FAILED`. The public intermediate (to 2036,
  chaining to certifi's Sectigo R46 root, SHA-256 pinned in a test) is trusted by the CeRDEF client
  only, passed to `async_client` as `verify`; TLS verification stays on. A live test fails the day
  the server sends its chain again. Thanks to Felix85397.
- **`cerca_giurisprudenza_amministrativa` says that `numero` does not override `query` (#211):**
  leave `query` empty, or use a word surely in the provvedimento, when searching by number.
- **FOI index through October 2026 (#210).** September 104,3 and October 105,4 (base 2025=100;
  126,6 and 128,0 in the 2015 series), with their official annual and two-year changes, from the
  ISTAT comunicati in GU n. 248 of 24-10-2026 (26A05582) and n. 274 of 24-11-2026 (26A06116);
  August's changes cite the September comunicato's table. `scripts/refresh_data.py` now takes the
  period right above the index on the ISTAT page, whose header metadata may lag a month: it would
  have filed October's value as September.
- **TAR and Consiglio di Stato searches answer again after the portal upgrade of December 2026
  (#211).** `cerca_giurisprudenza_amministrativa`, `giurisprudenza_amm_su_norma` and
  `ultimi_provvedimenti_amm` said «nessun provvedimento» to every query: the search moved to
  `/it/web/guest/decisione-e-pareri`, its form action switched to `jakarta.portlet.action` and lost
  `p_auth`, `searchModeRadio` became `searchMode`, the portal now wants the search button's own
  field (`findBtn`) or serves the empty form again, and the results are cards with a new count. The
  reader follows the new shape and stays strict: a page with neither the count nor the «0 risultati
  trovati!» banner, results announced but none readable, or a card without number or document URL is
  a source error (`source_down`, «la pagina dei risultati è cambiata»), never «no results». An HTML
  document's URL is read from the card's copy button, since its «Visualizza» link is `#`.
  `leggi_provvedimento_amm` reads a provvedimento filed as PDF again: mdp now serves it as an HTML
  page of its own layout (`registry`, `court`, `pronouncement`, `body` paragraphs), which was taken
  for the error page; the heading, type, number and date of publication are read from it too.
  Thanks to Felix85397 for the report and the diagnosis.
- **Interest periods start on the first day of interest (#201, LI-099).** `interessi_legali`,
  `interessi_mora`, `interessi_acconti` and `interessi_corso_causa` count from the day after the date
  passed in (dies a quo non computatur), but their first period showed that date as `dal`: «dal
  2026-04-12 al 2026-06-30, giorni 79», where the 79 days run from 13 April. A draft that copied `dal`
  stated a start one day early. Every period now begins on its first day of interest: the day after
  `data_inizio`, after each part payment in `interessi_acconti`, after the claim and after the
  judgment in `interessi_corso_causa`, so the periods follow one another without overlapping.
  **No amount changed**; the golden reference moves only in `dal`.
- **Act models and two calculators: seven findings of a drafting trial (#195).** Each norm was read on
  the text in force on Normattiva on 2026-11-22.
  - **Tier 3 routes named resources that do not exist.** 34 models pointed to
    `legal://modelli-atti/{introduttivi,esecuzione,istanze,notifiche-varianti,pct,stragiudiziale}`,
    which the server never registered («Unknown resource»). They now name
    `legal://riferimenti/modelli-atti-catalogo`, and `genera_modello_atto` says that no per-type text
    model exists: the act is composed from the fields, references and warnings it returns (the
    `genera-atto` skill and the catalog say the same). `resource_modello` keeps its name. A new test
    fails when a route names a resource, a tool or a `tool_calcolo` the server does not register.
  - **`atto_di_precetto`.** Its first warning opened with the art. 644 c.p.c. term, which belongs to
    the decreto ingiuntivo. The warnings now give art. 481 (inefficacy after ninety days from
    notification, suspended by an opposition until art. 627) and the content of art. 480: the term of
    at least ten days; under penalty of nullity, the parts and the date of notification of the title;
    in a sentence of its own, the over-indebtedness warning, the court competent for enforcement and,
    for a precetto the party signs personally, residence, PEC or domicilio digitale. `tool_calcolo` adds
    `interessi_corso_causa` and `interessi_acconti`, and prices the fee with `modello_notula` on the
    precetto's own D.M. 55/2014 table instead of the cognition phases of `parcella_avvocato_civile`.
  - **`decreto_ingiuntivo_ordinario` and `decreto_ingiuntivo_professionale`** price the monitorio
    with `modello_notula(tipo_procedimento='decreto_ingiuntivo')`, single phase; the
    `decreto_ingiuntivo` and `interessi_mora` chaining hints and the `recupero-credito` skill say
    the same, and that the fee is `totale_onorari`: `totale_notula` already holds the contributo
    unificato and the anticipazione forfettaria.
  - **`data_inizio` of the interest tools.** `interessi_mora` counts from the day after `data_inizio`,
    as art. 4 co. 1 D.Lgs. 231/2002 wants («dal giorno successivo alla scadenza del termine per il
    pagamento»), but described it as the «data di decorrenza»: models passed the first day of
    interest and lost one day per period. The parameter is now the due date, and the models that feed
    `interessi_mora`, the `recupero-credito` skill and the `/interessi` command say so.
    `interessi_legali`, `interessi_acconti`, `interessi_tasso_fisso` and `interessi_corso_causa` follow
    the same day count and now describe it the same way. **No computation changed.**
  - **`sollecito_formale_mora`** keeps `rivalutazione_monetaria` only behind a warning: on a
    commercial credit with D.Lgs. 231/2002 interest it is the greater damage of art. 1224 co. 2 c.c.,
    to be claimed and proved, not due when the default-interest rate was agreed, and only for the part
    above the default interest; the two are not added.
  - **`verifica_mediazione_obbligatoria`.** «contratti d'opera» answered `obbligatoria: false`
    although art. 5 co. 1 D.Lgs. 28/2010 lists «opera»: apostrophes, articles and prepositions («d'»,
    «di», «del»…) no longer count, so «contratto d'opera» and «Contratti di opera» match
    `contratti_opera`, and every item of art. 5 co. 1 written in the norm's own words matches,
    including «contratti assicurativi, bancari e finanziari», which names three matters of the table
    at once (`materia_trovata` lists them, comma-separated). **Behaviour change:** a matter the tool does not recognise answers
    `obbligatoria: null` («non determinabile», with the list of art. 5 co. 1 to check), no longer
    `false`, which exposed the claim to improcedibility (art. 5 co. 2). `false` stays only for
    circolazione stradale, a known matter outside the list (negoziazione assistita instead). The 21
    matters of the table match art. 5 co. 1 in force.
- **`decreto_ingiuntivo`: interest by kind of credit, both grounds of art. 642 co. 2, the invoice model
  (#203, #202, LI-098).** The draft always asked for «interessi legali dalla messa in mora al saldo».
  Each norm was read through `cite_law` on 2026-11-26.
  - **New `tipo_credito='commerciale'`**, for the price of a commercial transaction (D.Lgs. 231/2002,
    art. 2 co. 1 lett. a): late-payment interest at the rate of art. 5, from the day after the due date
    of each invoice, with no formal demand (art. 4 co. 1), and the 40 euro lump sum of art. 6 co. 2 for
    each invoice not paid on time (CJEU C-78/22: one for each late payment). Warnings cover the greater
    loss, a rate agreed between businesses (art. 5 co. 1, within art. 7; not with a public
    administration) and transactions concluded before 2013 (LI-101). The draft points to the
    `decreto_ingiuntivo_fatture` model. That model routed to `tipo_credito='fatture'`, a value the tool
    refused; it now passes `commerciale`, and a test calls the tool with the fixed parameters of every
    decreto ingiuntivo model.
  - **Ordinary credit.** Interest at the legal rate from the day the credit became liquid and due, by
    operation of law (art. 1282 co. 1 c.c.), and from the claim at the rate of art. 1284 co. 4 c.c. A
    warning gives the limits of both norms: what the law or the title provides otherwise, rents only from
    the formal demand (art. 1282 co. 2), co. 4 only if the parties did not fix the rate. The
    `decreto_ingiuntivo_ordinario` model sends a commercial credit to `decreto_ingiuntivo_fatture`.
  - **Provisional enforcement.** For an ordinary, commercial or labour credit the draft gives both
    grounds of art. 642 co. 2 c.p.c., the danger of serious prejudice or documentation signed by the
    debtor proving the right, one per line, and asks to keep the one that applies (before, only the
    danger). Professional, condominium and bill-of-exchange credits keep their grounds.
  - **The other kinds of credit, each from its own rules (LI-101).** No kind asks any more for
    interest «dalla messa in mora». Norms read on 2026-11-26; the legge cambiaria, in the annex of
    R.D. 1669/1933, through `fetch_law_article`, since `cite_law` does not reach it.
    - Professional: the tool does not know the client, so the draft gives two alternatives. For a
      business or public administration client, the commercial clause: a professional is an
      «imprenditore» (D.Lgs. 231/2002, art. 2 co. 1 lett. a and c). For any other client, the
      ordinary clause.
    - Condominium: interest from each instalment of the contributions due under the approved
      apportionment (art. 63 disp. att. c.c., art. 1282 c.c.), and from the claim at the co. 4 rate.
    - Bill of exchange: interest at the legal rate from maturity until the claim, then at the co. 4
      rate, plus protest and other costs (art. 55 R.D. 1669/1933, also in the direct action, artt. 33
      and 103). A rate stated in the bill replaces both until payment (warning).
    - Labour credit: legal interest and the greater loss from the fall in value, from the day each
      credit accrued (art. 429 co. 3 c.p.c., art. 150 disp. att. c.p.c.). A warning says that for
      public employees interest is deducted from the revaluation (art. 16 co. 6 L. 412/1991 and
      art. 22 co. 36 L. 724/1994; Corte cost. 459/2000 for private employees).
  - **#202, warning only.** `interessi_acconti` and the `atto_di_precetto` model say that it applies the
    legal rate of art. 1284 co. 1 c.c. only, and name `interessi_corso_causa` for the co. 4 rate, which
    takes no part payments. A rate choice on `interessi_acconti` is left to a later release.
- **`cookie-audit`: the newsletter-form probe reads the form's real address (#175).** It read
  the form's `action` property, which a field named «action» inside the form hides (WordPress
  forms posting to `admin-ajax.php` have one): the probe threw on any page with such a form, and
  reported none of the page's forms. It now reads the
  `action` attribute, resolved against the page as the browser does.
- **`cerca_ddl` and `ddl_su_norma`: a long search no longer reads as «Senato unreachable» (#185).**
  The dati.senato.it WAF answers 403 to any GET whose path and query string exceed 2048 bytes,
  whatever the query says (verified live: 2048 answers, 2049 does not), and POST is refused too.
  With words of average length, a search of thirteen terms, or six with every filter on, crossed it
  and came back as `source_down`. The SPARQL queries now travel with their whitespace collapsed,
  which leaves room for one or two terms more with the same results (checked live against the
  previous queries). A search that
  still does not fit is refused before the request, with the reason and what to shorten, and so
  is an `iter_ddl` atto with an absurd run of suffixes («S.1-B-B-B…»). A bare
  string passed to `search_ddl` in place of a list of term groups, which turned «codice della
  strada» into seventeen one-letter clauses, now raises `TypeError`. New live tests run the real
  `search_ddl` and pin the 2048-byte limit.
- `plugin/README.md` said 23 skills in its English summary: the plugin ships 30 (and 235 tools, 9 commands, 6 agents).
- **Act models whose warnings cost the act or the right (G-493, from the 2.17.2 hotfix).** Each was
  reread on the text in force on Normattiva. Only these models were reread; the others are unchanged
  (the istanza di esecutorietà model, for one, still counts «40 giorni + 10»).
  - `opposizione_decreto_ingiuntivo` and `relata_pec_opposizione_di` gave «40 giorni dalla notifica».
    The term is the one the decree fixes (art. 641 co. 1-2 c.p.c.): 40 days, down to 10 or up to 60
    for giusti motivi; 50 days, down to 20, for a debtor in another EU State; 60, between 30 and
    120, elsewhere. A late opposition is admitted only under art. 650: no timely knowledge of the
    decree (irregular notification, caso fortuito, forza maggiore) or, after C. Cost. 120/1976,
    knowledge of it but no way to oppose in time for caso fortuito or forza maggiore; never past ten
    days from the first act of execution. The opposition model is now the atto introduttivo
    (before the giudice di pace, ricorso semplificato, art. 316 co. 1; before the tribunale,
    citazione, or ricorso in the rito semplificato, art. 281-decies co. 3), with the art. 645 co. 3
    hearing and a field for the term in the decree. The `decreto_ingiuntivo` tool's
    `termini.opposizione` says the same, and so do the `legal://riferimenti/termini-processuali`
    table and the `legal://riferimenti/checklist-decreto-ingiuntivo` checklist, whose istanza di
    esecutorietà no longer waits «40 giorni» but the term fixed in the decree.
  - `avviso_543_5_cpc` was addressed to the debtor. It is notified to the third party, with the
    numero di ruolo, and, notified, deposited in the file, both by the hearing date; otherwise the
    pignoramento is inefficace (towards the third parties whose notice is not notified or
    deposited, art. 543 co. 5 c.p.c.). Fields for the numero di ruolo and the hearing date.
  - `vendita_immobili` asked to attach an expert valuation (art. 568) and pointed to the catasto
    calculator. The judge sets the market value on the parties' elements and the art. 569 expert's;
    what the creditor deposits, within the art. 497 term, is the catasto extract and the
    twenty-year certificates, or a notarial certificate, on pain of inefficacia, with the
    transcription cancelled and, without other goods, the process extinguished (art. 567 co. 2-3).
    The art. 501 ten-day wait is stated too.
  - The live test that certified «40 giorni» as correct now checks the decree's term, with rows for
    the other models; `cite_law` names an annex as «Testo tratto da: …» (it read «dall'CODICE
    CIVILE» for a part without «Allegato» in its name).
- **The legge Basevi cited as a «d.lgs.» was refused.** A D.Lgs.C.P.S. is a decreto legislativo of the
  Capo provvisorio dello Stato, and «art. 26 d.lgs. 1577/1947» is how it is cited; since its heading
  type was measured (G-440) the page counted as another act's, and only «D.Lgs.C.P.S. 1577/1947» or
  «legge Basevi» read it. A «d.lgs.» now also takes the heading «DECRETO LEGISLATIVO DEL CAPO
  PROVVISORIO DELLO STATO», dated by its title like any d.lgs.; cited as a legge, or another type, it
  is still another act. No cache holds the refusal: a date not found is never kept.
- **Amendments whose entry into force was deferred, served as in force (#172).** Normattiva dated the
  versions carrying art. 27 of d.lgs. 116/2017 (giudice di pace reform) by superseded dates of its
  entry-into-force chain (31/10/2021, 2025) and served them as the text in force, `ESATTO`, although
  the articles' own update notes defer them to 31/10/2027 (d.l. 100/2026). The notes' dated
  entry-into-force clauses are now read (`lib/visualex/vigenza_differita.py`; the latest note of each
  provision wins). When one falls after today, the article's table of updates decides: the latest
  version carries only the deferred act and the acts that deferred it, so the previous version is
  served as the text in force (case A, e.g. art. 7 c.p.c., version 01/01/2023-30/10/2025); the
  article itself was inserted by the deferred act, so it is not in force yet (art. 15-bis c.p.c.);
  otherwise no version is the text in force and it is said (case B, art. 543 c.p.c.). Always
  `INDICATIVO`, with a notice naming the note and the date, and `upcoming` {amended, 2027-10-31};
  `cite_law` JSON carries `rinvio`, and `verifica_citazioni` says it, also when the table of updates
  could not be read (or was read only in part) to tell which text is in force. `storia_norma` and
  `api.modifiche_articolo` name the version Normattiva wrongly gives as in force, `INDICATIVO`, from
  the notes of the page the walk already reads (no request more). Checked live on the 20 articles of
  the c.p.c. and c.c. that carry the note.
- **A false deferral notice on the articles of the 2005-2006 esecuzioni reform (#177).** Since #179,
  arts. 567 and 569 c.p.c. (and every article d.l. 35/2005 touched) came out `INDICATIVO` with «non è
  stato possibile leggere sull'art. 2, comma 3-sexies … se quella data è stata rinviata ancora». Their
  notes move that entry into force from 1/1/2006 to 1/3/2006, a chain read live as possibly stale.
  The comma defers part of an article («Le disposizioni di cui ai commi 3, lettera e) …»), so it was
  «not known» before its dates were looked at, and each reading also walked the article's versions
  since 2005. A comma all of whose dates have passed (every date it states, with an entry-into-force
  formula or not) and with no exception or derogation now defers nothing, whatever part it names:
  the articles are `ESATTO` again with no notice, and no table is read. A comma with an exception
  or derogation («salvo», «fatte salve», «ad eccezione», «ad esclusione», «eccettuati», «fuorché»,
  «fermo restando», «in deroga», «diversamente disposto/previsto/stabilito» …) stays not known even
  with past dates, since it may defer
  elsewhere; so does a spent comma with a date still to come in other words («si applicano a
  decorrere dal …»). A date to come is taken only when the comma states no other date, past or
  future: two dates in one comma may belong to different articles.
- **Two more provisions of art. 27 d.lgs. 116/2017 served as in force, and a case B notice that
  said too much (#177).** A scan of all 32 provisions art. 27 amends found:
  - art. 765 c.p.c. served `ESATTO` with «cancelliere del giudice di pace». Normattiva's notes on that
    page stop at 31/10/2026, never updated to 2027. A chain of notes whose date was moved later and
    has now passed is checked against the provision that sets it: art. 32, comma 3 of d.lgs.
    116/2017, read live as in force today (the page is kept a day). Never a date written in the
    code.
    - One date in that comma still to come: the deferral. The chain also takes the acts of the
      provision's latest table of updates (d.l. 100/2026).
    - All its dates passed, or the comma repealed: nothing is deferred.
    - The provision not readable, or its date not known: a notice without a date, `INDICATIVO`,
      whenever a version read carries the deferred act. The date is not known when the comma has
      no date or more than one future date, or when it may not be the date of what the chain
      defers: an exception («salvo», «ad eccezione», «in deroga» …), only part of an article, or
      another article than the one the notes name.

    Case A now also covers the versions after the deferred one when they carry only the acts that
    deferred it: version 4 (art. 27), then version 5 (d.l. 162/2019), so version 3 («cancelliere del
    tribunale») is served. The deferred act in more than one version stays a case B.
  - art. 73-bis disp. att. c.c. served as repealed, `ESATTO`. Its notes word the deferral «la proroga
    al 31 ottobre 2027 dell'entrata in vigore della presente abrogazione», with or without «che»,
    and that wording is now read. A repealed page goes through case A: version 2 is served with the
    notice, `upcoming` {abrogated, 2027-10-31} and `successione` dated 2027-10-31, `INDICATIVO`.
  - case B notice: it no longer says the text «already contains» the deferred amendments.
    Normattiva may have rewritten them since (art. 518 and 521-bis c.p.c., d.lgs. 164/2024) or never
    applied them (art. 17 l. 108/1996). It now says Normattiva applied later amendments on top, so
    the text may hold them in whole or in part and is not verified as the text in force.

  `storia_norma` and `api.modifiche_articolo` give the same answers. The AKN channel is unchanged
  (#177, point 2).
- **«c.g.c.» was refused as ambiguous.** The key «cgc» of `NOMI_AMBIGUI` caught «c.g.c.» through the
  dotted-acronym collapse, so «art. 190 c.g.c.» (d.lgs. 174/2016) was refused by callers that ask
  for ambiguity first. «cgc» is dropped (no second act was ever named for it) and a name the tables
  resolve is never ambiguous.
- **An EU consolidation CELLAR does not serve (#163).** For reg. (UE) 2022/858 (DLT) and 2025/1106
  (SAFE), CELLAR lists a consolidation that folds a corrigendum in but answers 404 for it in every
  language, and `cite_law` printed httpx's raw «Client error '404 '» line. A consolidation the reader
  chose that folds corrigenda only now falls back to the Official Journal text, with a notice naming
  the corrigendum it lacks, `INDICATIVO`, and `consolidato_non_pubblicato` in the JSON. One that
  folds a real amendment in is refused, readably, never replaced by the OJ text (which would be a
  text no longer in force); the OJ text stays available with `versione="originale"`. A consolidation
  the caller named is never replaced (a readable «not published» error). Any other CELLAR failure
  (5xx, timeout) is a readable error with the CELEX and a «retry later», also for the act's tree and
  recitals.
- **Another act's article under a historical heading.** Asked «art. 1 r.d.lgs. 512/1946» (or a legge,
  r.d., r.d.l. n. 512 of 1946, with the year or the full date), Normattiva serves the page of the
  D.Lgt. 30 marzo 1946, n. 512, and its art. 1 was served as the asked act's: «DECRETO
  LUOGOTENENZIALE» was in no table, so the heading proved nothing. Three historical heading types,
  measured on 1923-1950 pages (decreto luogotenenziale, decreto and decreto legislativo del Capo
  provvisorio dello Stato), now mark such a page as another act's. The caches that may hold such a
  page's reading are not read after the upgrade: Normattiva pages (`normattiva_pagine`, schema 6),
  the versions of an article (`normattiva_aggiornamenti`, schema 3) and the act URL → export map
  (`akn_url_params.json`, marker `intestazione-2`; it never expires, so an old entry would have
  served the other act's export for ever).
- **«Legge sulle locazioni abitative» was refused.** The table typed l. 9 dicembre 1998, n. 431 as a
  decreto legislativo, so every lookup by name was refused as another act; it is a legge.
- **Wrong article for a decree whose text is an annex (G-440).** «art. 1 d.lgs. 175/2024» served
  art. 1 of the testo unico, unlabelled, under the decree's URN: when the decree's page states no
  validity window the export answered from the annex. The decree's own article now answers when the
  URN names it; an article only the annex has is served labelled, and an unlabelled decree page is
  no longer taken for the annex's article. The same rule changes other decrees that approve a code
  in an annex, cited by the decree's number: d.lgs. 104/2010 artt. 1-2 (art. 1 was the c.p.a.'s,
  labelled), d.lgs. 174/2016 artt. 1-2, d.lgs. 79/2011 art. 1 (on both channels: the HTML page is
  dropped and the export answers) and artt. 2-4 on the AKN channel, and r.d. 262/1942 artt. 1-2,
  which served the codice civile's artt. 1-2 unlabelled (a wrong article, now fixed); the codes
  cited by name are unchanged. The citation gate now keeps an annex in an act's identity, so «art. 1
  disp. att. c.p.a.» is no longer the c.p.a.'s art. 1.
- **The replay recorder keeps the live client's session** (`scripts/replay_mcp_outputs.py`).
  It dropped `Set-Cookie` from the response handed to the client, not only from the tape, so
  Normattiva answered the per-version update tables with its session page and `storia_norma`
  was recorded incomplete. Cookies now reach the live client and still never reach the tape.
  The replay calls include `storia_norma` (text, JSON with a period, an unknown act).
- **The plugin says why its server stopped at start.** When the server exited before the
  plugin's first-start relay had handed it the session (an import error, a bad Python), the
  relay's write failed and the client was told «BrokenPipeError» instead of the server's
  exit code; Python 3.14's timing made it common. It now waits briefly and reports
  «server exit N».
- **The server starts on Python 3.14** (#49, by @HeDo88TH). Python 3.14 no longer copies
  a function's annotations in `functools.wraps` (PEP 649), so `termini_183_190_cpc`, the
  one tool flagged both previgente and with its tables declared, lost the type hints of
  its parameters and the server stopped at import with `KeyError: 'data_udienza'`. The
  wrapper now carries them. The library declares Python 3.11 or later, so a pip or uvx
  install on 3.14 hit it; the plugin and the `.mcpb` run 3.12. From the same
  contribution, the annotation audit and two isolated tests also run on Windows.
- **`termini_esecuzioni`: the art. 482 c.p.c. window opened one day early and was
  extended** (decision G-329). For the three `pignoramento_*` types,
  `termine_minimo_10gg` gave notice+10, extended under art. 155, as the date
  enforcement could start. It now gives `primo_giorno_utile` (notice+11) and
  `divieto_fino_al` (notice+10, the last day of the ban). Neither is extended: art. 482
  imposes no act, it protects the debtor. The note presents this as an interpretation,
  since no legitimacy ruling deals with art. 482 and the extension. Example: notice on
  2 March gives the 13th, not the 12th. `finestra_utile` starts on the same day. For a
  `pignoramento_mobiliare` whose first day is a Sunday or a holiday (not a Saturday;
  decision G-405), `avviso_art_519` recalls that seizure on holidays needs the judge's
  authorisation and gives the first day without one; the term itself does not move.
  The ten days are not suspended in August (decision G-407). The answer presents
  this as a widespread view with no verified legitimacy ruling (decision G-414): the
  term comes before enforcement starts, while the terms of enforcement already under
  way are suspended (Cass. 18652/2013, on art. 497). It warns that an early seizure
  would be void and open to an art. 617 opposition. When the last day of the ban is a
  holiday or a Saturday, `data_prudente` gives the day after the deadline extended
  under art. 155 in full, co. 4 (holidays) and co. 5 (Saturday), with the same warning
  (G-414, LI-073). Examples: notice on 16/12/2025 gives the 30th; on 4/3/2026, the
  17th. The new optional
  `termine_precetto_giorni` takes the term stated in the precetto when longer, and
  the answer recalls the immediate enforcement the court may authorise when delay is
  dangerous (`esecuzione_immediata`). When the precetto's term outlasts the 90 days of
  art. 481, `finestra_utile` is null and `avviso_finestra` says the precetto lapses
  before enforcement may start.
- **`termini_esecuzioni`: the art. 481 c.p.c. term is no longer extended on a
  Saturday, and explains its reading** (decisions G-408, G-414). The 90 days carry no
  August suspension. A holiday is still extended to the next non-holiday day (art. 155
  co. 4 as a general principle). A Saturday is not, since co. 5 covers procedural acts
  and a seizure can be carried out on a Saturday. Example: notice on 1 June 2025 gives
  Saturday 30 August 2025, no longer Monday 1 September. The note says the term is a
  time limit for loss of rights (Cass. 11578/2005). `sospensione_feriale` names the
  contrary merits decision that applies the suspension (Trib. Vicenza 22/3/2012),
  whose deadline would come later. `avviso_opposizione` recalls that an opposition to
  the precetto suspends the term until the proceedings resume (art. 481 co. 2, art.
  627).
- **An act cited with its full date is never read as another act served in its place**
  (#136, #146 follow-up). Normattiva's resolver does not check the act's type with a full
  date either: the address of a D.M. 7 agosto 1990, n. 241 serves L. 7 agosto 1990, n. 241,
  and `cite_law("art. 3 D.M. 7 agosto 1990, n. 241")` would have answered with the law's
  art. 3.
  - **Every page a reader downloads is checked** against the act its address asks for
    (`scraper.controlla_intestazione`): the article page, an article's parts, the tree, the
    index, the full text, the act's page before the Akoma Ntoso export and the update
    tables. A heading that names another known type, another number, another year or
    (with a full date) another day is `atto_non_trovato`, naming the page. A page that
    cannot be compared (no act heading, a type no table knows, a fragment) is never refused.
  - **A wrong day is another act.** «L. 8 agosto 1990, n. 241» is served L. 7 agosto 1990,
    n. 241: refused, with the right date in the error.
  - **Caches kept before the check are not read.** The day's page cache
    (`normattiva_pagine`, schema 5) and the export's address index
    (`akn_url_params.json`, whose entries now carry the mark of the check) skip the page
    when warm, so their older records are ignored; each act's page is read once more.
  - **A guard test** (`tests/unit/test_intestazione_guardia.py`) fails when a function
    opens a Normattiva client without the check, unless it is listed with its reason.
- **A law or d.lgs. cited by its year is never read as another act served in its place**
  (#146). For the types whose page title is verified (laws, d.lgs., decree-laws, d.P.R. …),
  `risolvi_atto` already said `atto_non_trovato` when Normattiva served another act's page,
  but the readers then fetched the article through the year-only address, which serves
  that other act: `cite_law("art. 3 d.lgs. 241/1990")` answered with art. 3 of L. 7 agosto
  1990, n. 241 under a d.lgs. URN. When the page's heading names another known type, year
  or number, every reader now refuses («nessun atto … la pagina restituita è «LEGGE 7
  agosto 1990, n. 241»»), as for the decrees of #136; the `fetch_act_index` tool checks
  the page it reads anyway. A page that cannot be read keeps the year-only address, as
  before. A citation with the wrong sub-type is now refused too, where the year-only
  address used to read the act under the wrong label: «R.D. 1825/1924» is served «REGIO
  DECRETO-LEGGE 13 novembre 1924, n. 1825»; the error names the page so the citation can
  be corrected.
  `verifica_citazioni` reports such a reference as «non trovata», with the page served in
  its note.
- **The readers say `atto_non_trovato` when the page served is another act's** (#136,
  #146). `testo_articolo`, `albero_atto`, `testo_atto`, `indice_atto` and
  `modifiche_articolo` answered `verifica_non_disponibile`, which reads as «retry»; for a
  page that names another act, retrying is vain. The new value is added to `EsitoNorma`
  (additive); a page that could not be read or verified is still
  `verifica_non_disponibile`. `docs/api.md` also says that the heading «DECRETO» does not
  name the ministry: two ministerial decrees with the same number and year would both pass.
- **A decree cited by its year is no longer read as the law Normattiva serves in its place**
  (#136). Asked for a ministerial decree, a DPCM or a d.lgs.lgt. by its year, Normattiva's
  resolver does not check the type: for a DPCM n. 158 of 2014 it serves L. 17 ottobre 2014,
  n. 158, and for a D.M. n. 241 of 1990 L. 7 agosto 1990, n. 241. These types were dated by the
  page's ELI date alone, so `risolvi_atto` answered `trovato` with the law's date, and the
  readers of a year-only act would have read the law at that date.
  - **The heading must name the act.** The date is taken only when the page's heading
    names the asked type (a table of headings measured on real pages: «DECRETO» for a D.M.,
    «DECRETO DEL PRESIDENTE DEL CONSIGLIO DEI MINISTRI», «DECRETO LEGISLATIVO
    LUOGOTENENZIALE» and «DECRETO-LEGGE LUOGOTENENZIALE»), with the asked year and number.
    The date is the heading's day; an ELI date that disagrees with it makes the answer
    transient.
  - **Another act.** A heading of a known type that is not the asked one, or another year or
    number (none, for an act without one), is `atto_non_trovato`, naming the page served.
  - **Not verifiable.** A heading whose type is in no table, or a page without heading, is
    `fonte_non_raggiungibile`, never kept, and never dated by its ELI date. The readers never
    fall back on the year-only URN for these types either, which would serve the same law:
    when the page cannot be read or verified now (a network error, an error page, no
    heading), they refuse and say to retry or give the full date.
  - **Every reader refuses it.** `testo_articolo`, the article of an annex, the future
    version, `albero_atto`, `testo_atto`, `indice_atto` (the AKN export and the index, also
    with the export disabled), `modifiche_articolo`, `cite_law` and the `fetch_act_index`
    tool answer with the error and ask Normattiva nothing more (`atto_non_trovato` for
    another act's page, `verifica_non_disponibile` for a page not verified now).
  - **Headings without a number.** An act heading without «, n. …» («DECRETO DEL PRESIDENTE
    DEL CONSIGLIO DEI MINISTRI 8 marzo 2020») now counts as an act's heading, not as a page
    without one.
- **`fetch_full_act` without the Akoma Ntoso export reads every article and every part of
  an article, and says what it could not read** (#106). The article-by-article reading of
  the Normattiva page kept one tree entry per article number, and called the result
  complete. On L. 213/2023 it carried 188,540 characters against the export's 500,423.
  - **Every part of a split article is read** («1 (commi 1-100)» … «1 (commi 501-561)»), in
    the tree's order, with the session the act's page set. It used to read the first part
    only. A part's page must name the part's commi, or it is not taken (with a dead session
    Normattiva answers with another part); a part whose commi the tree does not state in a
    form the reader knows is not taken either, nor a page whose visible line names another
    article (two articles split into the same commi). A page with an empty body is an entry
    not read.
  - **Every article with a suffix is read.** Arts. 2, 2-bis and 2-ter share one article id
    on Normattiva (2-quaterdecies and 2-quaterdecies.1 one sub-id): all but the first were
    dropped. On the trees counted on 2 Nov 2026: 30 articles of D.Lgs. 196/2003 (arts. 2-bis
    to 2-septiesdecies among them), 14 of D.Lgs. 36/2023; 260 on the codice civile tree kept
    in the tests.
  - **The older versions' entries are never read** («orig.», «agg.N», `art.imUpdate=true`).
    The original text of an article Normattiva now lists under another group was read as
    one more article: 25 outdated texts on D.Lgs. 196/2003, 1 on D.Lgs. 36/2023, 172 on the
    codice civile tree.
  - **What is missing is said**, in an «**Avviso**» line under the header of every window:
    the entries that could not be read («art. 1 (commi 201-300)», «Allegato I»), and the
    entries with parts Normattiva publishes as images only («Parte di provvedimento in
    formato grafico»: the budget law's tables), with the act's page. An entry not read makes
    the reading incomplete, as before (a later window then asks to start again); a part in
    graphic form does not, since Normattiva has no text for it. A reading that falls back on
    the act's own page (no tree, or no entry with a text) now says so too.
  - **`download_law_pdf`** adds the same lines to its answer and prints them in the PDF,
    under the source; **`api.testo_atto`** gains `completo` and `avvisi` (additions with
    defaults, see `docs/api.md`). From the export, `completo` covers the act's articles: the
    export's text leaves the annexes out, and says so (#139, below).
  - **The citation gate** skips the «**Avviso**» lines when it drops the line a later
    window may have cut, in both readers.
  - **Measured live on 2 Nov 2026** (walk with `AKN_DISABLED=1`, against the export):
    L. 213/2023 from 32 entries and 188,540 characters to 37 and 546,473 (export: 500,423;
    the walk also carries the annexes' text, which the export's text leaves out), five
    annexes named as having parts in graphic form; D.Lgs. 231/2001 from 85 entries and
    117,582 characters to 110 and 158,924 (the export has 110 articles: the walk now reads
    its articles with a suffix, 25-bis and the like); L. 604/1966 (29,425) unchanged; no
    notice on either. Requests: one per entry, as before (L. 213/2023: 33 to 38; D.Lgs.
    231/2001: 86 to 111).
- **`fetch_full_act` says which parts the export's text leaves out, and reads the text in
  force today without it** (#139).
  - **The export's annexes.** The Akoma Ntoso text is the act's body: its annexes were left
    out with no word, under `completo: True`. An «**Avviso**» now names them («Parti
    dell'atto non incluse nel testo: Allegato I, Allegato II, …») with the act's page at
    today's date, the export's own; for a
    codice, its Dispositivo and its other parts (the preleggi of the c.c.). The annexes
    without articles count too: the 11 attachments of L. 213/2023 (tables), which the parser
    did not keep. `ParsedAct.annessi` lists them; the export cache moves to schema 7, so acts
    parsed before are fetched again.
  - **Today's text without the export.** The walk read the undated act page, whose tree
    lists each article's newest version: on 2 Nov 2026 the six parts of art. 1 L. 213/2023
    were the version in force from 1 Jan 2027. The act is now read at today's date
    (`!vig=`, the Italian day), as `cite_law` already re-asks an undated page; an entry
    whose page states a window that does not hold today is not taken, and an «**Avviso**»
    names it with its window («art. 1 (commi 1-100) (in vigore dal 1/1/2027)») and links the
    act at today's date; `completo: False`. Such a reading is the same all day, so its later
    windows are still served (it is kept for paging, as a complete one). When no entry has
    a text in force today, the answer is that notice, never the act page's own body.
  - **The annex in a notice's name.** An annex article is labelled «art. 1» in the tree,
    like the act's own: notices now name it «Allegato I.1, art. 1».
- **`api.risolvi_atto` says «another act» only when the page's heading names one** (#113 E).
  A Normattiva page with an act's ELI date or `eli:title` but no act heading
  («LEGGE 7 agosto 1990, n. 241») was read as another act's page, so the act came back
  `atto_non_trovato`. Such a page is a markup change, not evidence about the act: it is
  now `fonte_non_raggiungibile` («pagina senza l'intestazione dell'atto»), never kept in
  memory, and asked again on the next call. `scraper.normattiva_page_problem` returns the
  new code `"senza_intestazione"` for it; an act page with its heading (or the
  Constitution's, headed «COSTITUZIONE») is unchanged.
- **`act_dates.json` follows the cache configuration within one process** (#113 D). The
  dates file was read once per process, so a later `configurazione(cache_dir=…)` or
  `cache=…` never read the other directory, and a disk switched on after the first
  reading was never read. The file is now read again when the pair (disk on, directory)
  changes; the dates already found in the process stay in memory, as in the other
  in-memory caches.
- **The Gazzetta's editorial notes of an article are read, beside its text (issue #119).**
  When an act is published with notes («Note all'art. 13: …»), Normattiva keeps them on the
  original text and on the current text of an article never amended. Neither the page's
  extractor nor the Akoma Ntoso renderer read them, so they never reached the reader.
  - **What they are.** The competent administration drafts them under art. 10 d.P.R.
    1092/1985 only to help the reading. They have no normative value, and where they
    transcribe another provision the text is that of the day of publication.
  - **Where they go.** They are read into a field of their own, `note_redazionali`
    (`NotaRedazionale`: `intestazione`, `testo`, `ordine`). They never go into
    `article_text`, which stays VisuaLex's byte for byte, and they are never mixed with
    `note_aggiornamento`.
  - **Which ones (LI-058).** Only the «Note all'art. N» sections. Not the «Avvertenza», and
    not the «Note alle premesse» that art. 1 carries about the act's preamble.
  - **Both channels.** The page's `div.note-akn` and the export's `authorialNote` give the
    same sections.
  - **Output.** `cite_law(formato="json")` carries `note_redazionali` and
    `note_redazionali_nel_testo`. In markdown, `cite_law` and `fetch_law_article` give one
    line under the text, never their words: the notes exist, have no normative value (art.
    10 d.P.R. 1092/1985), transcribe texts as of the publication date, and the JSON has
    them.
  - **The JSON caps them at 8,000 characters.** They reach 60,000 on a long original text,
    enough to break a client's output cap. Past the cap, `note_redazionali_troncate` is `true`,
    `note_redazionali_caratteri` gives their whole length, the note cut short ends with «[…]»,
    and the markdown line says how much the JSON carries. The library keeps them whole.
  - **Headings.** A heading is matched in any case. A line naming another act's article
    («Nota all'art. 14 della legge 400/1988:») is never taken for one.
  - **Cache.** The export's cache keeps the notes; an export kept before this version
    gives `None` («not read»), never «none».
- **The citation gate checks the comma of an article read in parts.** An article
  Normattiva splits comes from `cite_law` one part at a time, with «testo parziale:
  commi a-b di N». The gate credited the whole article from any part, so an answer
  could cite «art. 1, comma 773, L. 296/2006» after reading commi 1-100 only.
  - **What the gate records.** The commi read for each (act, article). A citation naming
    a comma outside every range read is asked to read it («cite_law con il comma 773:
    è stata letta solo un'altra parte dell'articolo»).
  - **What is credited as before.** A citation without a comma, an article read whole at
    least once, and an article never split. The ranges of
    several reads add up, and a «-bis» comma sits after its number.
  - **A part not named.** «testo parziale: una sola parte di N» is a partial read that
    credits no comma.
  - **Both readers.** The server's reader (`core/citazioni`) and the hook's stdlib fallback
    agree on the forms the tests list, also before the article («il comma 773 dell'art.
    1»). The fallback is a smaller reader, not a copy of the server's. A test builds the
    notice with the server's own `avviso_parziale` and checks that both readers read it.
  - **Fallback reader fix.** It now credits a `cite_law` whose reference names a comma, which
    it did not read before.
  - **Known limits.**
    - Only the first comma after the article is read: in «art. 1, comma 50, lett. a),
      comma 773, L. 296/2006» the server's reader checks comma 50 only, and the fallback
      does not see that citation.
    - A plural form («art. 1, commi 773 e 774, L. 296/2006», «commi 773-775») is invisible
      to the gate: neither reader takes it for a citation, as before this change.
    - `fetch_full_act` credits its articles but never as read whole: its Normattiva-page
      fallback may miss a part of a split article (since #106 its answer then says so in an
      «Avviso») and its answer does not say which source served it. After a partial `cite_law`, a comma outside the part
      read is asked for even when the whole act was read from Akoma Ntoso.
    - `fetch_full_act` alone, with no partial `cite_law`, still credits any comma of the
      article, also when its Normattiva-page fallback could not read one of its parts (the
      answer's «Avviso» names it, #106).
- **An article Normattiva splits into parts is no longer cut in silence** (3.0 only:
  2.17.1 reads the Akoma Ntoso export, which has the whole article). Normattiva
  serves a very long article in parts: art. 1 L. 296/2006 is 14 parts, «commi 1-100»
  to «commi 1301-1364», and the article's page is the first. Since articles are read
  from their page, `cite_law` gave commi 1-100 as the article, with no notice: comma
  773, cited for the apprentices' contribution rate, was not there.
  - **A comma named in the reference reads its part.** `cite_law` reads the part
    holding the comma the reference names («art. 1, comma 773, L. 296/2006», also «co.
    773», «c. 773», «773° comma», «comma 773-bis»). It costs one request more, made
    with the article page's session, and none when the part is the page's own.
  - **Without a comma.** `cite_law` serves the first part, with the notice «testo
    parziale: commi 1-100 di 1364 (l'articolo è diviso in 14 parti su Normattiva)» and
    the list of the parts. A comma in no part, or a part that cannot be read, is said;
    another part's text never stands in for it.
  - **Library.** `TestoArticolo.parti` (`ParteArticolo`: `progressivo`, `commi_dal`,
    `commi_al`, `url`; `()` when not split, `None` when not a Normattiva page) and
    `testo_parziale`, plus `api.parte_articolo(riferimento, progressivo, *, canale)`
    and `api.parte_del_comma(parti, comma)`. `article_text` stays VisuaLex's.
  - **What is never a key.** The `progressivo` holds for the current tree only, so a
    part read is kept a day under its commi and the tree's `art.versione`, never under
    the progressivo.
  - **Sessions.** A session is kept only after it served the part; a dead one is
    dropped and the part read again with a fresh page.
  - **Robustness.**
    - When the comma's part cannot be read, `verifica_citazioni` says «non verificata»
      (`parte_non_letta`).
    - A part lacking the comma's line is said.
    - `parte_articolo(..., canale="akn")` is `non_supportata`.
    - The library reads the comma of a reference string, also after the act when the
      reference cites one article only («art. 1 L. 296/2006, comma 773»).
    - `_parse_reference` reads «comma 773-bis», «c. 773», «commi 773 e 774» and «773°
      comma», as the comma reader does, in linear time.
  - **Agreed shape.** The shape is agreed with VisuaLex.
  - **Tests.** Live gate `tests/unit/test_parti_articolo_live.py` (3 requests); the
    INPS apprentice gate now cites comma 773.
- **`api.leggi_provvedimento_amministrativo` reads the number as «N/AAAA».** The
  reader gives a TAR/CdS decision's number as «1918/2026» (from the page, as from the
  XML). The api took its first four digits as the year: parere n. 1918/2026 became
  «anno 1918». Sentenza n. 17/2021 lost its year. Now `numero` and `anno` are 1918 and
  2026; the portal's 9-digit form («202614035») is still read.
- **TMview's refusals are said as such.** When TMview turns a request away with HTTP
  401/403 (since 2026-10-29 its trademark-detail endpoint answers `{"error":"Forbidden"}`
  while the search still works), `leggi_marchio`, `cerca_marchi` and
  `verifica_anteriorita_marchio` say «TMview ha rifiutato la richiesta (HTTP 403)». They
  add that this does not mean the mark does not exist, and that the record is on
  www.tmdn.org. Before, the answer was «non raggiungibile», followed by httpx's English
  message with the request URL. A refusal is not retried.
- **`leggi_marchio` gives a partial record when TMview refuses the detail** (#124). The
  refusal is the source's, and nothing tries to get around it. The tool asks the search
  endpoint for the same mark, using the application-number field of TMview's advanced
  search and taking a hit only if its ST13 is the one asked. The answer is headed «Scheda
  parziale» and names the refusal (HTTP 403, since 29/10/2026). It gives what the search has
  (holder, Nice classes, status, dates) and lists what is missing: goods and services per
  class, representative, the holder's nationality, the status date and the publications.
  It ends with the link to the record on TMview, for a browser. When the search finds
  nothing, or the ST13 cannot be searched by number, or the search fails as well, the
  answer is the refusal plus that link. When the search reports more marks than the page
  read, a miss is said as «non è tra i primi N risultati», never as «nessun marchio». `verifica_anteriorita_marchio` now says it works
  from the search data only and does not compare goods and services. The live tests accept
  two outcomes, the full record or the declared partial one, so they pass whether or not
  TMview lifts the block.
- **`leggi_provvedimento_amm` reads the full text again.** Since October 2026 the
  portal's document address (`mdp.giustizia-amministrativa.it/visualizza/`) serves the
  provvedimento as an HTML page instead of the `<GA>` XML, and every reading answered
  «pagina di errore». The reader now recognises the page by its own markup before
  testing for the error page (which is HTML too, and still reported as an error, never
  read as text). It takes the court, the type, the number of the «REG.PROV.COLL.» line
  and the «Pubblicato il» date, so the **Estremi** line is unchanged («Sentenza n.
  17/2021, pubblicata il 09/11/2021»). A parere gives «Parere n. 1918/2026»; its date is
  the dispatch date, so it is not reported as a publication date. No text is dropped:
  paragraphs, list items, quotations, headings, table rows and loose text after a line
  break are all read. AP 17/2021 comes to 106,878 characters, against 106,448 for its XML
  body. The page carries no markup or embedded emblem. The 15,000-character cut still
  keeps the dispositivo, from the last block that opens with «P.Q.M.», «P.Q.M.:»,
  «p.q.m.» or «PER QUESTI MOTIVI». When none is found, the note says «dispositivo non
  individuato». The XML is still read when the portal serves it. Fixtures: trimmed copies
  of the real pages of Ad. Plen. n. 17/2021 (private parties and lawyers pseudonymised)
  and parere n. 1918/2026, and of the portal's error page.
- **The update notes of a Normattiva article are back** (3.0 only: 2.17.1 reads
  the Akoma Ntoso export, which carries them). Since articles are read from their
  page, an article set out in comma divs came without its «AGGIORNAMENTO (n)»
  notes and without any notice. VisuaLex's extractor drops them for that shape
  and for the plain-text one, and keeps them for a code's article.
  - **What a lawyer saw.** Art. 3 d.lgs. 23/2015 printed «di importo pari a due
    mensilità … per ogni anno di servizio» with no word of C. cost. 194/2018, which
    declared those words unconstitutional.
  - **Library.** `article_text` stays VisuaLex's, byte for byte. The notes are read
    from the same page into `TestoArticolo.note_aggiornamento`, a tuple of the new
    `NotaAggiornamento` (`numero`, `testo`, `ordine`, `corte_costituzionale`), in page
    order. It is `()` for a page without notes and `None` when the text is not a
    Normattiva page's. `note_non_lette` and the avviso «note di aggiornamento non
    lette: verificare su Normattiva» flag a note that cannot be read, a «((n))» with
    no note n, and a heading outside the known markup. A comma renumbered «((6)).»
    and a year «((2025))» are not calls.
  - **MCP tools.** `cite_law` and `fetch_law_article` print the notes under the text,
    in an «Aggiornamenti» section, unless the text already carries them (a code's
    article: never twice). `cite_law(formato="json")` carries `note_aggiornamento`,
    `note_non_lette` and `note_nel_testo`.
  - **Cache.** The page cache's records now carry the notes (`normattiva_pagine`
    schema 3: older records are read again).
  - **Agreed shape.** The shape is agreed with VisuaLex. A future «notes on request»
    switch will never cover these notes.
  - **Live gate.** `tests/unit/test_note_aggiornamento_live.py`, 5 articles, serial.
    The live phrase checks now read the text with its notes
    (`tests/unit/_norme_live.py`).
- **TUIR, TUB, TUF and the Testo unico sicurezza carry their full date.** The
  names `TUIR`, `TUB`, `TUF` and «testo unico sicurezza» resolved to the year
  alone, so `mcp_legal_it.api.leggi_riferimento("art. 1 TUIR")` returned a
  placeholder date (`…:1986-01-01;917`) with `data_risolta=False`. They now
  carry the act's date as Normattiva gives it: d.P.R. 22 dicembre 1986, n. 917;
  d.lgs. 1 settembre 1993, n. 385; d.lgs. 24 febbraio 1998, n. 58; d.lgs.
  9 aprile 2008, n. 81. EU acts keep the year alone, as they are cited. The
  live gate `tests/unit/test_atti_denominati_live.py` now also checks every
  Italian act of `ATTI_NOTI` against Normattiva, one request at a time, and
  refuses an Italian act with the year alone before any request.
- **Act titles from Normattiva read as plain text.** Normattiva escapes the
  title in `eli:title` twice, so `fetch_full_act` showed «Norme  sulla  tutela
  della libert&agrave; e dignit&agrave; dei lavoratori» for L. 300/1970, split
  over three lines under its `#` heading. The titles read from a Normattiva page
  are now kept on one line with single spaces, and the complete character
  references of `eli:title`, the only field Normattiva escapes twice, are
  decoded once more (a bare «&» or «&notizie» stays as it is): «Norme sulla
  tutela della libertà e dignità dei lavoratori, …». The same title reaches
  `mcp_legal_it.api.testo_atto().titolo`.
- **Amounts are written the Italian way in every tool's text.** Python's
  default format put «Euro 25,000.00» in the decreto ingiuntivo, «€1,234.00»
  in quotes and fee notes, «€1092.48» or «€850.0» elsewhere. They now read
  «Euro 25.000,00», «€1.234,00», «€1.092,48», «€850,00». The fix covers:
  - deeds: `decreto_ingiuntivo`, `sfratto_morosita`, `atto_di_precetto`,
    `nota_precisazione_credito`, and the CU note of `note_iscrizione_ruolo`;
  - quotes and fee notes: `preventivo_civile`, `preventivo_stragiudiziale`,
    `preventivo_volontaria_giurisdizione`, `modello_notula`,
    `spese_trasferta_avvocati`;
  - other professionals: `compenso_curatore_fallimentare`,
    `compenso_delegati_vendite`, `fattura_enasarco`;
  - civil procedure: `competenza_giudice`, `gratuito_patrocinio`. Its margin
    no longer prints «+-0,00 €» when it rounds to zero;
  - GDPR: `calcolo_sanzione_gdpr`;
  - ISTAT revaluation: `lettera_adeguamento_canone`, `calcolo_devalutazione`,
    `calcolo_inflazione`;
  - civil fee brackets: «fino a 52.000€», not «fino a 52000€»;
  - property, labour and tax: `spese_condominiali` (lift quota),
    `indennita_licenziamento`, the `regime_forfettario` limit message;
  - fuel price in `spese_trasferta_avvocati`: «1,789 euro/litro», not the
    «1.789» an Italian reads as one thousand seven hundred;
  - interest: the `interessi_acconti` warnings;
  - penal: the conversion rate of `conversione_pena`;
  - attachment: the pension note of `pignoramento_stipendio`.

  Every tool now formats amounts through one helper, `lib/_numeri.numero_it`:
  the module copies call it instead of repeating the code. JSON numbers in
  structured answers are unchanged.
- **A profile no longer prints a false drift warning.** Under any
  `LEGAL_PROFILE`, the first `tools/list` printed «tool_annotations: policy
  names no longer registered: …» to stderr, listing every tool the profile
  only hid. The check now reads the registered tools, so it speaks only when a
  tool named in the policy is really gone.
- **Art. 1 of the legge fallimentare is the law's, from its own page.** Its
  articles are annex 1 of r.d. 267/1942, and the URN lacked the part: the page
  of `;267~art1` is the approving decree's, so the law's art. 1 came only from
  the Akoma Ntoso export (indicative, four requests). The URN is now
  `;267:1~artN` and `norma_data.allegato` `"1"`, as VisuaLex files it.
- **ANAC: linee guida and bandi tipo are no longer looked up by number and
  year.** Their titles carry the number without a date («Linee guida n. 4»), so
  the lookup mostly answered «not found»: `leggi_atto_anac` now says to search
  them with `cerca_atti_anac` and read the act from the reference it returns. A
  year the portal's «Anno» filter does not list falls back to the newest acts,
  and the answer says so (#82 review).
- The citation hook (Stop and SubagentStop) no longer opens the server's
  Python environment. `uv run --project <plugin>/server`, even with
  `--no-sync`, deletes and recreates that environment whenever it finds it
  linked to an interpreter it cannot reach, and `--no-sync` then leaves it
  empty under the running server ("No module named ..."). The hook now runs
  on uv's Python 3.12 with `--no-project`: the gate and its reader need only
  the standard library, so a fresh plugin no longer installs the server's
  packages for the hook. `check_directory_readiness.py` accepts a bare
  `uv run --no-project`, which installs nothing.
- **An unknown `LEGAL_PROFILE` refuses to start; `calcoli` exists** (#76). A
  name that is not a profile fell back to `full` in silence: asking for the
  offline `calcoli` profile (documented in 2.x, never defined) exposed every
  tool, the online ones included. The server now stops with an error listing the
  valid profiles (the console script and `python -m mcp_legal_it` print it
  without a traceback), and
  `calcoli` exposes the 144 calculators and diagnostics, none of which goes
  online (a test checks the policy's sources and open-world hints). A blank
  value is still `full`.
- **The server starts on Windows without `PYTHONUTF8`** (#76). Thirty reads and
  writes of text files (the bundled JSON tables, the Brocardi cache, the
  `legal://` resources) named no encoding, so Python used the locale's: cp1252 on
  Windows, where the server failed at start with a `UnicodeDecodeError`. Every one
  says `encoding="utf-8"` now; a test scans the package for text I/O without an
  encoding (also `io.open`, `codecs.open`, an `open` under another name and
  `encoding=None`) and another imports the server with `-X warn_default_encoding`,
  so the mistake cannot come back.
- **The installer reads and writes the Claude configuration as UTF-8** (#133). `install.py`
  used the locale encoding, cp1252 on Windows, for `claude_desktop_config.json` and the
  Claude Code configuration: a non-ASCII value was garbled, and a file an editor had saved
  with a BOM read as «not valid» and was rewritten from scratch without the user's other
  servers (a `.bak` copy was kept). It now reads with `utf-8-sig`, writes UTF-8 and reads
  the output of the commands it runs as UTF-8. The citation hook read its input in the
  locale encoding too: on a Windows account with an accented name it could not open the
  session and stopped checking in silence; it now reads the input as UTF-8, and so does
  the PDF export script of the `esporta-documento` skill when the markdown is piped into
  it. The encoding
  test covers the installer and every script of the plugin, not only the server package.
  The server package itself was fixed under #76; 2.17.2 carries both fixes.
- **Installing from git works on Windows** (#76). On Windows, without
  `core.symlinks`, git checked out the 2.x root's `src` symlink as a text file,
  and `pip install git+https://…` built a wheel with no code. The link is gone
  with the package rename (see Changed): a wheel built from the repository root
  ships the whole `mcp_legal_it`, and a test fails if git ever tracks a symlink
  again.
- **An EU article the text in force no longer has says so.** Without a date an EU
  act is read from its latest consolidation, and an article a later act repealed
  is not in it: art. 1 of dir. 2009/136 is not in 02009L0136-20201221. The answer
  was a bare «non trovato»; it now says the article is not in the consolidated
  text at that date (CELEX), was probably repealed or deleted by a later act, and
  that the Official Journal text is available with `versione="originale"`, in
  `errore` and in `avvisi`, with `consolidato` naming the consolidation checked.
  The Official Journal article is not served in its place.
- **Italgiure searches on an article find the same decisions however the code
  is written** (#73, reported with a patch by @SOsintOps).
  `giurisprudenza_su_norma("art. 2043 cod. civ.")` searched only the phrase
  typed, and lost the 1350 civil decisions that write «2043 c.c.»; «codice
  civile», «Costituzione», «cpc», «cod. pen.», «CCII» did the same. Every
  spelling of a code (its abbreviation with or without dots, each form Italgiure
  decisions use for it) now gives the query of the abbreviation, and so do act
  types without dots («d.lgs 231/2001», «dpr 445/2000»). A spelling must end
  where a word ends: «c.p.i.» (codice della proprietà industriale) is no longer
  read as the codice penale, nor «l.r. 12/2005» as the national law 12/2005,
  nor «l'impresa» as a law; «d.lgs.vo» and «d.l.vo» are legislative decrees.
  The codes that are numbered acts (t.u.b., t.u.f., codice del consumo, codice
  della strada, c.p.a., CCII, codice della navigazione) no longer OR in the bare
  «art. N», which matches any decision citing any art. N: the article is tied to
  the act's number and year by proximity, as for the other acts. The bare form
  stays for c.c., c.p., c.p.c., c.p.p. and the Constitution, and the acronyms
  without dots («TUB», «TUF», «cds», «cpa», «cod. cons.») are searched as
  phrases of their own. The search for the act's number/year no longer slows
  down quadratically on a long run of digits, and a double quote in the
  reference no longer closes the Solr phrase (it could inject a clause).
- **Giustizia Amministrativa: two quoted phrases no longer end in «non
  raggiungibile»** (#52). The firewall in front of the portal answers 403 to a
  search holding two phrases in quotes, and the tools reported the source as
  down, echoing the request URL with its session token. Such a query is now
  refused before any request, with a way to rephrase it (one phrase in quotes,
  the other words free: verified live); any other 4xx from the portal says the
  portal refused the request, not that it is unreachable, and no error repeats
  the request URL (a 5xx is still the source down). Same rules in
  `giurisprudenza_amm_su_norma`, `cerca_giurisprudenza_unificata` and
  `api.cerca_decisioni_amministrative` (`richiesta_non_valida`). A 429, or a
  pause the portal asks for, reads «troppe richieste: riprovare tra qualche
  minuto», not «non raggiungibile» (the api outcome is unchanged); reading a
  provvedimento never talks about a query's syntax, not even when the search
  page it opens first is refused.
- **An EU regulation or directive is served in its text in force** (#50).
  `cite_law("art. 111 Regolamento UE 2024/1689")` served the Official Journal text
  of 12.7.2024, while Reg. (UE) 2026/1744 had rewritten par. 2 and added par. 4.
  Without a date, an EU act is now read from its latest consolidation when that
  consolidation includes an amending act or a corrigendum, with one SPARQL query to
  CELLAR per act, kept a day. A corrigendum published in the Official Journal
  changes the text in force, so it counts as an amendment. **The Italian text of
  the GDPR served until now (2.x included) lacked the Italian corrigendum**: 36 of
  its 99 articles read differently from the corrected text, e.g. art. 7 the data
  subject «presta» (not «esprime») consent, art. 17 «obbligo giuridico» (not
  «legale»), art. 41 «controllo» of codes of conduct (not «monitoraggio»). It is
  now read from 02016R0679-20160504, whose notice says it incorporates the
  corrigenda published in the Official Journal. A consolidated text is `INDICATIVO`, and an `avviso` says it is
  EUR-Lex's documentation and that only the Official Journal text is authentic.
  `consolidato` (CELEX, date, amending acts) and `consolidato_verificato` are in
  `api.testo_articolo` and in `cite_law`'s JSON, always present. Without an
  amending consolidation, the Official Journal text is served, `ESATTO`. When
  CELLAR cannot say, the Official Journal text is served with a notice as its
  first line, `INDICATIVO`. `cite_law(..., versione="originale")`, new and
  optional, gives the Official Journal text of an EU act or Normattiva's original
  of an Italian one. In the api an EU act now has a text at a date: the latest
  consolidation dated on or before that day, with a notice that consolidations can
  lag behind amendments; a day before the act's publication in the Official
  Journal is `riferimento_non_valido`, and a day before its entry into force has a
  notice. A consolidation dated after today is not served as in force: it is
  announced in `upcoming` and an `avviso`. The lookup waits at most 12 s, never
  retries, and remembers a failure for five minutes. Treaties, recitals and annexes
  are not looked up.
- **An article an EU amending act quotes is no longer served as the act's own.**
  Dir. 2009/136/CE rewrites articles of dir. 2002/22/CE and quotes each one inside
  its art. 1. «art. 23 dir. 2009/136» was served art. 23 of dir. 2002/22 as amended,
  and so were 21, 22 and 27. On a modern Official Journal page an article whose
  every heading sits in a table cell or opens with « is a quotation, now «non
  trovato»; where the act's own article has its `div#art_N`, a text whose first
  lines are not the own heading and the line after it is refused. On the legacy
  class-less page the first heading naming the article decides (a «-heading is
  skipped): inside a table cell it is a quotation. VisuaLex's reader does the same
  since `b2f7a30f`, which the 3.0 line imports.
- **An act cited with the year only takes its full date from its own page's
  title.** The full date of «d.lgs. 36/2023» is read from the title of the page
  already fetched (VisuaLex's `date_from_title`, imported), and only when the
  title names that type, year and number: the resolver does not check what it is
  asked, and the page's ELI date used to be accepted on the year alone. A type
  outside VisuaLex's nine keeps the ELI rule. A found date is kept a year in
  `${MCP_CACHE_DIR}/act_dates.json`: after a restart a year-only citation costs
  no request for its date. A date read from the ELI alone (a kind the titles do
  not cover) serves the call and is not kept.
- **A page asked for an article with no digits is checked against today's
  window too.** Such a number has nothing to compare with the page's, and the
  undated page went through unchecked.
- **A citation without a date is the text in force today, even when Normattiva's
  page is not.** The page Normattiva serves without a date can be a version not
  in force yet: on 21/10/2026 art. 3 of d.P.R. 131/1986 (and of d.lgs. 546/1992,
  d.P.R. 633/1972, d.lgs. 346/1990) came back «ARTICOLO ABROGATO», in force from
  1/1/2027, and `cite_law` and `api.testo_articolo` served the repeal as today's
  text. The page's window is now read with the text (VisuaLex's
  `extract_validity`, imported): when it starts after today, or the page states
  none, the page at today's date is read (one request more, only then), or the
  export at today's date when that page cannot be read; never the undated page.
  `api.testo_articolo` fills `validity` from the same page and adds `precisione`
  (`ESATTO` for the page's text with its validity, `INDICATIVO` otherwise),
  `avvisi` (the coming version, with its day), `successione` (the repealing
  act a notice names, `INDICATIVO`) and `upcoming` (VisuaLex's: `change`,
  `valid_from`, `version_number`). `cite_law`'s JSON gains the keys `avvisi`
  (a list) and `upcoming` (an object or `null`), always present; its Markdown
  adds the line «**Attenzione**: …».
- **An article number with a long run of blanks no longer takes seconds.**
  VisuaLex's normaliser of article keys was quadratic: «1», 20,000 blanks and
  «x y» took 18 s. At `0f1477c2` it is linear (2 ms on the same input), and a
  test keeps every pattern of the normaliser under 0.1 s on such inputs.
- **Art. 3 of l. 654/1975 is the law's, not the Convention's.** On the Akoma
  Ntoso path the largest part of an act won, so a law that executes a treaty
  served the treaty's articles under its own numbers (art. 3 on apartheid for
  the law's repealed art. 3). The annexed part is now the act's text only when
  the act approves it, as a code's decree does ("È approvato il codice…").
- **`allegato` is Normattiva's position, as in VisuaLex.** In `NormaDati` and
  `api.riferimento_da_parametri`, a digit `allegato` is the `:k` of the URN
  (`;104:2` is the codice del processo amministrativo); it was read as the
  name the act gives an annex, so `allegato="2"` of d.lgs. 104/2010 reached its
  "Allegato 2", the implementing rules, and the preleggi by `allegato="1"`
  were not found. On the HTML channel these articles are now VisuaLex's page,
  no longer the export's text (a page is accepted only if its text is the
  export's article). A name ("I.7") stays a name, so does an EU act's
  `allegato`, and `"0"`/`"02"` are refused. `norma_data`
  carries what VisuaLex files the norm under: the `allegato` the caller gave,
  a code's default part, or none (see `docs/api.md`).
- **An article of an annex has its own URN.** "allegato I.7 art. 30 d.lgs.
  36/2023" answers with `;36:8~art30` (the act's URN before) and, on the HTML
  channel, that page's text. "art. 120 d.lgs. 104/2010" is read from the
  code's own page, `;104:2~art120`, instead of the export.
- **Appellee's deadline: 20 days before the hearing, not 70 (decision LI-040).**
  `termini_deposito_atti_appello` computed the comparsa of the appellee (and so
  the cross-appeal deadline, a decadenza under art. 343 c.p.c.) 70 days before
  the hearing, through art. 166 as the first Cartabia text of art. 347 implied.
  Art. 347, co. 1, c.p.c. as amended by D.Lgs. 164/2024 reads "almeno venti
  giorni prima dell'udienza indicata nell'atto di citazione o di quella fissata
  ai sensi dell'articolo 349-bis", and art. 7, co. 1, of that decree applies it
  to the proceedings introduced after 28/02/2023. The tool now counts 20 days
  back (August suspension and art. 155 anticipation as before), cites art. 347
  co. 1 and art. 343 instead of art. 166, and adds `avvertenza_regime_transitorio`
  for appeals introduced between 28/02/2023 and 26/11/2024 (D.Lgs. 164/2024 is
  in GU n. 264 of 11/11/2024 with no entry-into-force clause, so it applies
  from the fifteenth day, art. 10 disp. prel. c.c.): in that window art. 347
  pointed to the 70 days of art. 166, and whether the 20 days apply backwards
  is for the lawyer to assess. The warning also appears when the notification
  date of the citation is not given, since the appeal may fall in the window.
  Before 28/02/2023 the term was already 20 days (art. 166 as then in force).
  The reference `procedura-civile` and the docs say the same; the 70 days of
  the first-instance comparsa (art. 166) are unchanged. All norms re-read on
  Normattiva and the Gazzetta Ufficiale on 2026-10-21.
- **D.M. 55/2014 minimums are the exact half of the medium, to the cent
  (decision LI-041).** Art. 4, co. 1, lets the medium be "diminuiti in ogni caso
  non oltre il 50 per cento": the floor is the half. The table rounded it to
  the euro in 42 of its 94 minimums (40 up, e.g. 131 → 66 instead of 65,50;
  2 down, below the floor: 354 for a medium of 709, now 354,50), and one
  volontaria giurisdizione minimum was a whole euro too high (trattazione up to
  5.200: 107 for a medium of 212, now 106). `parametri_forensi.json` now
  carries the exact half (65.5, 212.5, ...), and the minimums computed in code
  (civil bands above 32 million, stragiudiziale above 520.000, `modello_notula`)
  use the same rule. Affected at `livello='min'`: `parcella_avvocato_civile`,
  `parcella_avvocato_penale`, `parcella_stragiudiziale`,
  `parcella_volontaria_giurisdizione`, `preventivo_civile`,
  `preventivo_stragiudiziale`, `preventivo_volontaria_giurisdizione`,
  `calcolo_notula_penale`, `modello_notula`; `genera_quotazione_docx` already
  used the exact half. The maximum follows the same rule: the medium "aumentati
  fino al 50 per cento" is the exact one and a half, to the cent (131 → 196,50,
  not 197), since a maximum rounded up overstates the ceiling. The table had it
  rounded in 44 of 94 maximums (39 up, 3 down, 2 a whole euro too high); the
  code-computed maximums and `modello_notula` at `livello='max'` changed too. The
  medium stays rounded to the euro, as the table transcribes it.
- **`cite_law` reads constitutional laws, royal decree-laws and lieutenancy
  decrees.** "art. 1 l. cost. 3/2001" answered "atto non riconosciuto": the
  reference parser had no `l. cost.` / `legge costituzionale`, `r.d.l.` /
  `regio decreto-legge` or `d.l.lgt.` / `d.lgs.lgt.`. They now resolve to the types
  the URN builder knows (`legge.costituzionale`, `regio.decreto.legge`,
  `decreto.legislativo.luogotenenziale`), and the citation gate never reads their
  numbers as decisions.
- `cerca_brocardi` now declares Italgiure among its online sources. Its probe of
  the archive window was missed by the sources audit (a call made through a
  module that only imports the function), so the answer's `_meta` listed
  `italgiure` under `non_dichiarate`. The audit now follows such calls.
- **`cite_law` with the act written first.** `"D.Lgs. 196/2003 art. 13"` was read
  as an act name: the decree resolved, the article was dropped and the answer
  was art. 1 of the Codice privacy, with no warning. Same for
  `"D.Lgs. 36/2023 allegato I.1 art. 1"` (art. 1 of the code). The act-first
  form (act, then article with its comma/lettera indicators and/or an annex) is
  now parsed like the article-first one; a reference naming an article that
  cannot be told apart from the act is refused with the expected-format error.
  Shared by every tool that uses the reference parser.
- **`verifica_citazioni` and other courts.** "Corte cost. n. 238/2014" and
  "Cons. St. n. 1/2020" were looked up on Italgiure as Cassazione and reported
  "inesistente". Corte costituzionale decisions are now checked on the Court's
  archive; Consiglio di Stato, TAR, CGUE, Corte dei conti, Corte EDU, tax and
  merits courts (giudice di pace included, in any case) are "non verificabile",
  with the tool to search them where there is one (for the Corte dei conti,
  `cerca_deliberazioni_corte_conti`, which covers only the deliberazioni of its
  control sections).
- **A range of articles is refused.** "art. 3-5 c.c." (also "3 - 5", "3–5",
  "artt. 3-5") became `~art35`: the
  library API returned the URN of art. 35 as "trovato". `cite_law`,
  `fetch_law_article` and the API now answer "chiedere un articolo alla volta".
- The annex parser (`split_annex`) ran in exponential time on a long article
  string (20 characters: 0.44 s, x4 every 2 more); it is linear now.
- The disposizioni di attuazione del c.p.c. are dated 18/12/1941 (R.D. n. 1368)
  in citations and URNs, not 25/08/1941; a test cross-checks the dates of every
  code across the three tables that state them.
- Corte costituzionale with `LEGAL_CACHE=off`: each decade bundle (~56 MB) is
  downloaded once per process and kept in memory (cap 256 MB, same 7-day expiry
  as the disk cache), instead of on every call; concurrent calls share one
  download.
- **Seven codes served the approving decree.** Their articles sit in an annex
  of the decree and the URN lacked it: "art. 3 codice del turismo" was the
  decree's "Abrogazioni". Fixed for the codice del turismo, the codici penali
  militari (di pace), the norme di attuazione c.p.p., the regolamento di
  esecuzione del codice della navigazione, the c.p.p. minorile, the TULPS and
  the TU successioni e donazioni. A live gate (`test_codici_urn_live.py`) checks
  every code before a release.
- `cite_law` recognises "c.p.m.p.", "c.p.m.g." (each military code on its own,
  also through the AKN export, which bundles both), "disp. att. c.p.p." and
  "att. c.p.p."; the all-caps "ART. 3" head (codice del turismo) is read as the
  served article.
- `esporta_atto_docx`: numbered lists keep the typed numbers (1, 2 / 1, 2 / 10
  instead of 1..5), `**`/`*` in headings and `***x***` no longer leak
  asterisks, the title heads every page.
- Content: the non-cumulation of mora and revaluation is art. 1224 co. 2 c.c.
  (Cass. SS.UU. 19499/2008), not SS.UU. 16601/2017; giudice di pace 10.000 /
  25.000 euro (art. 7 c.p.c.); conclusionali and repliche under art. 189 (not
  the old art. 190); compensatory interest not on the fully revalued sum.
- `genera_procura_liti_docx` cites "Regolamento (UE) 2016/679";
  `indice_documenti` returns an error for non-numeric or negative pages
  instead of raising.
- `orientamento_su_norma` orders sections with equal counts by section code;
  it followed the hash-seed order of a set, so two runs could disagree.
- Importing `mcp_legal_it.tools.legal_citations` first no longer fails on a
  circular import (library callers, single test files).
- Distribution: the plugin zip and the `.mcpb` no longer ship `*.egg-info`,
  `.DS_Store` or key files from the checkout; wheel and sdist carry
  `LICENSES/Apache-2.0.txt`, which NOTICE refers to;
  `scripts/corpus/extract_references.py` explains that the migration is done
  instead of crashing.
- Live gates realigned with their sources: CeRDEF unknown GUID is `not_found`,
  INPS reworded the ex-ENPALS split, Normattiva alternates "è"/"e'", a stale
  data path left by the package rename.
- Deadline tools: `giorno_settimana` is always the Italian name. It came from
  `strftime("%A")`, which follows the process locale, so the same output mixed
  «lunedì» and «Monday».
- `termini_esecuzioni`: the art. 617 term (opposizione agli atti esecutivi) is
  now `tipo='opposizione_atti_esecutivi'`. The old name `opposizione_esecuzione`,
  which read as art. 615, is removed: it now returns an error listing the
  accepted values.

## [2.17.4] - 2026-12-15

### Fixed
- **FOI index through October 2026 (#210).** September 104,3 and October 105,4 (base 2025=100;
  126,6 and 128,0 in the 2015 series), with their official annual and two-year changes, from the
  ISTAT comunicati in GU n. 248 of 24-10-2026 (26A05582) and n. 274 of 24-11-2026 (26A06116).
  August's changes now cite the table of the September comunicato. The table had expired on
  1 December (92 days past 31 August): until this update the rivalutazione tools anchored to
  today refused to compute.
- **`scripts/refresh_data.py` reads the index's own month.** The ISTAT page states the period
  twice, and its header metadata may lag a month (on 15 December it said «Settembre 2026» above
  the «OTTOBRE 2026» table): the script now takes the period right above the index, so October's
  value is never filed as September.
- **CeRDEF answers again (#217).** `def.finanze.it` sends only its leaf certificate, without the
  *Sectigo Public Server Authentication CA OV R36* intermediate: browsers fetch it through the AIA
  extension, Python does not, and every CeRDEF tool failed with `CERTIFICATE_VERIFY_FAILED`. The
  public intermediate (valid to 2036, chaining to certifi's Sectigo R46 root, SHA-256 pinned in a
  test) is now trusted for the CeRDEF client only; TLS verification stays on. A live test fails
  the day the server sends its chain again, so the pin can be dropped. Thanks to Felix85397.
- **`cerca_giurisprudenza_amministrativa` says that `numero` does not override `query` (#211).**
  The portal applies the search text together with the number: a word absent from the
  provvedimento gives «nessun provvedimento». The description now says to leave `query` empty, or
  use a word surely in it, when searching by number. Thanks to Felix85397.

## [2.17.3] - 2026-12-15

### Fixed
- **TAR and Consiglio di Stato searches answer again after the portal upgrade of December 2026
  (#211).** `cerca_giurisprudenza_amministrativa`, `giurisprudenza_amm_su_norma` and
  `ultimi_provvedimenti_amm` said «nessun provvedimento» to every query: the search moved to
  `/it/web/guest/decisione-e-pareri`, its form action switched to `jakarta.portlet.action` and lost
  `p_auth`, `searchModeRadio` became `searchMode`, the portal now wants the search button's own
  field (`findBtn`) or serves the empty form again, and the results are cards with a new count. The
  reader follows the new shape and stays strict: a page with neither the count nor the «0 risultati
  trovati!» banner, results announced but none readable, or a card without number or document URL is
  a source error («la pagina dei risultati è cambiata»), never «no results». An HTML document's URL
  is read from the card's copy button, since its «Visualizza» link is `#`.
- **`leggi_provvedimento_amm` reads a provvedimento filed as PDF again (#211).** mdp now serves it
  as an HTML page of its own layout (`registry`, `court`, `pronouncement`, `body` paragraphs), which
  was taken for the error page; the heading, type, number and date of publication are read from it.

Thanks to Felix85397 for the report and the diagnosis.

## [2.17.2] - 2026-11-18

### Security
- **The plugin and the extension no longer read the Python environment or the uv
  configuration of the folder they are launched from.** The citation hook and the
  `.mcpb` server started uv in the user's folder, where it could use a Python
  environment found there or above it, and its configuration. They now start uv in
  their own folder, in a throwaway environment (`--isolated --no-config --directory`).
  The plugin's server, started from its own locked project, was not affected. A test
  runs both launchers next to such an environment.
- **The FastMCP floor excludes the vulnerable releases.** The plugin's lock has
  FastMCP 3.4.11 (it was 3.4.9: GHSA-7xgj-8392-5q4r, component authorization after a
  transform was skipped on direct calls). The `.mcpb` asks for `fastmcp>=3.4.11,<4`
  (it was `>=2.0,<4`), library installs for `fastmcp>=3.4.11,!=4.0.*,!=4.1.0,!=4.1.1,<5`
  (it was `>=3.4,<5`, which admitted the releases affected by GHSA-7xgj-8392-5q4r and,
  on 4.x, GHSA-vqqp-x5qm-5qp4). The `.mcpb` launcher changes, so Claude Desktop
  rebuilds its `uv` environment once, on the first start of 2.17.2.
- Legal references are parsed in linear time. A comma's suffix ("comma 1bis") could
  be matched in many ways, and some long references held the server for seconds or
  minutes. Well-formed references read as before; a malformed suffix is refused
  instead of being folded into the act's name.
- **Three vulnerable libraries in the plugin's lock** (published 16/11/2026), all pulled in
  indirectly: dnspython 2.9.0 → 2.9.2 (CVE-2026-128089), opentelemetry-api 1.45.1 → 1.45.2
  (CVE-2026-126360), soupsieve 3.0.3 → 4.0.1 (CVE-2026-126190). No declared requirement
  changes; the lock keeps its format (revision 3). pip-audit on the lock finds none.

### Fixed
- **Act models whose warnings cost the act or the right (G-493).** Each was reread on the text
  in force on Normattiva. Only the models below were reread; the others are unchanged in this
  release (the istanza di esecutorietà model, for one, still counts «40 giorni + 10»).
  - `opposizione_decreto_ingiuntivo` and `relata_pec_opposizione_di` gave «40 giorni dalla
    notifica». The term is the one the decree fixes (art. 641 co. 1-2 c.p.c.): 40 days, down to
    10 or up to 60 for giusti motivi; 50 days, down to 20, for a debtor in another EU State; 60,
    between 30 and 120, elsewhere. A late opposition is admitted only under art. 650: no timely
    knowledge of the decree (irregular notification, caso fortuito, forza maggiore) or, after C.
    Cost. 120/1976, knowledge of it but no way to oppose in time for caso fortuito or forza
    maggiore; never past ten days from the first act of execution. The opposition model is now the
    atto introduttivo (before the giudice di pace, ricorso semplificato, art. 316 co. 1; before the
    tribunale, citazione, or ricorso in the rito semplificato, art. 281-decies co. 3), with the art.
    645 co. 3 hearing and a field for the term in the decree.
    The `decreto_ingiuntivo` tool's `termini.opposizione` says the same, and so do the
    `legal://riferimenti/termini-processuali` table and the
    `legal://riferimenti/checklist-decreto-ingiuntivo` checklist, whose istanza di
    esecutorietà no longer waits «40 giorni» but the term fixed in the decree.
  - `avviso_543_5_cpc` was addressed to the debtor. It is notified to the third party, with the
    numero di ruolo, and, notified, deposited in the file, both by the hearing date; otherwise the
    pignoramento is inefficace (towards the third parties whose notice is not notified or
    deposited, art. 543 co. 5 c.p.c.). Fields for the numero di ruolo and the hearing date.
  - `vendita_immobili` asked to attach an expert valuation (art. 568) and pointed to the catasto
    calculator. The judge sets the market value on the parties' elements and the art. 569
    expert's; what the creditor deposits, within the art. 497 term, is the catasto extract and
    the twenty-year certificates, or a notarial certificate, on pain of inefficacia, with the
    transcription cancelled and, without other goods, the process extinguished (art. 567 co. 2-3).
    The art. 501 ten-day wait is stated too.
  - The live test that certified «40 giorni» as correct now checks the decree's term, with rows
    for the other three models.
- **Citations read as another act, or refused although right (G-493, found in G-440).**
  - **A decree whose main text is an annex, cited by its own number.** «art. 1 d.lgs.
    175/2024» answered the testo unico's art. 1 (its annex) under the decree's URN, unlabelled;
    the decree has an art. 1 of its own («È approvato l'allegato testo unico …»). The same for
    the R.D. 262/1942 (artt. 1-2 are the decree's, not the codice civile's) and the d.lgs.
    104/2010. The decree's own article now comes from its page; one the decree lacks comes from
    the annex, labelled with it (`allegato`; `cite_law` says «Testo tratto da: …»). An act cited
    without an article, and codes cited by name, are unchanged («art. 2043 c.c.», «art. 30
    c.p.a.», «legge fallimentare»).
  - **«legge sulle locazioni abitative»** was typed as a decreto legislativo, so it was refused as
    another act: it is the L. 9 dicembre 1998, n. 431.
  - **Historical headings.** Asked a «legge» or «r.d.» n. 512 of 1946, Normattiva serves the
    D.Lgt. 30 marzo 1946, n. 512, whose art. 1 was answered as the act cited. «DECRETO
    LUOGOTENENZIALE», «DECRETO DEL CAPO PROVVISORIO DELLO STATO» and «DECRETO LEGISLATIVO DEL CAPO
    PROVVISORIO DELLO STATO» head real pages (measured on 1923-1950) and now mark another act:
    refused, with the year or the full date. A D.Lgs.C.P.S. cited as a «d.lgs.» is the act cited
    (the legge Basevi, «art. 26 d.lgs. 1577/1947»).
  - **Cached export addresses.** The export's address index never expires, and an entry written
    before the historical headings were known may hold the D.Lgt.'s export for a «legge
    512/1946». Its entries carry a new mark («intestazione-2»), so those older ones are no longer
    read.
- **An act cited by its year is never read as another act Normattiva serves in its place**
  (#136, #146). Normattiva's resolver does not check an act's type: asked for a D.M. n. 241
  of 1990 by its year it serves L. 7 agosto 1990, n. 241, and `cite_law("art. 3 d.m.
  241/1990")` answered with the law's art. 3 under a decree's URN (a d.lgs. or a DPCM the
  same: DPCM n. 158 of 2014 got L. 17 ottobre 2014, n. 158).
  - **Another act's heading is refused, for every type.** When the page's heading names a
    known type that is not the one cited, or another year or number, every reader of the
    act (article, annex, full text, index, `cite_law`) answers «nessun atto … la pagina
    restituita è «LEGGE 7 agosto 1990, n. 241»» and asks nothing more.
  - **Ministerial decrees, DPCM, d.lgs.lgt.** These are dated by their page alone, so they
    are taken only when the heading names them (headings measured on real pages:
    «DECRETO», «DECRETO DEL PRESIDENTE DEL CONSIGLIO DEI MINISTRI», «DECRETO LEGISLATIVO
    LUOGOTENENZIALE», «DECRETO-LEGGE LUOGOTENENZIALE»), with the heading's day. When the
    page cannot be read or verified now, the answer says to retry later or to cite the
    act with its full date, rather than read the year-only address, which would serve the
    law.
  - **With a full date too.** The address of a D.M. 7 agosto 1990, n. 241 serves the same
    law: every page read (the article, the act's page before the Akoma Ntoso export, the
    full text, the index) is checked against the act its address asks for, and another
    type, number, year or day is refused, naming the page. The export's address index
    keeps only entries written after that check. Ported from the 3.0 line.
- **The plugin says why its server stopped at start.** When the server exited before the
  plugin's first-start relay had handed it the session (an import error, a bad Python), the
  relay's write failed and the client was told «BrokenPipeError» instead of the server's
  exit code; Python 3.14's timing made it common. It now waits briefly and reports
  «server exit N».
- **The server starts on Python 3.14** (#49, by @HeDo88TH). Python 3.14 no longer copies
  a function's annotations in `functools.wraps` (PEP 649), so `termini_183_190_cpc`, the
  one tool flagged both previgente and with its tables declared, lost the type hints of
  its parameters and the server stopped at import with `KeyError: 'data_udienza'`. The
  wrapper now carries them. The packaged launchers run Python 3.12: this mattered to
  installs from pip or uvx on 3.14. From the same contribution, the annotation audit and
  two isolated tests also run on Windows.
- **The server starts on Windows** (#133). Thirty reads of the bundled tables, the
  `legal://` resources and the Brocardi cache named no encoding, so Python used the
  locale's, cp1252 on Windows: the server stopped at start with a `UnicodeDecodeError`,
  and a table it could decode would have been read garbled. The installer read and wrote
  the Claude configuration files the same way. All of them say UTF-8 now (the installer
  also accepts a configuration saved with a BOM, and reads the output of the commands it
  runs as UTF-8). The citation hook read its input in the locale encoding too: on a Windows
  account with an accented name it could not open the session and stopped checking in
  silence; it now reads the input as UTF-8, and so does the PDF export script of the
  `esporta-documento` skill when the markdown is piped into it. A test scans the shipped code for text I/O
  without an encoding, and another imports the server with `-X warn_default_encoding`.
  Reported, with the cause and the fix, by @Liguria360.
- **`leggi_provvedimento_amm` reads the full text again.** Since October 2026 the
  portal's document address (`mdp.giustizia-amministrativa.it/visualizza/`) serves the
  provvedimento as an HTML page instead of the `<GA>` XML, and every reading answered
  «non recuperabile: pagina di errore». The reader now recognises the page by its own
  markup before testing for the error page, which is still reported as an error. It
  reads every block in order: paragraphs, list items, quotations, headings, table rows,
  loose text. It takes the court, the type, the number («Sentenza n. 17/2021, pubblicata
  il 09/11/2021»; a parere: «Parere n. 1918/2026», whose dispatch date is not reported as
  a publication date). The 15,000-character cut still keeps the dispositivo, from the
  last block opening with «P.Q.M.» or «PER QUESTI MOTIVI», and says when none is found.
  The XML is still read when served. Ported from the 3.0 line.
- The plugin's end-of-turn citation hook no longer opens the server's Python
  environment. It ran `uv run --project <plugin>/server`, so whenever uv found
  that environment linked to an interpreter it could not reach, it deleted and
  rebuilt it under the running server. It now runs on uv's Python 3.12 with
  `--no-project` (see Security): the gate needs only the standard library.
- `art. N legge fallimentare` (R.D. 267/1942) reads the law, which sits in
  annex 1 of the approving decree. When the AKN export failed, the fallback
  read the decree's own art. 1 as the law's art. 1 and answered «inesistente»
  from art. 3 on.

### Changed
- A relative `MCP_CACHE_DIR` is ignored, with one line on stderr, and the cache stays
  in `~/.cache/mcp-legal-it`: the launchers start the server in its own folder, where a
  relative path would have put it. `~` in `MCP_CACHE_DIR` is expanded.

## [2.17.1] - 2026-10-21

### Security
- `leggi_sentenza_cgue` read any address it was given. On the hosted (HTTP)
  connector, a client could use it to read pages that only the server can reach
  (internal services, cloud metadata). It now opens only Court of Justice
  documents on publications.europa.eu, redirects included, and refuses anything
  else before sending a request.
- A crafted citation could keep the server busy for minutes: the parsers of
  `cite_law`, `verifica_citazioni` and the annex references slowed down
  exponentially on long inputs. They now take a fraction of a millisecond on any
  input.
- certifi 2026.10.19 in the plugin's locked dependencies (PYSEC-2026-4320).

### Fixed
- **`cite_law` returned the wrong article for "D.Lgs. 196/2003 art. 13".** When the
  act came before the article, the article was dropped and the answer was art. 1
  of the act, with no warning; "D.Lgs. 36/2023 allegato I.1 art. 1" returned art. 1
  of the code instead of the annex. Both orders are now read the same way, and a
  reference whose article cannot be separated from the act is refused.
- **Seven codes answered with the approving decree instead of the code.** Their
  articles sit in an annex of the decree: "art. 3 codice del turismo" returned the
  decree's art. 3, "Abrogazioni". Fixed for the codice del turismo, the codici
  penali militari (di pace), the norme di attuazione del c.p.p., the regolamento
  di esecuzione del codice della navigazione, the c.p.p. minorile, the TULPS and
  the testo unico sulle successioni e donazioni. Every code is now checked against
  Normattiva before each release.
- **A range of articles was read as one number.** "art. 3-5 c.c." asked Normattiva
  for art. 35. A range is now refused with "chiedere un articolo alla volta",
  whatever its spelling ("3 - 5", "3–5", "artt. 3-5").
- **`verifica_citazioni` called valid decisions non-existent.** "Corte cost. n.
  238/2014" or "Cons. St. n. 1/2020" were looked up among the Cassazione's
  decisions. Corte costituzionale decisions are now checked on the Court's own
  archive; those of the Consiglio di Stato, TAR, Court of Justice, Corte dei conti,
  European Court of Human Rights, tax courts and merits courts (giudice di pace
  included) are reported as "non verificabile", with the tool to search them.
- The disposizioni di attuazione del c.p.c. are R.D. 18 dicembre 1941, n. 1368:
  citations, URNs and links carried 25/08/1941.
- Without the disk cache (`LEGAL_CACHE=off`), every Corte costituzionale search
  downloaded the decade archive again (~56 MB). It is now downloaded once per
  process and kept in memory for at most seven days, like the disk cache.
- Tests no longer carry a developer's local path.

## [2.17.0] - 2026-10-20

### Changed
- Plugin first start: `server/bootstrap.py` (standard library only) answers
  Claude Code as soon as Python is available, installs the locked libraries in
  the background with no time limit, then hands the session to the real server
  and announces the tools (`notifications/tools/list_changed`). Before, the
  whole download had to fit in Claude Code's 30-second start limit, and on a
  slow network the server stayed "failed" until `/mcp` -> Reconnect. Tool calls
  made while it prepares get a plain «Legal IT si sta preparando» message.
- Data: TEGM table for Q4 2026 (DM MEF 28/09/2026, GU n. 227 del 30/09/2026).
- Plugin launcher: the MCP server starts with `uv run --frozen --project
  ${CLAUDE_PLUGIN_ROOT}/server`, from the exact versions pinned in the new
  `plugin/server/uv.lock` (FastMCP 3.4.9), in an environment of the plugin's own.
  `start_server.sh` is gone: no shell between Claude Code and the server, so
  Windows no longer needs Git Bash to start it. The system-Python fallback is
  gone too; `uv` is the one prerequisite. `plugin/server/pyproject.toml` is now
  the plugin's own project: Python 3.12 only (it always ran on 3.12) and no
  `dev` extras, which keeps the lock under the directory's 256 KiB file limit.
- Security audit: a weekly `pip-audit` of the versions pinned in the plugin lock,
  next to the existing audit of the library's resolved dependencies.
- Citation gate (plugin Stop hook): it runs in the same locked uv environment
  instead of a bare `python3`, which on Windows is usually the Microsoft Store
  alias (exit 9009) and turned every reply into a "Stop hook error".
- The plugin folder now meets the Claude directory's automated checks:
  `scripts/check_directory_readiness.py` replays them and runs in CI
  (job `directory-readiness`), replacing the tarball check.
- `.gitattributes` export-ignore rules removed (the directory refuses them); the
  GitHub archive of a tag contains the whole tree again.
- Skills for claude.ai upload are built outside the plugin folder and ship as one
  release asset, `legal-it-skills-X.Y.Z.zip`.
- `esporta-documento`: the .docx renderer no longer loads a style module from
  `~/.claude/skills`; it uses only its own code and the `docx` package. The PDF
  renderer runs in the plugin's locked environment.
- Plugin README: installation for Claude Code, first start, and a «Rete e dati»
  section listing everything the plugin downloads and every host it contacts.

### Fixed
- Security: `cryptography` 50 for every platform except Intel Macs (which have
  no wheels after 48.x and keep it). The plugin lock used to ship 48.0.1 to
  every machine, with PYSEC-2026-3552/3553/3554; the per-platform declaration
  makes the lock fork. `check_deps_sync.py` now tells per-platform entries apart.
- Starting the server from a folder that holds a `pyproject.toml` no longer syncs
  that project's `.venv` (`uv run --with` resolved the session's working
  directory as a project). The `.mcpb` launcher passes `--no-project` as well.
- FastMCP no longer asks pypi.org for a newer release at startup
  (`FASTMCP_CHECK_FOR_UPDATES=off` unless set): the server contacts only the
  hosts in `_egress.py`.
- Citation gate timeout: `15000` was read as seconds; it is now `120`.

### Removed
- `plugin/settings.json`: a plugin loads only `agent` and `subagentStatusLine`
  from it, so its `permissions` block never applied. Commands keep declaring
  `allowed-tools` under both tool prefixes.

## Earlier versions

The entries from 1.0.0 to 2.16.1 are in
[`docs/CHANGELOG-plugin-1.0-2.16.md`](https://github.com/LexCraft-IT/mcp-legal-it/blob/main/docs/CHANGELOG-plugin-1.0-2.16.md).
