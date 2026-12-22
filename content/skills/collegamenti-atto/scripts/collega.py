#!/usr/bin/env python3
"""Reading copy of a legal brief: every citation becomes a link to the cited page.

  richiami ATTO.pdf        list the citations and quotations of the brief, page by page
  sentenze SPEC.py         download the text of the decisions listed in the spec
  build SPEC.py            build the reading copy described by the spec
  check SPEC.py [--online] compare every annexed page with its source, test every link
  virgolettati SPEC.py     check that the brief's quotations are verbatim in the annexed documents
  esempio CARTELLA         write an invented brief with its documents and spec, to try the tool

The spec is described in assets/spec_esempio.py. SKILL.md has the command line: the script runs in
the plugin server's environment, plus PyMuPDF and Pillow. External tool: tesseract (ita), for scans.
"""
import difflib, hashlib, html, io, json, os, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I leaves the script's folder out

import pymupdf as fitz

import fonti
from mappa import Spec

fitz.TOOLS.mupdf_display_errors(False)

BAND = 24  # strip added on top of every annexed page: the way back to the brief
BLUE = (0.05, 0.25, 0.65)
CREATOR = "legal-it collegamenti-atto"  # in the copy's metadata: only such a file is ever overwritten


def stream(page):
    """Words of a page joined by single spaces, with the position of each word in the string."""
    ws = [(fitz.Rect(w[:4]), w[4]) for w in page.get_text("words")]
    s, pos = "", []
    for _, t in ws:
        pos.append((len(s), len(s) + len(t)))
        s += t + " "
    return ws, s, pos


def norm(s):
    return re.sub(r"[^a-z0-9àèéìòù%€]", "", s.lower().replace("’", "'"))


def find(ws, phrase):
    """Best run of words matching phrase: (score, first, last)."""
    T = [norm(w[1]) for w in ws]
    target = norm(phrase)
    n = len(phrase.split())
    best = (0, 0, 0)
    sm = difflib.SequenceMatcher(autojunk=False)
    sm.set_seq2(target)
    for i in range(len(T)):
        if not T[i]:
            continue
        for m in {n - 2, n - 1, n, n + 1, n + 3}:
            if m < 1 or i + m > len(T):
                continue
            s = "".join(T[i:i + m])
            if abs(len(s) - len(target)) > max(4, len(target) * 0.3):
                continue
            sm.set_seq1(s)
            if sm.real_quick_ratio() <= best[0] or sm.quick_ratio() <= best[0]:
                continue
            q = sm.ratio()
            if q > best[0]:
                best = (q, i, i + m)
        if best[0] == 1:
            break
    return best


_DECISIVE = re.compile(
    r"\d.*|non|né|ne|mai|senza|nessun[oa]?|"
    r"(?:due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici|tredici|quattordici|quindici|sedici|"
    r"diciassette|diciotto|diciannove|vent|trent|quarant|cinquant|sessant|settant|ottant|novant|cento|mille|mila).*")


def decisive(text):
    """The words that turn a passage's meaning around: numbers and negations."""
    return sorted(w for w in (norm(x) for x in text.replace("’", " ").split()) if _DECISIVE.fullmatch(w))


def open_source(path):
    """A source document with its notes and form fields drawn in the page: placing a page drops them."""
    src = fitz.Document(path)
    if src.is_pdf:
        src.bake()  # in memory only
    return src


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def stale(spec):
    """Why the copy on disk cannot be trusted: None when it is of this brief and spec, built without errors."""
    if not os.path.exists(spec.out):
        return "la copia non c'è: eseguire «build»"
    try:
        s = json.loads(fitz.Document(spec.out).metadata.get("keywords") or "")
    except ValueError:
        s = {}
    if s.get("atto") != sha(spec.atto):
        return "l'atto è cambiato dopo la costruzione: ripetere «build»"
    if s.get("mappa") != sha(spec.path):
        return "la mappa è cambiata dopo la costruzione: ripetere «build»"
    if s.get("errori"):
        return f"la costruzione ha segnalato {s['errori']} errori: correggerli e ripetere «build»"
    return None


def lines(rs):
    """Merge word boxes into one box per line."""
    L = []
    for r in rs:
        if L and abs(r.y0 - L[-1].y0) < max(4, r.height * 0.6) and r.x0 >= L[-1].x0 - 1:
            L[-1] |= r
        else:
            L.append(fitz.Rect(r))
    return L


def ocr_words(page, strong=False):
    """Words read by tesseract, in page coordinates. strong: stretch the contrast first (tinted scans)."""
    fd, f = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    page.get_pixmap(dpi=200, colorspace=fitz.csGRAY).save(f)
    if strong:
        from PIL import Image, ImageOps
        ImageOps.autocontrast(Image.open(f)).point(lambda v: 255 if v > 90 else 0).save(f)
    try:
        run = subprocess.run(["tesseract", f, "-", "-l", "ita", "tsv"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        raise SystemExit("Serve tesseract con la lingua italiana per leggere le scansioni (macOS: brew install tesseract tesseract-lang).")
    finally:
        os.remove(f)
    if run.returncode:
        raise SystemExit("tesseract non riesce a leggere una pagina: " + run.stderr.strip()[:200])
    tsv = run.stdout
    k, L = 72 / 200, []
    for row in tsv.splitlines()[1:]:
        c = row.split("\t")
        if len(c) == 12 and c[11].strip():
            x, y, w, h = map(int, c[6:10])
            L.append((fitz.Rect(x * k, y * k, (x + w) * k, (y + h) * k), c[11]))
    return L


def sentenza_pdf(path, title):
    """Typeset the plain text of a decision (written by sentenze.py) as A4 pages."""
    raw = open(path, encoding="utf-8").read()
    head, _, body = raw.partition("\n\n")
    body = re.sub(r"\s+", " ", body)
    par, cur = [], ""
    for s in re.split(r"(?<=[.;:])\s(?=[A-ZÈ«\d–-])", body):
        cur += (" " if cur else "") + s
        if len(cur) > 650:
            par.append(cur)
            cur = ""
    if cur:
        par.append(cur)
    h = ("<style>body{font-family:serif;font-size:10.5pt;line-height:1.35} p{text-align:justify;margin:0 0 6pt 0} "
         ".n{font-size:8.5pt;color:#555}</style><h3>" + html.escape(title) + "</h3><p class='n'>" + html.escape(head.lstrip("# ")) +
         ". Testo estratto per la sola lettura: non è la copia ufficiale. Gli spazi mancanti o in più sono nella fonte.</p>"
         + "".join(f"<p>{html.escape(x)}</p>" for x in par))
    buf = io.BytesIO()
    w = fitz.DocumentWriter(buf)
    st = fitz.Story(html=h)
    box = fitz.paper_rect("a4")
    more = 1
    while more:
        dev = w.begin_page(box)
        more, _ = st.place(box + (56, 50, -56, -50))
        st.draw(dev)
        w.end_page()
    w.close()
    return fitz.Document("pdf", buf.getvalue())


def build(spec):
    if os.path.exists(spec.out) and (fitz.Document(spec.out).metadata or {}).get("creator") != CREATOR:
        raise SystemExit(f"{spec.out} esiste già e non è una copia di lettura fatta da questo strumento: cambiare USCITA.")
    out = fitz.Document(spec.atto)
    NA = out.page_count
    # index pages come right after the brief: count them before adding anything
    entries = [("h", "Atti e documenti")] + [("d", d[0]) for d in spec.docs]
    if spec.sent:
        entries += [("h", "Sentenze (testo non ufficiale)")] + [("d", s[0]) for s in spec.sent]
    PER = 42
    nidx = max(1, -(-len(entries) // PER))
    for _ in range(nidx):
        out.new_page(width=595, height=842)
    idx0 = NA
    start, titles, npg, rng_of = {}, {}, {}, {}
    toc = [[1, spec.nome, 1], [1, "Elenco dei documenti", idx0 + 1]]
    report = []

    def add(key, title, src, rng=None):
        start[key], titles[key], rng_of[key] = out.page_count, title, rng
        a, b = (rng[0] - 1, rng[1]) if rng else (0, src.page_count)
        for i in range(a, b):
            sp = src[i]
            w, h = sp.rect.width, sp.rect.height
            pg = out.new_page(width=w, height=h + BAND)
            rot = sp.rotation
            if rot:
                sp.set_rotation(0)  # in memory only: placing a rotated page directly crops it
            pg.show_pdf_page(fitz.Rect(0, BAND, w, h + BAND), src, i, rotate=-rot)
            pg.draw_rect(fitz.Rect(0, 0, w, BAND), color=None, fill=(0.93, 0.95, 0.98))
        npg[key] = b - a
        toc.append([1, title, start[key] + 1])

    for key, title, pat, rng in spec.docs:
        add(key, title, open_source(spec.source(pat)), rng)
    for key, title, _ in spec.sent:
        p = spec.sentenza_txt(key)
        if os.path.exists(p):
            add(key, title, sentenza_pdf(p, title))
        else:
            titles[key] = title
            report.append(("SENTENZA SENZA TESTO", key, "manca " + p + ": eseguire «sentenze»"))

    cache = {}

    def words(pno, mode="text"):
        if (pno, mode) not in cache:
            pg = out[pno]
            if mode == "text":
                cache[pno, mode] = [(fitz.Rect(w[:4]), w[4]) for w in pg.get_text("words", sort=False) if w[1] > BAND - 2]
            else:
                cache[pno, mode] = ocr_words(pg, strong=(mode == "ocr+"))
        return cache[pno, mode]

    def locate(key, pno, mark):
        """Best match of mark on a page: hidden text first, then OCR, then OCR on a contrast-stretched image."""
        W = words(pno)
        f, how = find(W, mark), "testo"
        if f[0] < 0.85 or key in spec.solo_ocr:
            W2 = words(pno, "ocr")
            f2 = find(W2, mark)
            if f2[0] > f[0] or (key in spec.solo_ocr and f2[0] >= 0.85):
                f, W, how = f2, W2, "ocr"
            if f[0] < 0.8:
                W3 = words(pno, "ocr+")
                f3 = find(W3, mark)
                if f3[0] > f[0]:
                    f, W, how = f3, W3, "ocr"
        return f, W, how

    norme = fonti.collega_norme([page for _, _, key, page, _ in spec.R if key == "URL"])
    marks, back, jumps = {}, {}, []
    for before, txt, key, page, mark in spec.R:
        # 1. where the citation is in the brief
        full, hits = before + txt, []
        for pp in range(NA):
            ws, s, pos = stream(out[pp])
            i = s.find(full)
            while i >= 0:
                hits.append((pp, i, ws, pos))
                i = s.find(full, i + 1)
        if not hits:
            alone = sum(stream(out[pp])[1].count(txt) for pp in range(NA))
            hint = (f"il testo da solo compare {alone} volte: correggere «before»" if alone else
                    "forse è a cavallo di due pagine o spezzato da un a capo con trattino: collegare solo la parte su una pagina")
            report.append(("NON TROVATO NELL'ATTO", full, hint))
            continue
        if len(hits) > 1:
            report.append(("AMBIGUO", full, "pagine " + ", ".join(str(h[0] + 1) for h in hits) + ": allungare «before»"))
        pp, i, ws, pos = hits[0]
        a, b = i + len(before), i + len(full)
        rects = lines([ws[k][0] for k, (x, y) in enumerate(pos) if x < b and y > a])
        if key == "URL":
            url, errore = norme[page]
            if url:
                jumps.append((pp, rects, None, url))
            else:
                report.append(("NORMA SENZA COLLEGAMENTO", page, errore))
            continue
        if key not in start:
            if not any(x[0] == "SENTENZA SENZA TESTO" and x[1] == key for x in report):
                report.append(("CHIAVE SCONOSCIUTA", key, txt))
            continue
        # 2. where it lands
        y, f, W, how = 0, None, None, "-"
        if page is None and mark:  # no page given: look for the passage in the whole document
            best = (0, 0, None, None)
            for q in range(npg[key]):
                Wq = words(start[key] + q)
                fq = find(Wq, mark)
                if fq[0] > best[0]:
                    best = (fq[0], q, fq, Wq)
            if best[0] < 0.8 and npg[key] <= 30:
                for q in range(npg[key]):
                    fq, Wq, _ = locate(key, start[key] + q, mark)
                    if fq[0] > best[0]:
                        best, how = (fq[0], q, fq, Wq), "ocr"
            pno, f, W = start[key] + best[1], best[2], best[3]
            how = how if how == "ocr" else "testo"
        else:
            first = rng_of[key][0] if rng_of[key] else 1
            pno = start[key] + (page or first) - first
            if not start[key] <= pno < start[key] + npg[key]:
                report.append(("PAGINA FUORI DAL DOCUMENTO", key, f"pag. {page}: {txt}"))
                continue
            if mark:
                f, W, how = locate(key, pno, mark)
        if mark:
            ok = f is not None and f[0] >= 0.8
            found = " ".join(w[1] for w in W[f[1]:f[2]]) if f and f[2] else ""
            if ok and f[0] < 1 and decisive(found) != decisive(mark):
                ok = False  # a near match with another number, or with a «non» more or less
                how += ", cambia un numero o una negazione"
            report.append((("ok " if ok else "DEBOLE ") + how, f"atto p. {pp + 1}", txt, key,
                           f"pag. {pno - start[key] + (rng_of[key][0] if rng_of[key] else 1)}", round(f[0], 3) if f else 0, found[:90]))
            if ok:
                L = lines([w[0] for w in W[f[1]:f[2]]])
                y = max(0, L[0].y0 - 60)
                marks.setdefault(pno, {})[tuple(round(v) for v in L[0])] = L
        jumps.append((pp, rects, pno, y))
        back.setdefault(pno, []).append((pp, rects[0].y0))

    for pp, rects, pno, y in jumps:
        pg = out[pp]
        for r in rects:
            link = ({"from": r, "kind": fitz.LINK_URI, "uri": y} if pno is None else
                    {"from": r, "kind": fitz.LINK_GOTO, "page": pno, "to": fitz.Point(0, y), "zoom": 0})
            pg.insert_link(link)
            pg.draw_line((r.x0, r.y1 - 0.6), (r.x1, r.y1 - 0.6), color=BLUE, width=0.7)
    for pno, m in marks.items():
        for L in m.values():
            for r in L:
                out[pno].draw_rect(r + (-1, -0.5, 1, 0.5), color=None, fill=(1, 0.9, 0.2), fill_opacity=0.4)

    font = fitz.Font("helv")
    for key in start:
        for q in range(npg[key]):
            pno = start[key] + q
            pg = out[pno]
            x = 8
            froms = {}
            for pp, yy in back.get(pno, []):
                froms[pp] = min(yy, froms.get(pp, 1e9))
            for pp, yy in sorted(froms.items()):
                t = f"< Torna all'atto, pag. {pp + 1}"
                w = font.text_length(t, 8) + 8
                r = fitz.Rect(x, 5, x + w, 19)
                if x + w > pg.rect.width * 0.72:
                    break
                pg.draw_rect(r, color=BLUE, fill=(1, 1, 1), width=0.6)
                pg.insert_text((x + 4, 15), t, fontsize=8, color=BLUE)
                pg.insert_link({"from": r, "kind": fitz.LINK_GOTO, "page": pp, "to": fitz.Point(0, max(0, yy - 80)), "zoom": 0})
                x += w + 5
            t = "Elenco documenti"
            w = font.text_length(t, 8)
            r = fitz.Rect(pg.rect.width - w - 12, 5, pg.rect.width - 4, 19)
            pg.insert_text((r.x0 + 4, 15), t, fontsize=8, color=BLUE)
            pg.insert_link({"from": r, "kind": fitz.LINK_GOTO, "page": idx0, "to": fitz.Point(0, 0), "zoom": 0})

    plain = lambda s: s.replace("’", "'").replace("–", "-")  # the built-in fonts have no curly apostrophe
    for n in range(nidx):
        pg = out[idx0 + n]
        y = 60
        if n == 0:
            pg.insert_text((50, y), plain(spec.titolo)[:80], fontname="tibo", fontsize=14)
            y += 16
            pg.insert_text((50, y), "Copia di lettura, solo uso interno. Giallo: il passo richiamato nell'atto.", fontname="tiro", fontsize=9.5)
            y += 24
        for kind, val in entries[n * PER:(n + 1) * PER]:
            if kind == "h":
                y += 6
                pg.insert_text((50, y), val, fontname="tibo", fontsize=11)
            elif val in start:
                pg.insert_text((56, y), plain(titles[val])[:95], fontname="tiro", fontsize=10.5, color=BLUE)
                pg.insert_text((490, y), f"pag. {start[val] + 1}", fontname="tiro", fontsize=10.5)
                pg.insert_link({"from": fitz.Rect(50, y - 11, 545, y + 4), "kind": fitz.LINK_GOTO, "page": start[val], "to": fitz.Point(0, 0), "zoom": 0})
            else:
                pg.insert_text((56, y), plain(titles[val])[:80] + "  (testo non disponibile)", fontname="tiro", fontsize=10.5)
            y += 16.5
    out.set_toc(toc)
    bad = [x for x in report if not str(x[0]).startswith("ok")]
    soft = [x for x in report if str(x[0]).startswith("ok") and x[5] < 1]
    senza = [x for x in bad if x[0] == "SENTENZA SENZA TESTO"]
    bad = [x for x in bad if x not in senza]
    stamp = json.dumps({"atto": sha(spec.atto), "mappa": sha(spec.path), "errori": len(bad)})
    out.set_metadata({"keywords": stamp, "title": spec.titolo, "author": spec.autore, "creator": CREATOR})
    out.save(spec.out, garbage=4, deflate=True)

    print(f"{out.page_count} pagine, {len(jumps)} collegamenti su {len(spec.R)} richiami -> {spec.out}")
    for x in bad:
        print("!!", x)
    for x in senza:
        print("-- decisione senza testo:", *x[1:])
    if soft:
        print("--- passi agganciati in modo non esatto: guardarli a occhio")
        for x in soft:
            print("  ", x)
    return 1 if bad else 0


def annex_ranges(d):
    toc = d.get_toc()
    return [(t, p - 1, (toc[k + 1][2] - 1 if k + 1 < len(toc) else len(d))) for k, (_, t, p) in enumerate(toc)]


def check(spec, online=False):
    perche = stale(spec)
    if perche:
        print("CONTROLLO NON SUPERATO:", perche)
        return 1
    d = fitz.Document(spec.out)
    NA = fitz.Document(spec.atto).page_count
    starts = {t: a for t, a, _ in annex_ranges(d)}
    bad = n = 0
    for key, title, pat, rng in spec.docs:
        src = open_source(spec.source(pat))
        a, b = (rng[0] - 1, rng[1]) if rng else (0, len(src))
        for i in range(a, b):
            p = d[starts[title] + i - a]
            n += 1
            r = src[i].rect
            x = src[i].get_pixmap(dpi=30, colorspace=fitz.csGRAY, annots=False)
            y = p.get_pixmap(dpi=30, colorspace=fitz.csGRAY, annots=False, clip=fitz.Rect(0, BAND, r.width, r.height + BAND))
            w, h = min(x.w, y.w), min(x.h, y.h)
            A, Bb = x.samples, y.samples
            diff = sum(abs(A[q * x.stride + c] - Bb[q * y.stride + c]) > 90 for q in range(h) for c in range(w)) / max(1, w * h)
            if diff > 0.008 or abs(x.w - y.w) > 1 or abs(x.h - y.h) > 1:
                bad += 1
                print("PAGINA DIVERSA DALL'ORIGINALE:", title, "pag.", i + 1, round(diff, 3))
    print(f"{n} pagine di documenti confrontate con gli originali, {bad} diverse")
    uris, tot = set(), 0
    for i in range(NA):
        for l in d[i].get_links():
            tot += 1
            if l["kind"] == fitz.LINK_URI:
                uris.add(l["uri"])
            elif not 0 <= l.get("page", -1) < len(d):
                bad += 1
                print("COLLEGAMENTO ROTTO: atto pag.", i + 1, l)
    print(f"{tot} aree cliccabili nell'atto (un richiamo su due righe ne ha due), {len(uris)} norme diverse")
    cit = re.compile(r"^\(?(pagg?\.|docc?\.|par\.|artt?\.|.*['’]artt?\.|Cass\.,?|Cass|[Cc]ost\.,?)$")
    for i in range(NA):
        L = [l["from"] for l in d[i].get_links()]
        ws = d[i].get_text("words")
        for k, w in enumerate(ws):
            if cit.match(w[4]) and not any(r.intersects(fitz.Rect(w[:4])) for r in L):
                print(f"SENZA COLLEGAMENTO (atto pag. {i + 1}):", " ".join(x[4] for x in ws[max(0, k - 5):k + 8]))
    if not online:
        for u in sorted(uris):
            print("  ", u)
        print("Norme non verificate: ripetere con --online")
    else:
        for u, ok, msg in fonti.verifica_norme(sorted(uris)):
            print("   ok " if ok else "   ?? " if ok is None else "!! NORMA: ", u.split("stato:")[-1], "->", msg)
            bad += ok is False
    for key, title, _ in spec.sent:
        if title not in starts:
            print("-- decisione senza testo:", title)
    print("CONTROLLO SUPERATO" if not bad else f"CONTROLLO NON SUPERATO: {bad} errori")
    return 1 if bad else 0


def act_text(path):
    """Text of the brief without the letterhead lines repeated on every page and without page numbers."""
    d = fitz.Document(path)
    pages = [[l.strip() for l in p.get_text().splitlines() if l.strip()] for p in d]
    seen = {}
    for L in pages:
        for l in set(L):
            seen[l] = seen.get(l, 0) + 1
    furniture = {l for l, c in seen.items() if len(pages) >= 3 and c >= 0.6 * len(pages)}
    return " ".join(l for L in pages for l in L if l not in furniture and not l.isdigit())


def virgolettati(spec):
    perche = stale(spec)
    if perche:
        print("!!", perche)
        return 1
    d = fitz.Document(spec.out)
    plain = lambda s: re.sub(r"[^a-zàèéìòù0-9]", "", s.lower())
    cache = spec.out + ".testo.json"
    stamp = os.path.getmtime(spec.out)
    corpus = None
    if os.path.exists(cache):
        j = json.load(open(cache, encoding="utf-8"))
        corpus = j["corpus"] if j.get("stamp") == stamp else None
    if corpus is None:
        by_title = {d_[1]: d_[0] for d_ in spec.docs}
        corpus = {}
        for t, a, b in annex_ranges(d)[2:]:
            s = ""
            for q in range(a, b):
                x = d[q].get_text(clip=fitz.Rect(0, BAND - 2, 5000, 5000))
                if len(x.strip()) < 60 or by_title.get(t) in spec.solo_ocr:
                    x += " " + " ".join(w[1] for w in ocr_words(d[q]))
                s += " " + x
            corpus[t] = plain(re.sub(r"-\s*\n\s*", "", s))
        json.dump({"stamp": stamp, "corpus": corpus}, open(cache, "w", encoding="utf-8"))
    act = act_text(spec.atto)
    seen, bad = set(), 0
    for m in re.finditer(r"«([^»]+)»|“([^”]+)”|\"([^\"]+)\"", act):
        q = m.group(1) or m.group(2) or m.group(3)
        if q in seen or len(plain(q)) < 4:
            continue
        seen.add(q)
        if not any(plain(q) in c for c in corpus.values()):
            bad += 1
            print("NON LETTERALE:", act[max(0, m.start() - 70):m.end() + 30], "\n")
    print(f"{len(seen)} virgolettati, {bad} da guardare a occhio (errori di OCR e a capo danno falsi allarmi)")
    return 0


def richiami(pdf):
    pat = re.compile(r"docc?\.\s*[\d\.]+|pagg?\.\s*\d+|par\.\s*\d[\d\.]*|artt?\.\s*\d+|Cass\.|Corte cost|Sez\. Un|sentenza n\.|ordinanza|«[^»]{3,}»|“[^”]{3,}”|\"[^\"]{3,}\"")
    d = fitz.Document(pdf)
    for i, p in enumerate(d):
        _, s, _ = stream(p)
        print(f"===== pag. {i + 1}")
        last = -1
        for m in pat.finditer(s):
            if m.start() < last:
                continue
            a, b = max(0, m.start() - 45), min(len(s), m.end() + 45)
            last = b - 45
            print("  …" + s[a:b] + "…")
    return 0


def main(a):
    if len(a) < 2 or a[0] not in ("richiami", "sentenze", "build", "check", "virgolettati", "esempio"):
        raise SystemExit(__doc__)
    if a[0] == "richiami":
        return richiami(a[1])
    if a[0] == "esempio":
        import esempio
        return esempio.scrivi(a[1])
    sp = Spec(a[1])
    if a[0] == "check":
        return check(sp, "--online" in a)
    return {"sentenze": fonti.scarica_sentenze, "build": build, "virgolettati": virgolettati}[a[0]](sp)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
