"""The name this program gives itself to every source it asks: its own, never a browser's.

A site that refuses the program under its real name has said no: the tool says so and links the
official page. It never goes back to a borrowed name (decided on 24 December 2026).
Nothing about the user is in the name.
"""

from mcp_legal_it.cli_version import package_version

PAGINA_PROGETTO = "https://github.com/LexCraft-IT/mcp-legal-it"

#: Send this as ``User-Agent``. ``tests/unit/test_nome_vero.py`` fails on a browser's name.
USER_AGENT = f"LegalIT/{package_version()} (+{PAGINA_PROGETTO})"
