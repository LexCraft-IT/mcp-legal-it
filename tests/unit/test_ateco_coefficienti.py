"""Flat-rate coefficients of `codici_ateco.json` against annex 4 of L. 190/2014.

The groups are those of the annex as replaced by annex 2 of L. 145/2018 (art. 1 co. 10),
read on the Gazzetta Ufficiale n. 302 of 31/12/2018, Suppl. ord. n. 62 (18G00172).
"""

import json
from pathlib import Path

import pytest

import mcp_legal_it

_VOCI = json.loads(
    (Path(mcp_legal_it.__file__).parent / "data" / "codici_ateco.json").read_text(encoding="utf-8")
)["voci"]


def _allegato_4(codice: str) -> int:
    cifre = codice.replace(".", "")
    divisione = int(cifre[:2])
    if divisione in (10, 11):
        return 40
    if cifre.startswith("461"):
        return 62
    if cifre.startswith("478"):
        return 40 if cifre.startswith("4781") else 54
    if divisione in (45, 46, 47, 55, 56):
        return 40
    if divisione in (41, 42, 43, 68):
        return 86
    if divisione in (64, 65, 66, 85, 86, 87, 88) or 69 <= divisione <= 75:
        return 78
    return 67


@pytest.mark.parametrize("voce", _VOCI, ids=lambda v: v["codice"])
def test_coefficiente_is_the_one_of_annex_4(voce):
    assert voce["coefficiente"] == _allegato_4(voce["codice"])
