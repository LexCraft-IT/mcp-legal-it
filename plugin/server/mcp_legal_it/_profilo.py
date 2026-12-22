"""LEGAL_PROFILE, read once when the server is built: an unknown name refuses to start (#76).

A reduced profile is asked for to get FEWER tools (often: no tool that goes online). Falling
back to `full` on a typo did the opposite in silence, so the server fails closed instead.
This module imports nothing from the server, so the console entry point can catch the error
and print it without a traceback.
"""
from __future__ import annotations

import os
from collections.abc import Iterable


class ProfiloSconosciuto(ValueError):
    """LEGAL_PROFILE names no profile, or LEGAL_TOOLS no tool."""


def strumenti_richiesti(noti: Iterable[str]) -> "tuple[set[str], set[str]] | None":
    """``(names, unknown)`` of LEGAL_TOOLS, a comma-separated list of the tools to expose; None when unset.

    A host that keeps its user's choice by name must still start after an update: a name this
    version does not have is left out and reported. A list with no known name refuses to start,
    since the alternative would be every tool, those that go online included.
    """
    valore = os.environ.get("LEGAL_TOOLS")
    if valore is None or not valore.strip():
        return None
    chiesti = {n.strip() for n in valore.split(",") if n.strip()}
    nomi = chiesti & set(noti)
    if not nomi:
        raise ProfiloSconosciuto("LEGAL_TOOLS non nomina nessuno strumento di questa versione: il server non parte, "
                                 "perché altrimenti li esporrebbe tutti.")
    return nomi, chiesti - nomi


def profilo_richiesto(profili: Iterable[str]) -> str:
    """The profile LEGAL_PROFILE asks for ("full" when unset or blank); refuses an unknown one."""
    nome = os.environ.get("LEGAL_PROFILE", "full").strip() or "full"
    validi = sorted(profili)
    if nome != "full" and nome not in validi:
        raise ProfiloSconosciuto(
            f"LEGAL_PROFILE={nome!r} non è un profilo. Valori ammessi: full, {', '.join(validi)}. "
            "Il server non parte: con un profilo sconosciuto esporrebbe tutti gli strumenti, "
            "compresi quelli che vanno in rete."
        )
    return nome
