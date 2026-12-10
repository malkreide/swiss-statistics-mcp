"""``result.error`` muss auch am Protokoll-Flag ankommen.

Die Modelle unterscheiden Fehler von Antworten ueber ``error`` auf oberster
Ebene. Bis 0.9.0 setzte das SDK dazu ``CallToolResult.isError`` auf ``false`` —
ein Client, der nur das Flag liest (eine Shell-Pipeline ueber mcpfs, eine
Wiederholungsschleife), hielt «AGVCH-API-Fehler 503» fuer eine Antwort.

Die Positivkontrolle haelt die Grenze fest, die ``test_lookup_not_found_is_graceful``
schon fuer das Modell zieht: eine leere Trefferliste ist kein Fehler.

Geprueft ueber einen echten ``Client``: nur dort ist ``is_error`` zu sehen.
"""

from __future__ import annotations

from unittest.mock import patch

import httpx
from mcp import Client
from test_server import _fake_get_text_factory

from swiss_statistics_mcp.server import mcp

_ARGS = {"params": {"name_or_bfs_number": "Atlantis", "valid_at_date": "2025-01-01"}}


async def test_quellenfehler_kommt_als_fehler() -> None:
    anfrage = httpx.Request("GET", "https://sms.bfs.admin.ch/x")
    fehler = httpx.HTTPStatusError(
        "", request=anfrage, response=httpx.Response(503, request=anfrage)
    )
    with patch("swiss_statistics_mcp.server._get_text", side_effect=fehler):
        async with Client(mcp) as client:
            result = await client.call_tool("lookup_commune", _ARGS)

    assert result.is_error is True, "ein 503 ist keine Auskunft ueber Gemeinden"
    assert "503" in result.structured_content["error"]
    assert result.structured_content["hint"], "der Hinweis bleibt im Ergebnis"


async def test_keine_treffer_bleiben_ergebnis() -> None:
    with patch("swiss_statistics_mcp.server._get_text", side_effect=_fake_get_text_factory()):
        async with Client(mcp) as client:
            result = await client.call_tool("lookup_commune", _ARGS)

    assert result.is_error is False, "«keine Gemeinde dieses Namens» ist eine Antwort"
    assert result.structured_content["total_matches"] == 0
