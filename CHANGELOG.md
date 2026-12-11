# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Geändert

- **Die Katalog-Wache der Live-Suite misst gegen eine Aufzeichnung statt gegen
  eine Zahl.** Live-Lauf vom 7.12.2026 rot: `test_live_browse_catalog_themes`
  verlangte mehr als 600 Tabellen und bekam 578. Die Quelle bestätigte die Zahl
  in drei Sprachen mit denselben IDs; README und Server-Beschreibung nannten
  682. Welche Tabellen fehlten, liess sich nicht mehr sagen — es gab nur eine
  Zahl. Am 11.12. waren es 576: weggefallen `px-x-1506010000_101` und `_106`.
  Sechs der 21 Themen sind heute leer (Volkswirtschaft, Preise, Energie, Geld/
  Banken/Versicherungen, Öffentliche Verwaltung und Finanzen, Wirtschaftliche
  und soziale Situation); ob sie es vorher schon waren, ist nicht belegt.

  Die Wache ist jetzt zweigeteilt (`tests/catalog_guard.py`):
  - **Vertrag:** Jede Tabelle, die der Server abfragt (die 15 ID-Literale in
    `server.py`), muss STAT-TAB noch listen. Fehlt eine, ist ein Tool kaputt.
    Am 11.12. fehlt keine.
  - **Drift:** Der Katalog darf höchstens 10 % unter die Aufzeichnung fallen;
    die Schwelle ist eine Setzung, kein Messwert. Gemeldet werden die
    verschwundenen IDs, nicht nur eine Zahl. Kleinere Wanderung erscheint als
    Warnung im Log.

  Die Basis ist `tests/fixtures/pxweb_catalog.json` (576 IDs, 11.12.2026), ein
  Vollabzug von `scripts/record_pxweb_catalog.py`. Offline-Tests prüfen ihre
  Prüfsumme und dass jede verwendete Tabelle darin steht.

### Behoben

- **Die Server-Beschreibung nannte 682 Datensätze.** Das Modell las eine Zahl,
  die nicht mehr stimmte. Beschreibung, Docstrings und READMEs nennen keine feste
  Zahl mehr; `bfs_browse_catalog` liefert sie live, die READMEs eine datierte.

## [0.10.0] - 2026-12-11

Minor statt Patch, weil Clients bei Fehlern jetzt `isError: true` sehen
statt eines gewöhnlichen Ergebnisses — ein Verhalten, das Aufrufer
bemerken.

### Release-Pfad

- **`release.yml` lädt `mcp-publisher` in einer festen Version (v1.8.24).**
  `releases/latest` hängte den Registry-Eintrag am Zustand eines fremden
  Release: Am 11.12.2026 erschien v1.8.25 ohne Binaries, der Download lieferte
  404, und amtsblatt-mcp 0.24.0 kam auf PyPI, aber nicht in die MCP Registry.
  `curl` läuft jetzt mit `--fail` und `pipefail`, damit ein HTTP-Fehler den
  Schritt rot macht, statt eine Fehlerseite an `tar` weiterzureichen.
- **`workflow_dispatch` für einen Nachlauf derselben Version.** Ein Re-Run
  fährt die Workflow-Datei des alten Commits und sähe eine Korrektur nie.
  Damit der Nachlauf nicht an den eigenen Spuren scheitert: PyPI
  überspringt eine vorhandene Version (`skip-existing`), die Registry wertet
  ein Duplikat als Erfolg, und die `server.json`-Version kommt aus `pyproject.toml` (bei Tag-Läufen
  gegen den Tag geprüft) statt aus `GITHUB_REF_NAME`, und die GitHub-Release
  entsteht nur beim Tag-Lauf.

### Changed

- **`result.error` kommt als `isError`.** Ist `error` auf oberster Ebene
  gesetzt, meldet der Server das jetzt auch am Protokoll-Flag
  (`CallToolResult.isError: true`). Bisher stand der Fehler nur im Modell,
  und ein Client, der das Flag liest — eine Shell-Pipeline ueber mcpfs, eine
  Wiederholungsschleife —, nahm «API-Fehler 503» als Antwort. Umgesetzt
  zentral (`_BfsServer.call_tool`); Modelle, `error`/`hint` und alle
  Rueckgabestellen bleiben unveraendert. Leere Treffer bleiben Ergebnisse,
  `tests/test_is_error.py` haelt beide Seiten fest.

## [0.9.0] - 2026-11-07

### Added

- **Eine echte 429-Antwort von STAT-TAB, aufgezeichnet.** Bisher prüften die
  Unit-Tests `Retry-After` nur mit erfundenen Werten. `scripts/record_pxweb_429.py`
  überschreitet das deklarierte Limit (50 Aufrufe in 15 s) einmal absichtlich und
  hört beim ersten 429 auf; `tests/fixtures/pxweb_429.json` hält dieselbe Anfrage
  als 200 und als 429 fest. Gemessen am 3.11.2026: 429 nach 45 Anfragen in 2,0 s,
  `Retry-After: 15` (Sekunden, kein Datum), Körper
  `{"error":"429 - Too many requests in too short timeframe. Please try again later."}`.
  Die Versuche, die der Server heute macht, kamen nach 4,3 s und 8,4 s wieder als
  429 zurück; nach den verlangten 15 s kam 200. Zwei Tests lesen die Aufnahme
  durch `_is_transient` und `_parse_retry_after`.

  Das erklärt die 9,4 bis 10,0 s je rotem Aufruf im Live-Lauf vom 2.11.: Der
  Server kappt die 15 s auf `RETRY_WAIT_MAX` (4 s), macht seine drei Versuche
  innerhalb der Sperre und gibt dann `API-Fehler 429` zurück. Was er jetzt
  stattdessen tut, steht unter «Changed».

### Changed

- **Ein `Retry-After` wird abgewartet, wenn er ins Budget passt; sonst nennt das
  Tool die verlangte Pause.** Bisher kappte `_retry_wait` jede Wartezeit auf
  `RETRY_WAIT_MAX` (4 s). Aus STAT-TABs 15 s wurden so 4 s, und alle drei
  Versuche liefen in die Sperre. Jetzt gilt:
  - Passt die Pause samt `RETRY_AFTER_ATTEMPT_RESERVE` (2 s für den folgenden
    Versuch) ins restliche Budget, wird sie voll abgewartet. Der Zufallsaufschlag
    schiebt sie nie über das Budget hinaus.
  - Passt sie nicht, bricht die Wiederholung sofort ab. Statt «API-Fehler 429»
    melden alle 13 Tools «Rate-Limit: … (HTTP 429)» und im Hinweis die Pause in
    Sekunden. Ein 503 mit `Retry-After` heisst «vorübergehend nicht verfügbar».
    Ohne den Header bleibt die bisherige Meldung.

  `RETRY_WAIT_MAX` begrenzt nur noch die eigene Kurve. Gegen die echte Quelle
  geprüft am 4.11.2026: 429 provoziert, danach lieferte `bfs_get_table_metadata`
  nach 17,3 s die Daten; vorher wäre nach rund 9 s `API-Fehler 429` gekommen.

- **Eine STAT-TAB-Abfrage, die das Budget überschreitet, läuft weiter, und der
  nächste Aufruf holt ihr Ergebnis ab.** Die Live-Läufe vom 21.9., 28.9. und
  12.10.2026 wurden alle drei rot, immer an `test_live_population_zurich`, immer
  mit «Zeitüberschreitung». Der Vertrag mit der Quelle hielt jedes Mal. Gemessen
  am 14.10.: Dieselbe kalte Abfrage dauerte einmal 36,1 s und eine Stunde später
  in der Live-Suite mehr als 52 s; warm dauert sie rund 1 s. Kein Budget, das ein
  Client mit 30 s Grenze erlaubt, deckt das ab.

  STAT-TAB rechnet eine abgebrochene Abfrage ohnehin fertig. Unser Abbruch hat
  dort also nichts gespart, er hat nur die Antwort weggeworfen, für die der
  Hinweis «Ein erneuter Aufruf kann gelingen» den Aufrufer zurückschickt. `_post`
  startet die Abfrage deshalb als Task. Der Aufrufer wartet höchstens
  `RETRY_TOTAL_BUDGET` und bekommt dann wie bisher die Zeitüberschreitung; die
  Abfrage läuft weiter, begrenzt durch `MCP_DETACHED_BUDGET` (Vorgabe 120 s).
  Der nächste gleiche Aufruf hängt sich an oder holt das Ergebnis ab.
  Gleichzeitige gleiche Aufrufe teilen sich eine Anfrage.
  Gegen die echte Quelle belegt (Budget zur Demonstration auf 1 s gesenkt):
  Fünf Aufrufe, eine einzige BFS-Anfrage, Daten beim fünften.

  An der Aktualität ändert sich nichts. Ein Ergebnis, das seinen Aufrufer erreicht
  hat, wird nicht aufbewahrt. Aufbewahrt wird nur eines, das niemand abgeholt hat,
  höchstens 10 Minuten und höchstens 32 Stück.

- **Der Live-Test kommt zurück, wie der Hinweis es sagt.** `tests/live_client.py`
  wiederholt nur nach einer Zeitüberschreitung, und nur so oft, dass die
  Wiederholungen zusammen `DETACHED_BUDGET` abdecken. Danach hat auch der Server
  aufgegeben, und eine Zeitüberschreitung ist ein echter Befund. Jeder andere
  Fehler bleibt sofort rot. Die Wiederholungen erscheinen als Warnung im Log: Die
  Antwortzeit wird beobachtet, der Vertrag wird geprüft. Das Budget der Suite zu
  erhöhen hätte eine Konfiguration geprüft, die kein Client fährt.

### Fixed

- **Drei Live-Tests verschwiegen, was die Quelle geantwortet hatte.** Am
  2.11.2026 wies STAT-TAB den Runner mit HTTP 429 ab. Zwei Tests nannten das,
  drei endeten in `KeyError: 'title'`, `'municipality_name'` und `'years'`: Sie
  lasen ein Feld aus einem Ergebnis, das nur `error` trug. Sie prüfen jetzt
  zuerst `"error" not in data` und geben dabei das Ergebnis aus.
- **`test_live_browse_catalog_tables` blieb grün, als jeder Metadatenabruf
  scheiterte.** `fetch_one` fängt den Fehler ab und setzt die Tabellen-ID als
  Titel ein; `returned >= 1` zählte diese Tabellen mit. Der Test verlangt jetzt
  für jede Tabelle einen aufgelösten Titel. Gegenprobe mit nachgestelltem 429
  auf allen Tabellenabrufen: vorher drei `KeyError` und dieser Test grün,
  jetzt alle vier rot mit `API-Fehler 429` bzw. den betroffenen Tabellen-IDs.
  Gegen die echte Quelle alle vier grün (3.11.2026).
- **Der Zeitüberschreitungs-Hinweis versprach, was nicht gemessen war.** «Eine
  engere Auswahl kann die Antwortzeit verkürzen» ist weg: Die Abfrage aus dem
  Live-Test liefert einen einzigen Wert und brauchte trotzdem 36 s. Die gemessene
  Spanne heisst jetzt 14 bis 36 Sekunden statt 14 bis 26.
- **Korrektur zu 0.8.0:** Dort stand, ein abgebrochener Aufruf wärme den Cache
  nicht verlässlich. Die Messreihe vom 14.10. deutet es anders: STAT-TAB rechnet
  weiter, und ein erneuter Aufruf, der zu früh kommt, wartet auf dieselbe
  Rechnung (Abbruch nach 5 s, erneuter Aufruf 26,4 s; Abbruch nach 25,6 s,
  erneuter Aufruf 2 s später 1,0 s). Die Folgerung bleibt richtig, die Begründung
  war falsch: Ein zweiter Versuch innerhalb desselben Aufrufs bringt nichts.

## [0.8.0] - 2026-09-26

### Added


- **`serverInfo`-Identitaet auf dem Draht** (Spec `2026-07-28`, #3002).
  `MCPServer` bekommt `title`, `version`, `description` und `website_url`.
  Die moderne Aera stempelt `serverInfo` in das `_meta` **jeder** Antwort, nicht
  einmal pro Verbindung — und das SDK setzt dort nichts nach: «An unversioned
  server reports an empty `version`; the SDK never substitutes its own».

  Gemessen, nicht vermutet: vorher trug jede moderne Antwort
  `{"name": "swiss_statistics_mcp", "version": ""}`, waehrend `server.json`
  `description` und `websiteUrl` seit jeher fuehrt. Das war keine Luecke
  zwischen Server und Spec, sondern eine Drift zwischen Manifest und Draht —
  die Sorte, die niemandem auffaellt, weil beide Seiten fuer sich gruen
  aussehen. Eine leere Version ist dabei keine fehlende Angabe, sondern eine
  falsche: sie behauptet eine Identitaet und liefert das Feld nicht mit, an dem
  ein Client-Cache, eine Registry oder ein Log zwei Staende auseinanderhalten.

  `version`, `description` und `website_url` kommen aus den Paket-Metadaten,
  nicht aus Literalen: als Literal waere jedes eine dritte Fassung neben
  `pyproject.toml` und `server.json` — und die einzige, die niemand nachfuehrt,
  weil sie nirgends sichtbar ist. Ein Test vergleicht deshalb nicht «ist
  gesetzt», sondern «ist der Metadaten-Wert». `title` bleibt ein Literal, weil
  es diese Angabe sonst nirgends gibt; ein Anzeigename ist keine Paket-Metadate.

  `icons` bleibt ungesetzt — dieses Repo hostet keine Assets, und eine URL zu
  erfinden, hinter der nichts liegt, waere schlechter als das Feld wegzulassen.

  Nebenbefund, nachgemessen und als Test festgehalten: `website_url` ist
  `str | None` **ohne** URL-Pruefung, und der Stempel wird mit `exclude_none`
  gedumpt. `None` laesst das Feld weg, `""` schickt `"websiteUrl": ""` an jeden
  Aufrufer. Ein leeres Feld ist schlechter als ein fehlendes — es behauptet
  Anwesenheit. Genau das war die leere `version`.

- **Die Version hat in `src/` nur noch eine Quelle.** Der User-Agent fuer
  opendata.swiss las die Paket-Metadaten bis hierher in einem *zweiten*,
  eigenen `importlib.metadata`-Aufruf aus — mit einem anderen Fallback
  (`0.0.0` statt `0.0.0+source`). Zwei Lookups auf dieselbe Quelle sind keine
  Redundanz, sondern zwei Wahrheiten: sie koennen sich nur unterscheiden, nie
  ergaenzen. Beide speisen sich jetzt aus `__version__`, und ein Test haelt sie
  zusammen.

- **Die moderne Aera ist an der Drahtform gemessen**
  (`tests/test_modern_wire.py`). `MCPServer.streamable_http_app()` gibt die
  ASGI-App her; die Tests fahren sie mit gefahrenem Lifespan und pruefen an
  echten Antworten: `server/discover`, den `serverInfo`-Stempel, das ab
  `2026-07-28` verpflichtende `resultType`, den SEP-2549-Frischehinweis, das
  `outputSchema` aller 15 Werkzeuge, die benannte Abweisung eines halben
  Envelopes — und dass der DNS-Rebinding-Schutz scharf ist.

  Warum `tests/test_cache_hints.py` das nicht schon erledigt: der
  In-Process-`Client` dispatcht ueber ein `DirectDispatcher`-Paar, «no streams,
  no JSON-RPC framing». Er erreicht die Handler, aber nie den HTTP-Eingang —
  und genau dort liegt das Era-Routing, das **header-basiert** ist.

  Drei Fallen stehen im Modul-Docstring, weil sie alle drei wie etwas anderes
  aussehen: ohne ASGI-Lifespan endet jede Anfrage in einem `RuntimeError`, der
  nicht nach «Lifespan fehlt» aussieht; gegen den Host `test` antwortet das SDK
  mit **421** (kein Testfehler, sondern der aktive Rebinding-Schutz); und mit
  dem Envelope-Schluessel `protocol-version` statt `protocolVersion` faellt die
  Anfrage aus dem modernen Routing und bekommt «Missing session ID» — eine
  Meldung aus der *Legacy*-Haelfte, die ueber die moderne Aera nichts aussagt.

- **Die ausgehandelte Revision beider Aeren steht gemessen**
  (`tests/test_protocol_version.py`): `mode="auto"` landet auf `2026-07-28`,
  `mode="legacy"` auf `2025-11-25`.

- **Frischehinweise auf allen cachebaren Verzeichnissen** (SEP-2549, Spec
  `2026-07-28`): `ttlMs` 300000, `cacheScope` `public`. Das SDK setzt beides von
  sich aus auf «sofort veraltet, nie geteilt» — wer nichts übergibt, verhält
  sich also nicht neutral, sondern lässt jeden Client bei jeder Verbindung neu
  auflisten, für eine Liste, die beim Import feststeht und für jeden Aufrufer
  dieselbe ist.

  `prompts/list`, `resources/list` und `resources/templates/list` blieben
  zuerst ungesetzt, begründet damit, dieser Server registriere weder Prompts
  noch Ressourcen. Das war aus der Registrierung geschlossen statt gemessen:
  `MCPServer` registriert die Handler unbedingt, der Draht antwortet auf alle
  drei mit `200` und einer leeren Liste. Die Fläche gibt es — sie ist bloss
  leer und kann sich nicht füllen, womit das Argument für sie sogar stärker
  gilt. `resources/read` und `prompts/get` bleiben ungehinweist: sie liefern
  Inhalt, kein Verzeichnis.

- **Protokoll-Gate: beide Spec-Aeren gepinnt und geprueft**
  (`tests/test_protocol_version.py`). `mcp` 2.x bedient zwei Aeren ueber
  denselben Server — den `initialize`-Handshake, der bei `2025-11-25`
  deckelt, und den Pro-Request-Envelope, der `2026-07-28` erreicht.
  `LATEST_PROTOCOL_VERSION` ist ein Alias auf die **moderne** Aera; wer nur
  dagegen pinnt, laesst genau die Aera frei wandern, die heutige Clients
  aushandeln. Beide sind jetzt einzeln gepinnt, ein Dependabot-Bump von
  `mcp` kann keine davon still verschieben.

  Der gemessene Teil ist nachgeliefert (siehe unten); der Satz, dieser Server
  baue keine ASGI-App, war eine Annahme und keine Messung. Die
  Konstanten-Zusicherungen bleiben trotzdem: eine gemessene Verbindung sagt,
  welche Revision *heute* ausgehandelt wurde — verschiebt ein SDK-Bump die
  Obergrenze, misst sie stillschweigend die neue. Genau das faengt nur der
  Konstanten-Pin ab.

  Beide READMEs beschreiben die Aeren; ein Test haelt jede Sprache einzeln
  dagegen — im Portfolio sind EN und DE desselben Repos schon dreimal
  auseinandergelaufen, weil nur eine Fassung nachgezogen wurde.


- **`tests/test_retry_policy.py`** — the retry path had no tests of its own.
  The properties that were already correct are pinned alongside the new ones,
  so a later edit cannot lose them quietly. Counter-checks were run against all
  six properties; see the pull request.

**Die Fixtures sind aufgezeichnet, nicht mehr ausgedacht.**


**`scripts/record_fixtures.py`** zeichnet von allen vier Quellen auf — AGVCH,
CKAN (`opendata.swiss`), HSSO und PXWeb — und schreibt `tests/fixtures/*` samt
`PROVENANCE.md` mit Quelle, **Aufzeichnungsdatum**, Auswahlregel und SHA-256 je
Datei. Ohne Datum ist «aufgezeichnet» nach zwei Jahren von «ausgedacht» nicht
mehr zu unterscheiden.

Das Skript sendet denselben **User-Agent** wie der Server: `opendata.swiss`
antwortet auf den Default von httpx/curl mit HTTP 403, und ohne ihn zeichnete
das Skript eine Fehlerseite auf und merkte es nicht.

**Was der Wechsel aufgedeckt hat — drei Befunde an den Fixtures:**

1. **Ein Snapshot ist ein Zeitpunkt, die alte Fixture war zwei.** Sie fuehrte
   BFS 133 (Horgen, vor der Fusion) **und** 295 (danach) in einer Datei — einen
   Bestand, den die Quelle nie liefert. Der Server ruft den Snapshot zweimal ab,
   zum `from_date` und zum `to_date`; jetzt gibt es zwei datierte Dateien, und
   der Fake im Test entscheidet anhand des Datums in der URL.

2. **Die Korrespondenz-Fixture beantwortete eine Anfrage, die der Server nie
   stellt.** `resolve_historical_commune` ruft
   `includeUnmodified=true&includeTerritoryExchange=false` ueber den ganzen
   Zeitraum ab. Wer mit anderen Parametern aufzeichnet, legt dem Mock eine
   Antwort in den Mund, die niemand anfordert — und der Test prueft einen Pfad,
   den es nicht gibt. Aufgezeichnet wird jetzt mit den Parametern des Servers.

3. **Falsche Codes und gekuerzte Titel.** Bezirk Horgen stand als BFS 201 statt
   106, Horgen als HistoricalCode 13300 statt 16080, und der HSSO-Titel lautete
   «Wohnbevölkerung nach Kantonen» statt «… (absolute Zahlen)».

**Eine Eigenschaft der Quelle ist jetzt Vorbedingung statt Kommentar.** Der
Disambiguierungs-Test lebt davon, dass ein `HistoricalCode` auf zwei Ebenen in
zwei Kantonen vorkommt — `10078` ist «Bezirk Horgen» (Level 2, ZH) **und**
«Vionnaz» (Level 3, VS). Gemessen am 2026-08-07 gibt es **11** solcher Paare;
die Kollision ist also echt und kein Fixture-Artefakt. Das Aufzeichnungsskript
bricht ab, wenn die Auswahl kein solches Paar mehr enthaelt, und der Test
assertiert es als Vorbedingung — sonst bestuende er leer.

Erwartungen werden durchgehend **aus der Fixture abgeleitet** statt
hingeschrieben.

**Kein Befund am Produktivcode.** Anders als in `zh-education-mcp`,
`bag-health-mcp` und `register-mcp` hat das Aufzeichnen hier nichts Kaputtes
freigelegt — die Fehlschlaege lagen samt und sonders an meiner Auswahlregel,
nicht am Server. Das gehoert genauso berichtet wie ein Fund.

**Am Rande, nicht behoben:** `TestLiveAPI::test_live_population_zurich` ist in
einem von drei Laeufen gefallen und in den anderen beiden durchgelaufen — ein
fluechtiger Fehlschlag gegen die echte API, kein reihenfolgeabhaengiger. Er ist
nicht Gegenstand dieses PRs und steht hier, damit er nicht als neu gilt.

Der Rahmen dazu steht im Skill [`mcp-data-fidelity`](https://github.com/malkreide/mcp-data-fidelity-skill)
unter Regel 5 und im Katalog-Check `OPS-009`.

### Changed


- **Retry policy against the upstream: spread, obedient and time-bounded
  (`ARCH-014`).** A portfolio run of the audit catalogue on 2026-08-07 read
  `_retrying_http` by hand. **What** it retries was already right — 5xx, 429
  and network errors; other 4xx surfaced immediately. Three properties were
  missing, and all three are consequences of one line: `wait_exponential`.

  | Property | Before | Now |
  |---|---|---|
  | Jitter | none — `wait_exponential` is deterministic | spread into `[0.5x, 1.5x]` |
  | `Retry-After` | not read | read (both RFC 9110 forms), and it beats our curve |
  | Wall-clock budget | none | `RETRY_TOTAL_BUDGET = 25.0` on `asyncio.timeout` |

  **`wait_exponential` is a retry storm by construction.** Every client that
  hits the same outage waits the identical 0.5s / 1s / 2s and comes back in
  lockstep; the load returns as a wave exactly when the source recovers. The
  waits now go through `_retry_wait`, a tenacity `wait` callable that jitters,
  honours `Retry-After` on 429/503, and applies the cap **after** the jitter —
  the other order caps 4s and then multiplies by up to 1.5, which is 6s.

  **`HTTP_TIMEOUT` was never a budget, and `stop_after_delay` would not be one
  either.** httpx bounds each *operation* and its read timeout restarts with
  every chunk, so a slowly trickling response outlives any ceiling without a
  single read expiring. Tenacity's `stop_after_delay` declines to start a *new*
  attempt past the delay but cannot cut one already running — and a single slow
  attempt is exactly this failure. The bound is `asyncio.timeout` around the
  whole ladder, set below the MCP SDK's 30s default so the server stops working
  before the caller stops listening. Configurable via
  `MCP_RETRY_TOTAL_BUDGET`, like the other three retry knobs.

  `_retry_wait` reads the module globals at call time on purpose: three
  existing tests lower `RETRY_WAIT_INITIAL` with `monkeypatch.setattr`, and a
  value bound at import would ignore them and put real sleeps back into the
  suite. A test pins that.

### Fixed


- **Eine Zeitüberschreitung heisst jetzt Zeitüberschreitung, nicht «Interner
  Fehler».** Live-Lauf vom 21.9.2026: `bfs_population` brauchte für eine kalte
  STAT-TAB-Abfrage länger als `RETRY_TOTAL_BUDGET` (25 s) und meldete «Interner
  Fehler beim Abruf der Bevölkerungsdaten». Die Quelle war nicht kaputt: Dieselbe
  Abfrage dauerte am 23.9. kalt 21,3 s, warm 0,9 s, Wert unverändert (1'620'020).
  Für das Modell klang die Meldung nach einem Defekt dieses Servers, und sie gab
  ihm keinen Grund, es erneut zu versuchen — das, was hier meist hilft.

  13 Tools fangen den Budget-`TimeoutError` und `httpx.TimeoutException` nun
  eigens ab und nennen die Quelle (STAT-TAB, AGVCH, opendata.swiss) samt Budget.
  Die Cache-Erklärung steht nur bei STAT-TAB, wo sie gemessen ist.
  `search_historical_series` fehlt mit Absicht: Sein Index schluckt jeden
  Kapitelfehler vorher und meldet schon «HSSO-Katalog aktuell nicht erreichbar».

  **Was bewusst nicht geändert wurde:** `HTTP_TIMEOUT` pro Versuch senken, damit
  ein zweiter Versuch ins Budget passt. Gemessen wärmt ein abgebrochener Aufruf
  den Cache nicht verlässlich: nach 5 s abgebrochen, brauchte der nächste 26,4 s;
  nach 15 s abgebrochen und 15 s später wiederholt, 1,0 s. Ein kurzer Timeout
  hätte einen langsamen Erfolg in einen sicheren Fehlschlag verwandelt. Die
  Messung steht als Kommentar bei `HTTP_TIMEOUT`.

## [0.7.2] - 2026-08-03

### Fixed

- **The package became uninstallable: every file of every version was deleted
  from PyPI.** `pip install swiss-statistics-mcp` resolved to nothing — the
  project page stayed up, but its file index was empty for 0.1.0, 0.2.0, 0.2.3,
  0.6.0, 0.7.0 and 0.7.1 alike.

  PyPI permanently retires a deleted filename. Re-uploading 0.7.1, even
  byte-identical, is answered with `400 This filename was previously used by a
  file that has since been deleted`. Those six versions cannot come back, by
  anyone, ever — so the only route to an installable package is a version number
  that has never been used.

  0.7.2 is that number. It is **built from the same source as 0.7.1** and carries
  no functional change: same tools, same dependency ranges, same behaviour. Only
  the version differs. Anyone pinned to `==0.7.1` (or to any earlier version)
  must move to `==0.7.2`; a range such as `>=0.7.0` resolves on its own.

### Changed

- **Two workflows raced to publish the same release, and only one of them was
  the one PyPI trusts.** `release.yml` (tag push) and `publish.yml`
  (`release: published`) both ran a `pypi-publish` job against the `pypi`
  environment, but the PyPI Trusted Publisher names exactly one workflow file.
  `publish.yml` matched and uploaded; `release.yml` failed every release with
  `invalid-publisher`, which is why v0.6.0, v0.7.0 and v0.7.1 all show a red
  Release run despite the package reaching PyPI.

  The duplication also hid a dead path: `release.yml` creates the GitHub Release
  with the `GITHUB_TOKEN`, and releases created that way do not trigger further
  workflow runs. A tag push — the documented way to cut a release — would
  therefore never have started `publish.yml`, and nothing would have been
  published. The releases so far only worked because they were created by hand
  in the web UI.

  `publish.yml` is removed and its MCP Registry job folded into `release.yml`,
  which is now the single publish path: build → PyPI → GitHub Release → MCP
  Registry, all from the tag push. `RELEASING.md` gains a claim-by-claim
  troubleshooting table for `invalid-publisher`.

  Requires a one-time change on PyPI: the Trusted Publisher's workflow name must
  be `release.yml` (it was `publish.yml`).

## [0.7.1] - 2026-08-02

### Fixed

- **`tenacity` carried no upper bound, and the index already serves a major past
  the floor.** The declared range was `tenacity>=8.0.0`; PyPI has been serving
  `9.1.4`. The artefact does not change — the resolver's answer to the next
  fresh install does, and that is exactly how `swiss-energy-mcp` 0.3.3 became
  uninstallable when `mcp` 2.0.0 removed the module it imported.

  Now `tenacity>=8.0.0,<10`. The bound is measured rather than guessed: this package
  installs and imports against `tenacity 9.1.4` today, so the cap admits what
  demonstrably works and stops only the next, unknown major.

A dependency range only reaches users through a new release, hence the
version bump. No code changed.

## [0.7.0] - 2026-07-31

### Changed

- **Migrated to the `mcp` Python SDK 2.x.** `mcp[cli]` moves from `>=1.28.1,<2`
  to `>=2.0.0,<3`, `FastMCP` → `MCPServer` (`mcp.server.mcpserver`). The lower
  bound is hard: 2.0.0 removed `mcp.server.fastmcp` without a compatibility
  shim, so this code no longer runs on 1.x, and an open range would let a
  resolver pick a version that fails at import.

  This landed in `20a6d41` without a changelog entry, which is why the section
  below still described the opposite fix. Recorded here so the release notes
  match what actually ships.

### Fixed

- **The published 0.6.0 dies on a fresh install.** It imports
  `mcp.server.fastmcp`, which `mcp` 2.0.0 removed on 2026-07-28. With its
  declared range open at the top, every new `pip install swiss-statistics-mcp`
  resolved to 2.0.0 and failed with `ModuleNotFoundError` before the server
  could start. The migration above fixes it — but the fix sat on `main` under
  the *same version number* PyPI was already serving, so nothing could be
  published and every fresh install kept breaking. Hence this bump.

  Verified: `main` installed into a clean venv resolves `mcp` 2.0.0, imports
  and starts.

### Superseded

- An earlier commit (`9b7d7a0`) announced *capping* `mcp` at `<2` as the fix.
  That was correct when written and is no longer what the code does — the
  migration replaced it. Noted rather than deleted: the cap reached nobody, and
  a changelog that quietly rewrites its own history is worth less than one that
  shows the correction.

## [0.6.0] - 2026-07-25

### Changed (BREAKING)
- **Consolidated `bfs_list_themes` + `bfs_list_tables_by_theme` into a single
  `bfs_browse_catalog(theme_code=None, lang="de", limit=20)`** → `BrowseCatalogResult`.
  This brings the server back to **15 tools** (from 16), under the portfolio's
  15-tool guideline.
    - Omit `theme_code` → **themes mode**: all 21 statistical themes with codes
      and per-theme dataset counts (`mode="themes"`, `themes`, `total_datasets`).
    - Provide `theme_code` → **tables mode**: the datasets in that theme
      (`mode="tables"`, `tables`, `theme_name`, `total_in_theme`, `returned`),
      with the same bounded parallel metadata fan-out as before.
  - **Migration:** `bfs_list_themes(lang=..)` → `bfs_browse_catalog(lang=..)`;
    `bfs_list_tables_by_theme(theme_code=.., lang=.., limit=..)` →
    `bfs_browse_catalog(theme_code=.., lang=.., limit=..)`. The result envelope
    is a superset of the two old models, keyed by `mode`.
  - Removed models `ListThemesResult` and `ListTablesByThemeResult` (replaced by
    `BrowseCatalogResult`) and `ListTablesByThemeInput` (replaced by
    `BrowseCatalogInput`). Alpha (0.x) allows breaking tool changes between minor
    versions.
- Internal hints, the server workflow instructions, README (EN + DE), and
  EXAMPLES updated to reference `bfs_browse_catalog`.

## [0.5.0] - 2026-07-25

### Added
- **`bfs_price_index(index, since_year=None)`** → `PriceIndexResult` — Swiss
  price indices that are **not** carried by STAT-TAB, sourced via
  opendata.swiss (CKAN) metadata + the BFS DAM asset API:
    - `baupreisindex`: the construction price index, returned as the parsed
      national semi-annual series (Schweiz, Baugewerbe Total) with its base
      period. The XLSX asset is selected from CKAN metadata by verifying the
      response `content-type` (PDFs skipped) and parsed with `openpyxl`.
    - `impi`: the residential property price index — BFS publishes it only as
      PDF/HTML, so the tool returns the official `source_links` plus an explicit
      limitation instead of parsed values.
- Results carry the `source` + `provenance` envelope and are cached for 24h
  (`MCP_PRICE_INDEX_TTL`). New dependency: `openpyxl>=3.1.0`.
- Reusable UA-aware HTTP helpers `_get_json_ua` / `_get_bytes_ua` that always
  send a custom `swiss-statistics-mcp/<version>` User-Agent.
- README (EN + DE): new **Price-index sources** table, a data-source row for the
  DAM/CKAN channel, an example query, and Known-Limitations entries.

### Known findings
- **CKAN 403-without-User-Agent:** `ckan.opendata.swiss` rejects default
  User-Agents with HTTP 403. Every CKAN/DAM call sends a custom User-Agent; a
  regression test asserts the header is present.
- **IMPI is not machine-readable.** The IMPI dataset on opendata.swiss exposes
  only PDF/HTML resources (no XLSX/CSV), and there is no STAT-TAB cube for it —
  so `index="impi"` is source-links-only by necessity, not choice.
- **DAM assets mix formats and change ids.** A single dataset carries PDF and
  XLSX assets under opaque numeric ids that change on republish; the tool
  resolves the XLSX live from CKAN metadata and validates it by content-type
  rather than hard-coding an asset id.
- **Tool count is now 16** (over the 15 guideline). The two catalog-navigation
  tools (`bfs_list_themes` + `bfs_list_tables_by_theme`) are the natural
  consolidation candidate if the surface needs to shrink.

## [0.4.0] - 2026-07-25

### Added
- **Construction & real-estate tools** (STAT-TAB theme 09, Bau- und Wohnungswesen):
    - `bfs_construction_activity(municipality_bfs, since_year=2015)` →
      `ConstructionActivityResult` — yearly new buildings
      (`px-x-0904030000_106`) and new dwellings broken down by number of rooms
      (`px-x-0904030000_105`) for a commune. Cross-validation hint points to
      `swiss-housing-mcp` for register states / the construction pipeline
      (deliberate redundancy).
    - `bfs_construction_investment(level, code, since_year=2015)` →
      `ConstructionInvestmentResult` — building investment and Arbeitsvorrat
      (the monetary leading indicator) from `px-x-0904010000_205`, by
      grossregion / kanton / gemeinde.
- Both results carry the `source` + `provenance` envelope (`live_api`) matching
  the reference layer. `bfs_construction_investment` reports its `unit`
  (`1000 CHF`).
- Reusable json-stat2 helpers `_iter_jsonstat2` / `_jsonstat2_label` that
  preserve value *codes* (not just labels) for robust code-based filtering.
- README (EN + DE): new **Construction sources** cube-ID table, construction
  example queries, and an **On the horizon** note for the planned `price_index`
  tool (IMPI / Baupreisindex via the DAM asset API).

### Known findings
- **PxWeb Gemeinde codes are not consistent across cubes.** In
  `px-x-0904030000_106`/`_107` the value code IS the zero-padded BFS number
  (`0261`); in `px-x-0904030000_105` it is an opaque sequential id (`160`) and
  the BFS number appears only in the label (`......0261 Zürich`). The geo
  resolver matches the label-embedded BFS number against each cube's own live
  dimension values — matching on the value code would silently pick the wrong
  commune.
- **The Gemeinde-level building series was restructured at 2012/2013.** The
  cubes named in the original scope (`px-x-0904030000_101`/`_104`) end in 2012;
  the current series (`_105`/`_106`/`_107`, 2013–) has a
  `Grossregion (<<) / Kanton (-) / Gemeinde (......)` dimension. Since the
  default `since_year` is 2015, the tools query the current cubes and accept
  `since_year >= 2013`.
- **IMPI / Baupreisindex are not in STAT-TAB** — they are DAM assets
  (`dam-api.bfs.admin.ch`) discovered via opendata.swiss (CKAN), which returns
  **HTTP 403** to default User-Agents and mixes PDF/XLSX asset formats. Deferred
  to a follow-up release (`price_index`) as the most fragile part of the surface.

## [0.3.0] - 2026-07-19

### Added
- **Reference layer** — four new tools that make the official BFS commune
  number the portfolio-wide join key:
    - `lookup_commune(name_or_bfs_number, valid_at_date)` → `LookupCommuneResult`
    - `resolve_historical_commune(bfs_number, from_date, to_date)` →
      `ResolveHistoricalCommuneResult` — maps a historical BFS number onto
      today's number(s) with the mutation path, for re-keying old statistics
      across fusions.
    - `list_communes(canton, valid_at_date)` → `ListCommunesResult`
    - `search_historical_series(topic, period)` → `SearchHistoricalSeriesResult`
- Two new upstream sources:
    - **BFS AGVCH commune register** via its REST service
      (`snapshot` / `correspondances` / `mutations`) — Architecture A
      (live-API-only) with a 24 h cache; reuses the shared retry policy.
    - **Historical Statistics of Switzerland (HSSO)** — Architecture C
      (dump-only); `search_historical_series` returns the stable XLSX URL.
- Reference-layer responses carry `source` + `provenance` (`live_api` |
  `cached`); HSSO responses additionally carry `licence_note` with the
  mandatory CC BY-NC-SA 3.0 NonCommercial notice.
- README **Join Keys** section documenting BFS commune number, EGID and
  canton abbreviation as portfolio-wide keys, plus an Architecture decision
  note and the fusion re-keying anchor query.

### Known findings
- The live AGVCH `snapshot` CSV header uses `Inscription,Radiation,Rec_Type_fr`,
  **not** the `Einschreibung,Streichung` names printed in `rest_api_de.pdf` —
  parse against the live header, not the doc.
- `HistoricalCode` is **not globally unique** across levels in a snapshot
  (e.g. `10078` is both ZH's *Bezirk Horgen* and VS's commune *Vionnaz*), so a
  commune's `Parent` link is disambiguated by tier when deriving its canton. A
  naive dict keyed on `HistoricalCode` silently mis-attributes cantons.
- HSSO exposes no per-table period filter; `search_historical_series`'s
  `period` argument is an informational hint only.

## [0.2.0] - 2026-05-20

### Changed (BREAKING)
- All 9 tools now return typed Pydantic models instead of JSON strings.
  FastMCP serializes these as structured content, so clients can read
  fields directly and follow-up calls can be typed against the output
  schema. Client code that previously called `json.loads(result)` should
  now access `result.field` (or `result.model_dump()` for a dict view).
  Affected tools and their result types:
    - `bfs_list_themes` → `ListThemesResult`
    - `bfs_list_tables_by_theme` → `ListTablesByThemeResult`
    - `bfs_search_tables` → `SearchTablesResult`
    - `bfs_get_table_metadata` → `TableMetadataResult`
    - `bfs_get_data` → `DataTableResult`
    - `bfs_education_stats` → `DataTableResult`
    - `bfs_population` → `DataTableResult`
    - `bfs_compare_cantons` → `DataTableResult`
    - `bfs_featured_datasets` → `FeaturedDatasetsResult`
  Addresses audit finding ARCH-005.

### Added
- Machine-readable truncation signal on data-returning tools:
  `truncated: bool`, `rows_total: int`, `rows_returned: int` are now
  first-class fields instead of being buried in a German `warning` prose
  string. The German message survives as the `note` field for human
  display. Addresses audit finding ARCH-009.
- Explicit error discrimination: every result type carries optional
  top-level `error: str | None` and `hint: str | None` fields. Clients
  check `result.error is None` to know the call succeeded; the data
  fields are None on error.

### Removed
- `_format_error()` helper — replaced by per-result-type error
  construction. The unified shape lives in each result class now.

### Security
- `table_id` input fields now enforce the BFS-canonical regex
  `^px-[a-z]-\d{8,12}_\d{1,4}$` instead of only a `min_length=5` check.
  Defense-in-depth: malformed identifiers are rejected at the Pydantic
  boundary before any URL interpolation, cache lookup, or log statement.
  Addresses audit finding SEC-008.
- CI now runs `bandit -r src/ -ll` (static security scan) and
  `pip-audit` (dependency CVE scan) as a dedicated `security` job
  on every push and PR. Addresses audit finding OPS-001.

### Documentation
- New README "Maturity" section (DE + EN) flags Alpha status and
  recommends pinning cloud deployments to git tags rather than `main`.
  Addresses audit finding OPS-003.

### Added
- Retry on transient BFS-API errors (`5xx`, `429`, network failures): up to
  3 attempts with exponential backoff (0.5s → 4s). 4xx errors surface
  immediately. Tunable via `MCP_RETRY_MAX_ATTEMPTS`, `MCP_RETRY_WAIT_INITIAL`,
  `MCP_RETRY_WAIT_MAX` env vars. New dependency: `tenacity>=8.0.0`.
  Addresses audit findings SEC-018, SCALE-002.
- In-memory metadata cache per `(table_id, lang)` with 1h TTL. Used by
  `bfs_get_table_metadata`, `bfs_list_tables_by_theme`, and
  `bfs_compare_cantons` — repeat queries return instantly. Addresses
  audit finding SCALE-003.
- `bfs_list_tables_by_theme` now fans out metadata fetches in parallel
  bounded by `FANOUT_CONCURRENCY = 5`. For `limit=20` this cuts wall-clock
  from ~20s sequential to ~4s while staying friendly to the upstream API.
  Addresses audit finding SCALE-004.

### Added
- Structured JSON logging on stderr: one `tool_start` and one `tool_end` event
  per tool call, with `rid` correlation id, `params_keys`, `status`,
  `duration_ms`, and `error_type` on failure. Level configurable via
  `MCP_LOG_LEVEL` (default `INFO`). Addresses audit findings OBS-001,
  OBS-002, OBS-003, SEC-014.

### Security
- Streamable-HTTP transport now binds to `127.0.0.1` by default instead of all
  interfaces. Set `MCP_HOST=0.0.0.0` or pass `--host 0.0.0.0` to expose on a
  container port; README documents the access-control requirements for cloud
  deployments. Addresses audit finding SDK-004.
- Tool error responses no longer interpolate raw exception messages. Generic
  catch-all blocks now log the full traceback server-side via
  `_LOGGER.exception()` and return a sanitized German error message with a
  remediation hint to the client. Previously the client received
  `f"Fehler: {type(e).__name__}: {e}"`, which could leak internal file paths,
  library versions, upstream payload excerpts, and request fragments.
  Addresses audit finding SEC-022.

### Changed
- The two silent fallback loops in catalog and table-list construction
  (server.py:256, 691) now emit `_LOGGER.warning(..., exc_info=True)` so
  BFS metadata-schema changes surface in logs instead of being masked.
  Addresses audit finding OBS-004.

### Fixed
- HTTP entrypoint passed `port=` to `mcp.run()`, which raises `TypeError` in
  current MCP SDK. Port is now set via `mcp.settings.port` before `run()`.

## [0.1.0] - 2026-03-29

### Added
- Initial release with 9 MCP tools for BFS STAT-TAB PxWeb API access
- Full catalog of 682 datasets across 21 themes
- Convenience tools: `bfs_education_stats`, `bfs_population`, `bfs_compare_cantons`
- Catalog search with TTL-based caching (1h)
- JSON-STAT2 response parsing with human-readable table output
- Dual transport: stdio (Claude Desktop) and Streamable HTTP (cloud)
- 39 unit/integration tests + 4 live smoke tests
- Bilingual documentation (English/German)
- GitHub Actions CI (Python 3.11, 3.12, 3.13)
