# Future projects

Work that has been looked at and put off, so that an open issue always means something to do now.
Nothing here is promised or dated. Each entry says what to verify before any code.

## After the 3.0 GA

### Regional and provincial laws from the official open-licence sources (was #196)

In 3.0 a regional or provincial law answers «fonte non coperta» (LI-086, #191, #194). Real coverage
comes one source at a time. Candidates, as the publishers state them (licence **to verify** on each
body's own page):

| Body | Source | Format | Licence stated |
|---|---|---|---|
| Toscana | Raccolta normativa del Consiglio regionale | ZIP by legislature, NIR XML | CC BY 3.0 |
| Emilia-Romagna | Demetra | NIR XML | CC BY 4.0 |
| Lombardia | dati.lombardia.it (Socrata), text on normelombardia | JSON metadata, NIR XML | CC0 |
| Piemonte | Arianna | NIR XML per law | CC0 |
| Veneto | BUR services | to verify | CC0 |
| Provincia autonoma di Trento | Codice provinciale, dati.trentino.it | XML / text | CC BY |
| Provincia autonoma di Bolzano | LexBrowser | consolidated text | CC0 |

The list comes from the public catalogue worldwidelaw/legal-sources (AGPL-3.0), used for facts only:
no code from it enters this project.

- **Before any code, per source:** the licence on the body's page; the official endpoint, its update
  frequency, and whether it gives the text in force or the original; that it answers an ordinary
  request (a block is never worked around, LI-082); one request at a time, no bulk download.
- **Then:** one reader per source behind the resolver guard, so that a regional law is never read as a
  State law; a live gate; `_egress.py` and `SECURITY.md`. Start with Toscana and Emilia-Romagna.

### Text of the bills from the Senate's Akoma Ntoso repository (was #197)

`iter_ddl` gives a bill's metadata, stages and links, not its text: the Senate's bill pages answer 202 to
automated requests and are never fetched. The Senate publishes the texts on GitHub,
`SenatoDellaRepubblica/AkomaNtosoBulkData`, stated as CC BY 3.0.

- **Before any code:** licence and attribution; legislatures and texts covered (as presented, as approved
  by one House, the -bis/-B stages); update delay against dati.senato.it; how a file maps to
  `osr:idDdl` / `osr:fase`, so that `S.562-B` keeps its suffix; single raw files only, never a clone.
- **Then:** a text reader with the existing caps; `raw.githubusercontent.com` in `_egress.py` and
  `SECURITY.md`; a live gate on a few known bills.

### Deferred entries into force: what is left (was #177)

The deferral of art. 27 D.Lgs. 116/2017 is handled for today's text, for a text at a date, for the Akoma
Ntoso export (notice only) and in `storia_norma`. No wrong answer is known from what follows.

- The case A guard checks the acts of the latest versions, not the single amendments.
- In case A the `validity` of the page served reads `historical`, while the notice says the text is in force.
- Versions before the one carrying the deferred act are not checked for acts that only moved the date.
- A further deferral written in a separate paragraph («3-bis. In deroga al comma 3, …») is not read.
- «la proroga … dal X al Y» (Codice della crisi notes on arts. 2484, 2545-terdecies, 2288 c.c., long past)
  is not read; a new deferral worded so would be missed.
- A spent comma containing «salvo» or «al comma N» gives a dateless `INDICATIVO` notice: over-cautious.

### Substantive deadlines in `scadenza_processuale` (3.1, LI-086)

`natura="sostanziale"`: a deadline that is not procedural moves only past Sundays and holidays. Written
and set aside for 3.1.

### Day count spelled out in the interest results

`interessi_legali` and `interessi_mora` could carry three more fields: `primo_giorno_interessi`,
`giorni_totali` and `conteggio_giorni` (the rule applied: the due date is not counted, the last day is). The
labels and the parameter descriptions were already fixed by #205; the totals do not change.

## Requests from downstream applications

An application that starts this server locally and offers its calculators asked for:

1. A stable profile with the calculators only, without the sources the application already has and without
   Brocardi. `LEGAL_PROFILE=calcoli` (3.x) is the starting point.
2. A list of tool names to expose, passed by an environment variable.
3. Tool names and arguments stable between minor versions, with removals announced in a major.
4. Checking a list of citations without the network.
5. Network modules imported only when a tool needs them.
6. A stated tag to pin (`server.json` on `main` still says 2.14.1; on `develop` it follows the package).
7. Latin article suffixes from 21 to 50 («vicessemel» … «quinquagies») in
   `lib/visualex/article_suffixes.py`, kept equal to the core's table.
8. `iter_ddl` on bills of the Camera while its SPARQL endpoint is suspended (announced until 25 January 2027).
