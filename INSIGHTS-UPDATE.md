# Project Insights

Der Pages-Workflow sammelt Messwerte vor dem Build. Der Build-Job benötigt Schreibrecht auf `insights-data`. Die Tests laufen vor dem Speichern der neuen Daten.

## Funktionen
- Tägliche Messung aller aktuell 12 Repositories (11 Projekte). Ein Snapshot pro UTC-Kalendertag; erneuter Run desselben Tages aktualisiert nur diesen Tag.
- GitHub-Stars und Forks; kumulierte Downloads aller noch verfügbaren öffentlichen Release-Dateien einschließlich Pre-Releases sowie Downloads des zuletzt publizierten stabilen Releases.
- Offizielle Home Assistant Analytics über die öffentlich zugänglichen Datensätze custom_integrations.json und addons.json. Integrationseinträge beziehen sich auf Domain-Totals; bei gleichen Domains können andere Projekte enthalten sein (besonders Kostal und EDL21). App-ID-Mapping für die kanonische Repository-URL; alternative URL-Varianten werden nicht addiert.
- Zeitarchiv: App und Integration getrennt. Container-Downloads für Zeitarchiv und Device Proxy werden täglich aus den öffentlichen GitHub-Paketseiten erfasst. Der exakte Zähler steht im HTML-Attribut des Gesamtwerts. Die Summe umfasst amd64 und aarch64 und bleibt bei unvollständiger Messung offen. Release-Downloads werden separat gezählt. Der Versionszähler erfordert dasselbe numerische latest-Tag auf beiden Architekturen. Der Container-Zuwachs summiert die Tageswerte der GitHub-Paketdiagramme für 1, 7 und 30 Kalendertage einschließlich des laufenden UTC-Tags. Bei fehlenden Tageswerten bleibt der betroffene Zeitraum offen.
- Zeitraum- und Projektfilter, Diagramm, sichtbare Datentabelle, Ranking, CSV/JSON-Export.
- 1-/7-/30-Tage-Downloaddifferenzen und 7-/30-Tage-Stardifferenzen nur bei vorhandener Messung am Vergleichstag. Bei entfernten oder ersetzten Assets wird kein Downloadzuwachs berechnet.
- Optionale YouTube Views & Likes für T-Flow und Alles Automatisch. Keine geschätzten Werte. Automatische Suche nach neuen Medienberichten ist nicht Bestandteil dieses Updates.

## YouTube (optional)
Einen YouTube Data API v3 Schlüssel im eigenen Google-Cloud-Projekt erstellen/aktivieren. In GitHub unter Settings → Secrets and variables → Actions ein Repository-Secret **YOUTUBE_API_KEY** anlegen. Den Schlüssel auf die YouTube Data API beschränken, nicht in Dateien oder öffentlichen Variablen speichern. Beim nächsten Build werden die beiden Video-IDs über die offizielle API abgefragt. Für GitHub und HA Analytics ist kein zusätzlicher Schlüssel erforderlich.
Ohne YouTube-Schlüssel bleiben diese Kennzahlen offen. Die Veröffentlichung dauert daher nicht länger und funktioniert auch ohne YouTube.

## Dauerhafte Historie
Der bestehende Pages-Workflow sammelt Daten auf Push, manuellem Start und einmal täglich. Er legt beim ersten erfolgreichen Lauf den Branch `insights-data` an und schreibt `data/insights-history.json`, das Archiv stabiler Releases `data/releases.json` und den letzten Projektstand `data/snapshot.json` in den Historien-Branch. Es werden keine automatischen Historien-Commits in main vorgenommen. Bestehende Historie wird beim nächsten Lauf zuerst geladen. Nicht den Branch löschen, sonst geht die automatisch gesammelte Historie verloren. Die mitgelieferte Datei in main ist der initiale Snapshot, nicht zwingend der jeweils aktuelle Datenstand.

Öffentlich: `insights-history.csv` (pro Repository und Tag) und `insights-history.json` (inklusive YouTube, ohne interne Asset-ID-Liste). Es werden keine persönlichen oder privaten GitHub-Traffic-Daten in die Website eingebaut.

## Lokale Vorschau
`dist/insights.html` öffnen. Alternativ:
```bash
python3 scripts/collect_insights.py  # optional, echte öffentliche Daten abrufen
python3 scripts/build.py
python3 -m http.server 8000 --directory dist
```
Dann http://localhost:8000/insights.html .

Erster realer Snapshot: 27.12.2026. Langzeitkurven und Änderungswerte entstehen erst mit den folgenden täglichen Messungen. Der lokale Test prüft statische Links, Datenlogik und JavaScript; ein tatsächlicher GitHub-Pages-Deploy muss im Repository ausgeführt werden.
