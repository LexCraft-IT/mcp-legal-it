"""The collegamenti-atto skill: the spec is read without running it; decisions and statutes come from the API.

The PDF tests need PyMuPDF (fetched at run time by the skill, not a dependency of ours): skipped without it.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

SKILL = Path(__file__).resolve().parents[2] / "content" / "skills" / "collegamenti-atto"
sys.path.insert(0, str(SKILL / "scripts"))
import fonti  # noqa: E402
import mappa  # noqa: E402

sys.path.pop(0)


def _spec(tmp_path, testo):
    p = tmp_path / "spec.py"
    p.write_text(testo, encoding="utf-8")
    return p


# --- the spec --------------------------------------------------------------------------------

def test_example_spec_is_readable():
    s = mappa.Spec(str(SKILL / "assets" / "spec_esempio.py"))
    assert [d[0] for d in s.docs] == ["SENT", "CIT", "D4", "D7"]
    assert s.docs[0][3] is None and s.docs[1][3] == (2, 13)
    assert s.sent[0][2] == "civile" and s.sent[1][2] == "costituzionale"
    assert ("termine dell’", "art. 183", "URL", "art. 183 c.p.c.", None) in s.R


def test_specs_written_for_the_first_version_still_read(tmp_path):
    s = mappa.Spec(str(_spec(tmp_path, 'ATTO = "a.pdf"\nB = "x/"\nDOCS = [("A", "Uno", B + "a.pdf", None)]\n'
                             'u("di ", "art. 1 c.c.", norma("cc", "1"))\n'
                             'u("di ", "art. 12", urn("legge:1948-02-08;47", 12))\n'
                             'r(before="x ", txt="doc. 1", key="A", page=2)\n')))
    assert s.docs[0][2] == "x/a.pdf"
    assert s.R[0][3] == "art. 1 c.c."
    assert s.R[1][3].endswith("legge:1948-02-08;47~art12")
    assert s.R[2] == ("x ", "doc. 1", "A", 2, None)


@pytest.mark.parametrize("riga", [
    "import os",
    "__import__('os').system('x')",
    "open('x', 'w')",
    "X = open('x', 'w')",
    "X = [open('x') for _ in (1,)]",
    "X = ATTO.__class__",
    "X = f'{ATTO}'",
    "X = 'a' * 9**9",
    "r(*ATTO)",
    "u('a', 'b', open('x'))",
    "def r(): pass",
    "r = u",
    "if True: X = 1",
    "class A: pass",
])
def test_nothing_in_a_spec_is_executed(tmp_path, monkeypatch, riga):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(mappa.ErroreMappa):
        mappa.Spec(str(_spec(tmp_path, f'ATTO = "a.pdf"\n{riga}\n')))
    assert not (tmp_path / "x").exists()


@pytest.mark.parametrize("testo", [
    'ATTO = "a.pdf"\nDOCS = [("A", "Uno", "a"), ("A", "Due", "b")]',
    'ATTO = "a.pdf"\nDOCS = [("A", "Uno", "a"), ("B", "Uno", "b")]',
    'ATTO = "a.pdf"\nSENTENZE = [("1/2024", "x", "altro")]',
    'ATTO = "a.pdf"\nSENTENZE = [("../x", "x")]',
    'ATTO = "a.pdf"\nUSCITA = "a.pdf"',
    'ATTO = "a.pdf"\nr("solo uno")',
    'ATTO = "a.pdf"\nu("a", "b", norma("xx", 1))',
    'DOCS = []',
    'ATTO = (',
])
def test_wrong_specs_stop_with_a_message(tmp_path, testo):
    with pytest.raises(mappa.ErroreMappa):
        mappa.Spec(str(_spec(tmp_path, testo)))


def test_author_from_studio_json_and_spec_first(tmp_path):
    (tmp_path / "studio.json").write_text(json.dumps({"collegamenti": {"autore": "Studio X"}}), encoding="utf-8")
    assert mappa.Spec(str(_spec(tmp_path, 'ATTO = "a.pdf"'))).autore == "Studio X"
    assert mappa.Spec(str(_spec(tmp_path, 'ATTO = "a.pdf"\nAUTORE = "Y"'))).autore == "Y"


def test_no_studio_name_in_the_skill():
    for f in SKILL.rglob("*"):
        if f.suffix in (".py", ".md"):
            assert "SAPG" not in f.read_text(encoding="utf-8"), f


# --- decisions and statutes --------------------------------------------------------------------

def _decisione(**k):
    base = dict(esito="trovata", motivo=None, archivio_dal=None, errore=None, candidati=(), testo_grezzo=None,
                attributi=SimpleNamespace(estremi="Cass. civ., n. 1/2024"), fonte=SimpleNamespace(nome="Italgiure"))
    return SimpleNamespace(**{**base, **k})


def _grezzo(testo, epigrafe=None, dispositivo=None):
    return SimpleNamespace(testo=testo, epigrafe=epigrafe, dispositivo=dispositivo)


@pytest.mark.parametrize("risposta, scritto", [
    (_decisione(testo_grezzo=_grezzo("parola " * 200)), True),
    (_decisione(testo_grezzo=_grezzo("La sentenza richiesta è in fase di oscuramento")), False),
    (_decisione(), False),
    (_decisione(esito="non_trovata", motivo="fuori_archivio"), False),
    (_decisione(esito="ambigua", candidati=(SimpleNamespace(attributi=None),)), False),
])
def test_only_a_real_text_is_written(tmp_path, monkeypatch, risposta, scritto):
    async def leggi(_rif):
        return risposta
    monkeypatch.setattr(fonti, "carica_api", lambda: SimpleNamespace(leggi_decisione=leggi, RiferimentoDecisione=SimpleNamespace))
    spec = mappa.Spec(str(_spec(tmp_path, 'ATTO = "a.pdf"\nSENTENZE = [("1/2024", "x")]')))
    assert fonti.scarica_sentenze(spec) == (0 if scritto else 1)
    assert Path(spec.sentenza_txt("1/2024")).exists() is scritto


def test_addresses_of_statutes_offline():
    e = fonti.collega_norme(["art. 1456 c.c.", "art. 348-bis c.p.c.", "art. 1 legge inventata", "https://x.it/a"])
    assert e["art. 1456 c.c."][0].endswith("regio.decreto:1942-03-16;262:2~art1456")
    assert e["art. 348-bis c.p.c."][0].endswith("regio.decreto:1940-10-28;1443:1~art348bis")
    assert e["art. 1 legge inventata"][0] is None and e["art. 1 legge inventata"][1]
    assert e["https://x.it/a"] == ("https://x.it/a", None)


def test_wrong_article_fails_the_check(monkeypatch):
    api = fonti.carica_api()

    async def testo(dati, *, canale):
        ok = dati.numero_articolo == "1456"
        return SimpleNamespace(esito="trovato" if ok else "articolo_non_trovato", errore=None, url=dati.url, article_text="Art.")
    finta = SimpleNamespace(riferimento_da_parametri=api.riferimento_da_parametri, testo_articolo=testo)
    monkeypatch.setattr(fonti, "carica_api", lambda: finta)
    base = mappa.NIR + "regio.decreto:1942-03-16;262:2~art"
    assert fonti.verifica_norme([base + "1456!vig=2026-12-11"])[0][1] is True
    esiti = fonti.verifica_norme([base + "1456", base + "99999", "https://eur-lex.europa.eu/eli/reg/2016/679/oj/ita"])
    assert [ok for _, ok, _ in esiti] == [True, False, None]


# --- the PDF ---------------------------------------------------------------------------------

@pytest.fixture
def copia(tmp_path, monkeypatch, capsys):
    pytest.importorskip("pymupdf")
    if not shutil.which("tesseract"):
        pytest.skip("tesseract")
    monkeypatch.syspath_prepend(str(SKILL / "scripts"))
    import collega
    d = tmp_path / "es"
    collega.main(["esempio", str(d)])
    spec = d / "spec.py"
    (d / "sentenze").mkdir()
    for k, passo in (("31310_2024", "soluzioni contrastanti nella giurisprudenza di questa Corte"), ("77_2018", "gravi ed eccezionali ragioni")):
        (d / "sentenze" / f"{k}.txt").write_text("Estremi\n\nTesto di prova: " + passo + ".\n", encoding="utf-8")
    t = spec.read_text(encoding="utf-8").replace('"art. 3 del D.Lgs. n. 231/2002")', '"art. 3 del D.Lgs. n. 231/2002", "art. 3 d.lgs. 9 ottobre 2002, n. 231")')
    spec.write_text(t, encoding="utf-8")
    return collega, spec


def test_example_builds_and_passes_its_checks(copia, capsys):
    collega, spec = copia
    assert collega.main(["build", str(spec)]) == 0
    assert collega.main(["check", str(spec)]) == 0
    assert collega.main(["virgolettati", str(spec)]) == 0
    out = capsys.readouterr().out
    assert "9 collegamenti su 9 richiami" in out and "0 diverse" in out
    assert "CONTROLLO SUPERATO" in out and "2 virgolettati, 0 da guardare" in out
    assert collega.main(["build", str(spec)]) == 0  # its own copy is rebuilt in place


@pytest.mark.parametrize("da, a, atteso", [
    ('"SENT", 5,', '"SENT", 4,', "DEBOLE"),
    ('"CIT", 12,', '"CIT", 14,', "PAGINA FUORI DAL DOCUMENTO"),
    ('"art. 1456 c.c.")', '"art. 1456 c.c.", "art. 1 legge inventata")', "NORMA SENZA COLLEGAMENTO"),
    ('entro trenta giorni")', 'entro sessanta giorni")', "DEBOLE"),
    ('"il contratto deve', '"il contratto non deve', "DEBOLE"),
    ('"doc. 4, art. 6"', '"doc. 9"', "NON TROVATO"),
])
def test_mistakes_are_reported(copia, capsys, da, a, atteso):
    collega, spec = copia
    t = spec.read_text(encoding="utf-8")
    assert da in t
    spec.write_text(t.replace(da, a), encoding="utf-8")
    assert collega.main(["build", str(spec)]) == 1
    assert atteso in capsys.readouterr().out
    assert collega.main(["check", str(spec)]) == 1  # never an all-clear on a build with errors


def test_a_decision_without_text_is_a_notice(copia, capsys):
    collega, spec = copia
    (spec.parent / "sentenze" / "77_2018.txt").unlink()
    assert collega.main(["build", str(spec)]) == 0
    assert collega.main(["check", str(spec)]) == 0
    assert capsys.readouterr().out.count("-- decisione senza testo") == 2


@pytest.mark.parametrize("quale", ["spec.py", "atto.pdf"])
def test_a_stale_copy_fails_the_checks(copia, capsys, quale):
    collega, spec = copia
    collega.main(["build", str(spec)])
    f = spec.parent / quale
    f.write_bytes(f.read_bytes() + b"\n# x\n")
    assert collega.main(["check", str(spec)]) == 1
    assert collega.main(["virgolettati", str(spec)]) == 1
    assert "cambiat" in capsys.readouterr().out


def test_notes_and_form_fields_reach_the_copy(copia):
    import pymupdf
    collega, spec = copia
    f = spec.parent / "documenti" / "doc. 4.pdf"
    d = pymupdf.open(f)
    d[0].add_freetext_annot((100, 300, 400, 340), "DEPOSITATO IN COPIA")
    w = pymupdf.Widget()
    w.field_name, w.field_type, w.field_value = "euro", pymupdf.PDF_WIDGET_TYPE_TEXT, "EURO 10.000"
    w.rect = pymupdf.Rect(100, 400, 300, 430)
    d[0].add_widget(w)
    dati = d.tobytes()
    f.write_bytes(dati)
    assert collega.main(["build", str(spec)]) == 0
    testo = " ".join(p.get_text() for p in pymupdf.open(next(spec.parent.glob("*collegamenti.pdf"))))
    assert "DEPOSITATO IN COPIA" in testo and "EURO 10.000" in testo
    assert collega.main(["check", str(spec)]) == 0
    assert f.read_bytes() == dati


def test_someone_elses_file_is_never_overwritten(copia):
    collega, spec = copia
    altro = spec.parent / "2027-01-15 Memoria di replica con collegamenti.pdf"
    shutil.copyfile(spec.parent / "atto.pdf", altro)
    prima = altro.read_bytes()
    with pytest.raises(SystemExit):
        collega.main(["build", str(spec)])
    assert altro.read_bytes() == prima
