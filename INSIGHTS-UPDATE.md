# Project Insights – Update zur bestehenden Website

Basierend auf dem öffentlichen Hauptbranch von `bertel2020/bertel2020.github.io`, Commit `ae43e223e6ac01aad613f8c969375b60c732ea0d` (27.12.2026). Die bisherigen Projekte, Screenshots und Texte bleiben erhalten.

## Installation des Updates
1. Das Update-ZIP direkt in die Wurzel des lokalen Website-Repositories entpacken. Es enthält nur neue und geänderte Dateien, einschließlich der versteckten `.github`-Ordner. Existierende gleichnamige Dateien vergleichen, falls sie seit dem angegebenen Commit verändert wurden; anderenfalls ersetzen.
2. Die Änderung mit Git überprüfen:
   ```bash
   git status
   git diff
   ```
3. In das vorhandene Repository pushen:
   ```bash
   git add .github/workflows/pages.yml assets/style.css assets/insights.js scripts/build.py scripts/insights.py scripts/collect_insights.py data/insights-config.json data/insights-history.json INSIGHTS-UPDATE.md dist
   git commit -m "Add public project insights and daily metrics history"
   git push origin main
   ```
4. GitHub Actions → **Build and publish project website**: Push-Workflow prüfen oder manuell starten. Der bestehende GitHub-Pages-Setup bleibt unverändert. Die Aktion benötigt für die Kennzahlen-Historie Schreibrecht auf den dedizierten Branch `insights-data`. Die Workflow-Datei beantragt dieses ausschließlich für den Build-Job. Falls eine Repository-/Organisationsrichtlinie es verbietet, muss ein zuständiger Administrator die Freigabe prüfen. Die bestehende Website wird bei einem fehlgeschlagenen Deploy nicht absichtlich gelöscht.
5. Nach erfolgreichem Deploy: https://bertel2020.github.io/insights.html und https://bertel2020.github.io/en/insights.html .

## Funktionen
- Tägliche Messung aller aktuell 12 Repositories (11 Projekte). Ein Snapshot pro UTC-Kalendertag; erneuter Run desselben Tages aktualisiert nur diesen Tag.
- GitHub-Stars und Forks; kumulierte Downloads aller noch verfügbaren öffentlichen Release-Dateien einschließlich Pre-Releases sowie Downloads des zuletzt publizierten stabilen Releases.
- Offizielle Home Assistant Analytics über die öffentlich zugänglichen Datensätze custom_integrations.json und addons.json. Integrationseinträge beziehen sich auf Domain-Totals; bei gleichen Domains können andere Projekte enthalten sein (besonders Kostal und EDL21). App-ID-Mapping für die kanonische Repository-URL; alternative URL-Varianten werden nicht addiert.
- Zeitarchiv: App und Integration getrennt. GitHub-Container-Downloads sind nicht Teil der Release-Dateizähler.
- Zeitraum- und Projektfilter, Diagramm, sichtbare Datentabelle, Ranking, CSV/JSON-Export.
- 1-/7-/30-Tage-Downloaddifferenzen und 7-/30-Tage-Stardifferenzen nur bei vorhandener Messung am Vergleichstag. Bei entfernten oder ersetzten Assets wird kein Downloadzuwachs berechnet.
- Optionale YouTube Views & Likes für T-Flow und Alles Automatisch. Keine geschätzten Werte. Automatische Suche nach neuen Medienberichten ist nicht Bestandteil dieses Updates.

## YouTube (optional)
Einen YouTube Data API v3 Schlüssel im eigenen Google-Cloud-Projekt erstellen/aktivieren. In GitHub unter Settings → Secrets and variables → Actions ein Repository-Secret **YOUTUBE_API_KEY** anlegen. Den Schlüssel auf die YouTube Data API beschränken, nicht in Dateien oder öffentlichen Variablen speichern. Beim nächsten Build werden die beiden Video-IDs über die offizielle API abgefragt. Für GitHub und HA Analytics ist kein zusätzlicher Schlüssel erforderlich.
Ohne YouTube-Schlüssel bleiben diese Kennzahlen offen. Die Veröffentlichung dauert daher nicht länger und funktioniert auch ohne YouTube.

## Dauerhafte Historie
Der bestehende Pages-Workflow sammelt Daten auf Push, manuellem Start und einmal täglich. Er legt beim ersten erfolgreichen Lauf den Branch `insights-data` an und schreibt nur `data/insights-history.json` in den Historien-Branch. Es werden keine automatischen Historien-Commits in main vorgenommen. Bestehende Historie wird beim nächsten Lauf zuerst geladen. Nicht den Branch löschen, sonst geht die automatisch gesammelte Historie verloren. Die mitgelieferte Datei in main ist der initiale Snapshot, nicht zwingend der jeweils aktuelle Datenstand.

Öffentlich: `insights-history.csv` (pro Repository und Tag) und `insights-history.json` (inklusive YouTube, ohne interne Asset-ID-Liste). Es werden keine persönlichen oder privaten GitHub-Traffic-Daten in die Website eingebaut.

## Lokale Vorschau
Nach Einspielen ins vorhandene Repo: `dist/insights.html` öffnen. Alternativ:
```bash
python3 scripts/collect_insights.py  # optional, echte öffentliche Daten abrufen
python3 scripts/build.py
python3 -m http.server 8000 --directory dist
```
Dann http://localhost:8000/insights.html .

Erster realer Snapshot: 27.12.2026. Langzeitkurven und Änderungswerte entstehen erst mit den folgenden täglichen Messungen. Der lokale Test prüft statische Links, Datenlogik und JavaScript; ein tatsächlicher GitHub-Pages-Deploy muss im Repository ausgeführt werden.
