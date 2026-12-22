"""Symmetric tool-name prefix rewriting between corpus (bare) and targets."""
from __future__ import annotations

import re

# Not after a word character or ':' (already prefixed), nor as a parameter value: in
# tipo_procedimento="decreto_ingiuntivo" the name is a string the tool compares, and a prefix
# would make it refuse the value (#200). A name in straight quotes is always a value. A call after '=' (x=tool(...)) is still a reference.
_NOT_A_VALUE = r"(?<![\w:\"'])(?!(?<==){name}(?!\w|\.\w|\())"
_STRIP_RE = re.compile(r"legal-it:([a-z0-9_]+)")


def _reference(tool: str) -> str:
    """Pattern of *tool* where the text refers to the tool, not to a parameter value."""
    name = re.escape(tool)
    return _NOT_A_VALUE.format(name=name) + rf"{name}(?!\w|\.\w)"


def strip_prefixes(text: str) -> tuple[str, list[str]]:
    """Remove every 'legal-it:' prefix; return (new_text, sorted unique tool names found)."""
    found: set[str] = set()

    def repl(m: re.Match[str]) -> str:
        found.add(m.group(1))
        return m.group(1)

    return _STRIP_RE.sub(repl, text), sorted(found)


def find_bare_tools(text: str, vocabulary: list[str]) -> list[str]:
    """Vocabulary tool names that appear unprefixed in the text (word-bounded).

    The (?!\\w|\\.\\w) lookahead excludes file-path/extension contexts like
    `data/contributo_unificato.json` (tool name followed by .word).
    """
    hits = []
    for tool in vocabulary:
        if re.search(_reference(tool), text):
            hits.append(tool)
    return sorted(hits)


def add_prefixes(text: str, tools: list[str], template: str = "legal-it:{}") -> str:
    """Prefix every word-bounded occurrence of each tool name.

    The lookbehind excludes '_' and ':' so mcp__legal-it__X and legal-it:X are
    never touched — add_prefixes(strip_prefixes(t)) is byte-identical. A parameter
    value (key="tool", key=tool) is left as written.
    """
    for tool in sorted(set(tools), key=len, reverse=True):
        text = re.sub(
            _reference(tool), template.format(tool), text
        )
    return text
