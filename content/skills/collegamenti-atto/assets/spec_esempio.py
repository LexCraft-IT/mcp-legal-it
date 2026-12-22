# Map of a reading copy: which documents to annex and where every citation of the brief lands.
# Invented example: «collega.py esempio CARTELLA» writes the brief and the documents it describes.
# For a real brief, copy it next to the PDF and rewrite it. It has Python's syntax but is never
# executed: only values and calls to r(), u(), norma() and urn().

ATTO = "atto.pdf"            # the brief as PDF, next to this file (convert a copy of the .docx, never the original)
# BASE = "/percorso/assoluto/della/pratica"   # folder the patterns below start from (default: this file's folder)
USCITA = "2027-01-15 Memoria di replica con collegamenti.pdf"
TITOLO = "Alfa contro Beta - Elenco dei documenti collegati"
NOME_ATTO = "Memoria di replica"   # bookmark of the brief
# AUTORE = "Avv. Nome Cognome"     # default: «collegamenti.autore» of studio.json, or nothing

# key, title shown in the index, file pattern under BASE (must match exactly one file), pages to annex
# (None or left out = whole document; (1, 9) = pages 1-9 only, for a long document cited on a few pages).
DOCS = [
    ("SENT", "Sentenza Trib. Esempiopoli n. 100/2026", "documenti/2026-03-01*.pdf"),
    ("CIT", "Atto di citazione, 10/01/2025 (pagg. 2-13)", "documenti/2025-01-10*.pdf", (2, 13)),
    ("D4", "Doc. 4: contratto del 03/05/2022", "documenti/doc. 4.pdf"),
    ("D7", "Doc. 7: e-mail (scansione)", "documenti/doc. 7.pdf"),
]

# Decisions whose text «collega.py sentenze» downloads: key "number/year", title, archive
# ("civile" by default, "penale", or "costituzionale" for the Corte costituzionale).
SENTENZE = [
    ("31310/2024", "Cass. civ., Sez. Un., 6 dicembre 2024, n. 31310"),
    ("77/2018", "Corte cost. n. 77/2018", "costituzionale"),
]

# Documents whose hidden text layer is unreliable (shifted or garbled scans): highlight from OCR instead.
SOLO_OCR = ["D7"]

# r(before, text, key, page, mark)
#   before + text must occur exactly once in the brief; only `text` becomes the link.
#   page  = PDF page of the document (the printed page number can differ: check it).
#   mark  = words of the cited passage as they are in the document: highlighted, and the link lands on them.
#   For a decision, or to let the script find the page, leave page as None and give a mark.
r("di diritto» (", "sentenza, pag. 5", "SENT", 5, "il contratto deve ritenersi risolto di diritto")
r("suo atto (", "atto di citazione, pag. 12", "CIT", 12, "la consegna è avvenuta con dieci giorni di ritardo")
r("trenta giorni (", "doc. 4, art. 6", "D4", 3, "Il corrispettivo sarà versato entro trenta giorni")
r("scriveva che ", "«la merce non è conforme» (doc. 7)", "D7", 1, "la merce non è conforme")
r("Unite (", "Cass., Sez. Un., 6 dicembre 2024, n. 31310", "31310/2024", None, "soluzioni contrastanti nella giurisprudenza di questa Corte")
r("si veda ", "Corte cost. n. 77/2018", "77/2018", None, "gravi ed eccezionali ragioni")

# u(before, text, reference): statutes open on Normattiva. The address comes from the plugin, which
# reads `text`; when those words do not name the act, add the full citation as `reference`.
u("ai sensi dell’", "art. 1456 c.c.")
u("di cui all’", "art. 3 del D.Lgs. n. 231/2002")
u("termine dell’", "art. 183", "art. 183 c.p.c.")
