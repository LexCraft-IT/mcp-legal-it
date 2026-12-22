"""An invented brief with its documents: to try the tool, and to test it. No real matter or person.

Only the two decisions are real (public, by number): without them the download could not be tried.
"""
import os
import shutil

import pymupdf as fitz

CSS = "<style>body{font-family:serif;font-size:12pt;line-height:1.5} p{text-align:justify;margin:0 0 8pt 0}</style>"

ATTO = [
    "<h3>TRIBUNALE DI ESEMPIOPOLI</h3><h3>Memoria di replica</h3>"
    "<p>per Alfa S.r.l. (convenuta) contro Beta S.p.A. (attrice). Parti e fatti sono inventati.</p>"
    "<h4>1. Sulla risoluzione del contratto</h4>"
    "<p>Il giudice ha già affermato che «il contratto deve ritenersi risolto di diritto» (sentenza, pag. 5). "
    "La conclusione è corretta ai sensi dell’art. 1456 c.c., poiché la clausola era espressa.</p>"
    "<p>L’attrice ammette il ritardo, come si legge nel suo atto (atto di citazione, pag. 12). "
    "Il corrispettivo andava versato entro trenta giorni (doc. 4, art. 6).</p>",
    "<h4>2. Sulla qualità della merce</h4>"
    "<p>L’attrice scriveva che «la merce non è conforme» (doc. 7), e il termine dell’art. 183 c.p.c. era ancora aperto.</p>"
    "<h4>3. Sugli interessi e sulle spese</h4>"
    "<p>Gli interessi decorrono secondo la disciplina di cui all’art. 3 del D.Lgs. n. 231/2002.</p>"
    "<p>Quando vi sono soluzioni contrastanti, la questione spetta alle Sezioni Unite "
    "(Cass., Sez. Un., 6 dicembre 2024, n. 31310). Sulla compensazione delle spese si veda "
    "Corte cost. n. 77/2018.</p>",
]
SENTENZA = {5: "<p>Accertato l’inadempimento, il contratto deve ritenersi risolto di diritto per effetto della clausola.</p>"}
CITAZIONE = {12: "<p>L’attrice riconosce che la consegna è avvenuta con dieci giorni di ritardo rispetto al termine.</p>"}
CONTRATTO = {3: "<p>Art. 6. Il corrispettivo sarà versato entro trenta giorni dal ricevimento della fattura.</p>"}
EMAIL = ("<p>Da: Beta S.p.A.</p><p>A: Alfa S.r.l.</p><p>Oggetto: consegna di maggio</p>"
         "<p>Buongiorno, dopo il controllo del nostro magazzino dobbiamo segnalare che la merce non è conforme "
         "al campione approvato. Restiamo in attesa di un riscontro.</p>")


def _pagina(doc, corpo):
    p = doc.new_page(width=595, height=842)
    avanzo, _ = p.insert_htmlbox(p.rect + (70, 70, -70, -70), CSS + corpo, scale_low=1)
    if avanzo < 0:
        raise RuntimeError("pagina d'esempio troppo lunga")


def _documento(path, titolo, pagine, passi):
    d = fitz.Document()
    for n in range(1, pagine + 1):
        _pagina(d, f"<h4>{titolo}</h4>" + passi.get(n, f"<p>Pagina {n}, testo d’esempio senza rilievo.</p>"))
    d.save(path)


def _scansione(path, corpo):
    """An image-only page stored rotated, as scanners do: no hidden text, upright only on screen."""
    d = fitz.Document()
    _pagina(d, corpo)
    img = d[0].get_pixmap(dpi=150, colorspace=fitz.csGRAY)
    s = fitz.Document()
    p = s.new_page(width=842, height=595)
    p.insert_image(p.rect, pixmap=img, rotate=90)
    p.set_rotation(90)
    s.save(path)


def scrivi(cartella):
    if os.path.exists(cartella) and os.listdir(cartella):
        raise SystemExit(f"{cartella} non è vuota: indicare una cartella nuova.")
    docs = os.path.join(cartella, "documenti")
    os.makedirs(docs)
    atto = fitz.Document()
    for corpo in ATTO:
        _pagina(atto, corpo)
    atto.save(os.path.join(cartella, "atto.pdf"))
    _documento(os.path.join(docs, "2026-03-01 sentenza.pdf"), "Sentenza", 6, SENTENZA)
    _documento(os.path.join(docs, "2025-01-10 citazione.pdf"), "Atto di citazione", 14, CITAZIONE)
    _documento(os.path.join(docs, "doc. 4.pdf"), "Contratto", 3, CONTRATTO)
    _scansione(os.path.join(docs, "doc. 7.pdf"), EMAIL)
    modello = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "spec_esempio.py")
    shutil.copyfile(modello, os.path.join(cartella, "spec.py"))
    print(f"Esempio scritto in {cartella}: ora sentenze, build, check --online e virgolettati su {os.path.join(cartella, 'spec.py')}")
    return 0
