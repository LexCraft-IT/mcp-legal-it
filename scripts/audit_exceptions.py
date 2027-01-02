"""Known vulnerabilities pip-audit may ignore for a while, each with a reason and an end.

Prints the identifiers still excepted, one per line, for .github/workflows/security-audit.yml.
An exception ends by itself: on its last day, or as soon as PyPI has a newer release of the
package than the one it was written for. It is then no longer printed, and the audit fails until
someone upgrades the package or looks at the case again.
"""

import json
import sys
import urllib.request
from datetime import date, datetime, timezone
from typing import NamedTuple


class Eccezione(NamedTuple):
    id: str
    package: str
    latest: str  # the newest release when the exception was written: none fixes it
    until: date  # first day the audit fails again
    reason: str


#: None today. The last one, Pillow (#221), ended with Pillow 13.1.0.
ECCEZIONI: tuple[Eccezione, ...] = ()


def latest_release(package: str) -> str:
    with urllib.request.urlopen(f"https://pypi.org/pypi/{package}/json", timeout=30) as r:
        return json.load(r)["info"]["version"]


def attive(oggi: date, ultima=latest_release) -> list[str]:
    """Identifiers still excepted on *oggi*; the reason for each decision goes to stderr."""
    out = []
    for e in ECCEZIONI:
        if oggi >= e.until:
            print(f"{e.id}: exception ended on {e.until}", file=sys.stderr)
        elif (nuova := ultima(e.package)) != e.latest:
            print(f"{e.id}: {e.package} {nuova} is out, exception ended", file=sys.stderr)
        else:
            print(f"{e.id}: ignored until {e.until}: {e.reason}", file=sys.stderr)
            out.append(e.id)
    return out


if __name__ == "__main__":
    print("\n".join(attive(datetime.now(timezone.utc).date())))
