"""The tools' names and arguments stay put for the whole 3.x series.

An application keeps its user's choice of tools by name and calls them with the arguments of the
version it was built on. Within 3.x a tool may be added and an optional argument may be added; no
tool is removed or renamed, no argument is removed, renamed, made required or given another type,
default or a shorter list of values. A break waits for 4.0.

``tests/fixtures/surface/3.x.json`` is the promise. After ADDING something, extend it with
``SURFACE_UPDATE=1 pytest tests/unit/test_stable_surface.py``: the update refuses to drop anything.
"""

import asyncio
import json
import os
from pathlib import Path

from mcp_legal_it import server

PROMESSA = Path(__file__).resolve().parents[1] / "fixtures" / "surface" / "3.x.json"


def _tipi(schema: dict) -> list[str]:
    """The JSON types an argument takes, sorted («string», «null»…); FastMCP 3 and 4 write them differently."""
    rami = schema.get("anyOf") or [schema]
    return sorted({t for r in rami for t in ([r["type"]] if isinstance(r.get("type"), str) else r.get("type") or ["enum"])}
                  - {"null"})


def _superficie() -> dict:
    tools = asyncio.run(server.mcp.local_provider.list_tools())
    out = {}
    for t in tools:
        schema = t.parameters or {}
        obbligatori = set(schema.get("required", []))
        out[t.name] = {nome: {"required": nome in obbligatori, "types": _tipi(v), "default": v.get("default"),
                              "values": v.get("enum"),
                              "null": any(r.get("type") == "null" for r in v.get("anyOf") or [])}
                       for nome, v in schema.get("properties", {}).items()}
    return out


def _rotture(promessa: dict, oggi: dict) -> list[str]:
    out = []
    for tool, args in promessa.items():
        if tool not in oggi:
            out.append(f"{tool}: removed or renamed")
            continue
        for nome, p in args.items():
            q = oggi[tool].get(nome)
            if q is None:
                out.append(f"{tool}({nome}): removed or renamed")
                continue
            if p.get("null") and not q.get("null"):
                out.append(f"{tool}({nome}): None no longer accepted")
            if q["required"] and not p["required"]:
                out.append(f"{tool}({nome}): now required")
            if not set(p["types"]) <= set(q["types"]):
                out.append(f"{tool}({nome}): type {p['types']} -> {q['types']}")
            if not p["required"] and q["default"] != p["default"]:
                out.append(f"{tool}({nome}): default {p['default']!r} -> {q['default']!r}")
            if q["values"] is not None and (p["values"] is None or not set(p["values"]) <= set(q["values"])):
                out.append(f"{tool}({nome}): fewer values accepted")
        out += [f"{tool}({nome}): new and required" for nome, q in oggi[tool].items() if nome not in args and q["required"]]
    return out


def test_no_tool_or_argument_breaks_within_3x():
    oggi = _superficie()
    if os.environ.get("SURFACE_UPDATE") == "1":
        vecchia = json.loads(PROMESSA.read_text(encoding="utf-8")) if PROMESSA.exists() else {}
        assert not _rotture(vecchia, oggi), "the promise may only grow"
        PROMESSA.parent.mkdir(parents=True, exist_ok=True)
        PROMESSA.write_text(json.dumps(oggi, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    promessa = json.loads(PROMESSA.read_text(encoding="utf-8"))
    assert not _rotture(promessa, oggi), "\n".join(_rotture(promessa, oggi))
    assert set(oggi) == set(promessa), "a new tool: extend the promise with SURFACE_UPDATE=1"


def test_the_check_sees_each_kind_of_break():
    arg = {"required": False, "types": ["string"], "default": "a", "values": ["a", "b"], "null": True}
    base = {"t": {"x": arg}}
    assert _rotture(base, {"t": {"x": arg, "y": {**arg, "values": None}}}) == []
    assert _rotture(base, {}) and _rotture(base, {"t": {}})
    for cambio in ({"required": True}, {"types": ["integer"]}, {"default": "b"}, {"values": ["a"]}, {"null": False}):
        assert _rotture(base, {"t": {"x": {**arg, **cambio}}}), cambio
    assert _rotture(base, {"t": {"x": arg, "y": {**arg, "required": True}}})
