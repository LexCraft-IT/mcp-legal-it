"""The map of a reading copy: reads the spec file and the studio's settings. Standard library only.

The spec has the syntax of a Python file but is never executed. It is written while reading other
people's documents (the opposing party's included), so a hostile text must not be able to turn it
into code: only literals, names assigned above, «+» and calls to r, u, norma and urn are read.
"""
from __future__ import annotations

import ast
import glob
import json
import os
import re

NIR = "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:"
CODICI = {"cc": "c.c.", "cp": "c.p.", "cpc": "c.p.c.", "cpp": "c.p.p."}
ARCHIVI = {"civile": "civile", "penale": "penale",
           "costituzionale": "costituzionale", "corte costituzionale": "costituzionale"}


def norma(codice, art):
    """Citation of an article of a code: norma("cpc", "348-bis") -> "art. 348-bis c.p.c."."""
    if codice not in CODICI:
        raise ValueError(f"codice «{codice}» non previsto da norma(): usare " + ", ".join(CODICI))
    return f"art. {art} {CODICI[codice]}"


def urn(atto, art=None):
    """Normattiva link written by hand: urn("legge:1948-02-08;47", 12)."""
    return NIR + atto + ("~art" + re.sub(r"[\s\-]", "", str(art).lower()) if art else "")


class ErroreMappa(SystemExit):
    """The spec cannot be read: the message goes to the user, without a traceback."""


_VALORI = {"norma": norma, "urn": urn}


def leggi_spec(path):
    """(values, calls) of a spec file: assigned names, and the r()/u() calls in order."""
    with open(path, encoding="utf-8") as fh:
        source = fh.read()

    def stop(node, why):
        raise ErroreMappa(f"{os.path.basename(path)}, riga {getattr(node, 'lineno', '?')}: {why}")

    try:
        tree = ast.parse(source, path)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
        raise ErroreMappa(f"{os.path.basename(path)}, riga {getattr(exc, 'lineno', '?')}: "
                          f"la mappa non si legge ({getattr(exc, 'msg', exc)})")
    values, calls = {}, []

    def value(node):
        if isinstance(node, ast.Constant) and (node.value is None or isinstance(node.value, (str, int, float))):
            return node.value
        if isinstance(node, (ast.List, ast.Tuple)):
            items = [value(x) for x in node.elts]
            return items if isinstance(node, ast.List) else tuple(items)
        if isinstance(node, ast.Name):
            if node.id not in values:
                stop(node, f"«{node.id}» non è definito")
            return values[node.id]
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            a, b = value(node.left), value(node.right)
            if type(a) is type(b) and isinstance(a, (str, list)) and len(a) + len(b) <= 100_000:
                return a + b
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _VALORI:
            args, kwargs = arguments(node)
            try:
                return _VALORI[node.func.id](*args, **kwargs)
            except (TypeError, ValueError) as exc:
                stop(node, str(exc))
        stop(node, "istruzione non ammessa: la mappa contiene solo valori e richiami r(...) e u(...)")

    def arguments(call):
        if any(isinstance(a, ast.Starred) for a in call.args) or any(k.arg is None for k in call.keywords):
            stop(call, "istruzione non ammessa: argomenti con *")
        return [value(a) for a in call.args], {k.arg: value(k.value) for k in call.keywords}

    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            values[node.targets[0].id] = value(node.value)
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            continue  # a docstring
        elif (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
              and isinstance(node.value.func, ast.Name) and node.value.func.id in ("r", "u")):
            args, kwargs = arguments(node.value)
            calls.append((node.lineno, node.value.func.id, args, kwargs))
        else:
            stop(node, "istruzione non ammessa: la mappa contiene solo valori e richiami r(...) e u(...)")
    return values, calls


def leggi_studio(cartella):
    """The «collegamenti» section of studio.json (folder of the spec first, then the user's own), or {}."""
    for f in (os.path.join(cartella, "studio.json"), os.path.expanduser("~/.claude/legal-it/studio.json")):
        if os.path.isfile(f):
            try:
                with open(f, encoding="utf-8") as fh:
                    sezione = json.load(fh).get("collegamenti") or {}
            except (OSError, ValueError, AttributeError) as exc:
                print(f"-- {f} non si legge ({exc}): uso i valori predefiniti")
                continue
            if isinstance(sezione, dict) and sezione:
                return sezione
    return {}


class Spec:
    def __init__(self, path):
        self.path = path
        self.dir = os.path.dirname(os.path.abspath(path))
        values, calls = leggi_spec(path)
        g = values.get
        if not g("ATTO"):
            raise ErroreMappa("La mappa non indica ATTO (il PDF dell'atto).")
        self.atto = self._p(g("ATTO"))
        self.base = g("BASE", self.dir)
        self.out = self._p(g("USCITA", "copia di lettura.pdf"))
        if os.path.realpath(self.out) == os.path.realpath(self.atto):
            raise ErroreMappa("USCITA e ATTO sono lo stesso file: la copia sovrascriverebbe l'atto.")
        self.titolo = g("TITOLO", "Copia di lettura")
        self.nome = g("NOME_ATTO", "Atto")
        self.autore = g("AUTORE") or str(leggi_studio(self.dir).get("autore") or "")
        self.docs = [(tuple(d) + (None,) * 4)[:4] for d in g("DOCS", [])]
        self.sent = []
        for s in g("SENTENZE", []):
            archivio = ARCHIVI.get(str(s[2] if len(s) > 2 else "civile").lower())
            if archivio is None:
                raise ErroreMappa(f"SENTENZE, {s[0]}: archivio «{s[2]}» sconosciuto ({', '.join(ARCHIVI)}).")
            if not re.fullmatch(r"\d+/\d{4}", s[0]):
                raise ErroreMappa(f"SENTENZE: la chiave «{s[0]}» deve essere «numero/anno».")
            self.sent.append((s[0], s[1], archivio))
        self.dsent = self._p(g("DIR_SENTENZE", "sentenze"))
        self.solo_ocr = set(g("SOLO_OCR", []))
        entries = self.docs + self.sent
        for what, i in (("Chiavi", 0), ("Titoli", 1)):  # titles become bookmarks: the checks find pages by them
            names = [x[i] for x in entries]
            twice = sorted({n for n in names if names.count(n) > 1})
            if twice:
                raise ErroreMappa(f"{what} ripetuti in DOCS/SENTENZE: " + ", ".join(twice))
        self.R = []
        for riga, nome, args, kwargs in calls:
            try:
                (self._r if nome == "r" else self._u)(*args, **kwargs)
            except TypeError as exc:
                raise ErroreMappa(f"{os.path.basename(path)}, riga {riga}: {nome}(...) non valido ({exc})")

    def _p(self, x):
        return x if os.path.isabs(x) else os.path.join(self.dir, x)

    def _r(self, before, txt, key, page=None, mark=None):
        self.R.append((before, txt, key, page, mark))

    def _u(self, before, txt, url=None):
        """*url*: the citation to resolve when the linked words are not enough, or a full URL."""
        self.R.append((before, txt, "URL", url or txt, None))

    def source(self, pat):
        hits = sorted(glob.glob(os.path.join(self.base, pat)))
        if len(hits) != 1:
            raise ErroreMappa(f"Il modello «{pat}» trova {len(hits)} file: ne serve esattamente uno.\n  " + "\n  ".join(hits[:6]))
        return hits[0]

    def sentenza_txt(self, key):
        return os.path.join(self.dsent, key.replace("/", "_") + ".txt")
