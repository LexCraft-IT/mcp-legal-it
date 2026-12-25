"""The public pages load nothing from third parties; the READMEs' tool tables match the server."""
import re
from pathlib import Path

import pytest

from mcp_legal_it.server import mcp

ROOT = Path(__file__).resolve().parents[2]
PAGES = ROOT / "docs" / "release-notes" / "pages"
# What a browser fetches by itself: a plain <a href> is followed only on a click.
_CARICATI = re.compile(
    r"""<link\b[^>]*?\bhref\s*=\s*["']([^"']+)|\bsrc\s*=\s*["']([^"']+)|url\(\s*["']?([^"')]+)|@import\s+["']([^"']+)""",
    re.I,
)
# «| 12 | Atti ANAC | 3 | `cerca_atti_anac` … |», with or without the leading number.
_RIGA = re.compile(r"^\| (?:\d+ \| )?[^|`]+ \| (\d+)(?: \(\+2 con Brocardi\))? \| `", re.M)


def _loaded(path: Path) -> list[str]:
    return [next(filter(None, m)) for m in _CARICATI.findall(path.read_text(encoding="utf-8"))]


@pytest.mark.parametrize("path", [*sorted(PAGES.glob("*.html")), *sorted(PAGES.rglob("*.css"))], ids=lambda p: p.name)
def test_a_public_page_loads_only_its_own_files(path):
    loaded = _loaded(path)
    assert loaded, f"{path.name}: nothing found, the pattern no longer reads the page"
    for ref in loaded:
        assert not re.match(r"(?:[a-z]+:)?//", ref, re.I), f"{path.name} loads {ref} from a third party"
        assert (path.parent / ref).is_file(), f"{path.name}: {ref} is missing"


@pytest.mark.parametrize("name", ["README.md", "plugin/README.md"])
async def test_the_category_table_adds_up_to_the_exposed_tools(name):
    counts = [int(n) for n in _RIGA.findall((ROOT / name).read_text(encoding="utf-8"))]
    if not counts:
        pytest.skip(f"{name} has no category table")
    assert sum(counts) == len(await mcp.list_tools())
