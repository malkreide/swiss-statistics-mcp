#!/usr/bin/env python3
"""Zeichnet die vollstaendige Tabellenliste von STAT-TAB auf.

    python scripts/record_pxweb_catalog.py

WARUM. Am 7.12.2026 meldete der Live-Lauf 578 Tabellen, wo README und
Server-Beschreibung 682 nannten und der Test mehr als 600 verlangte. Die Quelle
bestaetigte die 578 — in drei Sprachen dieselben IDs. *Welche* Tabellen fehlten,
liess sich nicht mehr sagen: Es gab keine aufgezeichnete Liste, nur eine Zahl.
Sechs der 21 Themen waren leer; ob sie es vorher schon waren, blieb offen.

Diese Aufnahme schliesst die Luecke fuer das naechste Mal. Sie ist absichtlich
ein Vollabzug und kein Ausschnitt wie die Fixtures aus `record_fixtures.py`:
Gebraucht wird sie gerade fuer die Aussage ueber den Bestand — die Live-Suite
vergleicht den heutigen Katalog mit ihr und nennt die verschwundenen IDs.

Deshalb steht sie auch nicht in `record_fixtures.py`: Jenes Skript zeichnet
alles neu auf und aendert dabei Fixtures, auf die andere Tests bauen. Die
Katalogliste neu aufzunehmen ist eine eigene Entscheidung — sie verschiebt die
Basis, gegen die die Drift-Wache misst. Nur aufzeichnen, nachdem eine Drift
eingeordnet ist, nie um einen roten Live-Test gruen zu machen.

Ausgabe: `tests/fixtures/pxweb_catalog.json` mit `_provenance` (Datum, URL,
Anzahl, SHA-256 der sortierten IDs) und `dbids` (sortiert).
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

import httpx

PXWEB = "https://www.pxweb.bfs.admin.ch/api/v1"
URL = f"{PXWEB}/de/"
FIXTURE = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "pxweb_catalog.json"
DBID = re.compile(r"^px-[a-z]-\d{8,12}_\d{1,4}$")


def digest(dbids: list[str]) -> str:
    return hashlib.sha256("\n".join(sorted(dbids)).encode()).hexdigest()


def record() -> int:
    recorded_at = datetime.now(UTC)
    resp = httpx.get(URL, timeout=60.0)
    if resp.status_code != 200:
        print(f"HTTP {resp.status_code}: {resp.text[:200]} — nichts geschrieben", file=sys.stderr)
        return 1
    rows = resp.json()
    dbids = [row["dbid"] for row in rows]
    # Eine Liste, die nicht nach Katalog aussieht, ist ein Befund, keine Fixture.
    bad = [d for d in dbids if not DBID.match(d)]
    if not dbids or bad or len(set(dbids)) != len(dbids):
        print(
            f"unerwartete Liste: {len(dbids)} Eintraege, {len(set(dbids))} eindeutig, "
            f"{len(bad)} ohne Tabellen-Form (z. B. {bad[:3]}) — nichts geschrieben",
            file=sys.stderr,
        )
        return 1
    dbids = sorted(dbids)
    out = {
        "_provenance": {
            "recorded_at": recorded_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "script": "scripts/record_pxweb_catalog.py",
            "url": URL,
            "count": len(dbids),
            "sha256_sorted_dbids": digest(dbids),
            "note": (
                "Vollabzug der Tabellen-IDs, keine Titel. Basis der Drift-Wache in "
                "der Live-Suite; neu aufzeichnen verschiebt diese Basis."
            ),
        },
        "dbids": dbids,
    }
    FIXTURE.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(dbids)} Tabellen -> {FIXTURE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(record())
