"""Was die Live-Suite am STAT-TAB-Katalog prueft — und gegen welche Basis.

Live-Lauf vom 7.12.2026: `test_live_browse_catalog_themes` verlangte mehr als
600 Tabellen und bekam 578. Die Quelle bestaetigte die Zahl in drei Sprachen;
README und Server-Beschreibung nannten 682. Die Wache hatte Recht, aber sie
konnte nur «zu wenig» sagen. Welche Tabellen fehlten, ob eine davon vom Server
gebraucht wurde, und ob 600 ueberhaupt je gemessen war, sagte sie nicht.

Daraus zwei getrennte Fragen:

- **Der Vertrag:** Steht jede Tabelle, die der Server abfragt, noch im
  Katalog? Fehlt eine, ist ein Tool kaputt — das ist ein Befund, egal wie gross
  der Katalog sonst ist.
- **Die Drift:** Ist der Katalog stark unter die aufgezeichnete Liste
  geschrumpft? Das bricht nichts am Server, gehoert aber gesehen, und dann mit
  den verschwundenen IDs, nicht mit einer Zahl.

Die Basis ist `tests/fixtures/pxweb_catalog.json`, aufgezeichnet von
`scripts/record_pxweb_catalog.py`. Dass der Katalog laufend wandert, ist belegt:
zwischen dem 8.12. und dem 11.12.2026 fielen zwei weitere Bildungstabellen weg.
"""

from __future__ import annotations

import re
from pathlib import Path

from fixture_data import fixture_json

SERVER = Path(__file__).resolve().parent.parent / "src" / "swiss_statistics_mcp" / "server.py"

# Nur String-Literale in doppelten Anfuehrungszeichen: so steht jede Tabelle,
# die der Server abfragt. Erwaehnungen in Kommentaren (das Muster-Beispiel
# `px-x-1234567890_123`) und in Fliesstext («cubes px-x-0904030000_101/_104 …
# are not queried here») haben kein Anfuehrungszeichen direkt an der ID.
_USED = re.compile(r'"(px-[a-z]-\d{8,12}_\d{1,4})"')

# Kein Messwert, eine Setzung: Der Sprung, der am 7.12. auffiel, waren 15 %
# (682 -> 578); kleinere Wanderung soll die Suite nicht rot faerben. Was die
# Nutzer trifft, faengt ohnehin der Vertragstest oben, unabhaengig davon.
DRIFT_TOLERANCE = 0.10


def used_table_ids() -> set[str]:
    """Jede Tabellen-ID, die `server.py` als String-Literal fuehrt."""
    return set(_USED.findall(SERVER.read_text(encoding="utf-8")))


def recorded_catalog() -> dict:
    """Die aufgezeichnete Katalogliste samt `_provenance`."""
    return fixture_json("pxweb_catalog.json")


def drift_report(live_ids: set[str]) -> tuple[bool, list[str], str]:
    """(zu stark geschrumpft?, verschwundene IDs, Bericht) gegen die Aufzeichnung."""
    rec = recorded_catalog()
    base = set(rec["dbids"])
    when = rec["_provenance"]["recorded_at"][:10]
    gone = sorted(base - live_ids)
    new = sorted(live_ids - base)
    floor = int(len(base) * (1 - DRIFT_TOLERANCE))
    report = (
        f"{len(live_ids)} Tabellen live, {len(base)} am {when} aufgezeichnet "
        f"(Untergrenze {floor}); {len(gone)} verschwunden, {len(new)} neu. "
        f"Verschwunden: {gone[:20]}{' …' if len(gone) > 20 else ''}. "
        "Erst einordnen, dann ggf. `python scripts/record_pxweb_catalog.py`."
    )
    return len(live_ids) < floor, gone, report
