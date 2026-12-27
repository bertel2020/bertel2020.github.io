# Roberto Martins – Home Assistant Projects

Zweisprachige, statische Projektwebsite für GitHub Pages, mit einer Übersicht von elf kuratierten Home-Assistant-Projekten. Quelle der Inhalte: die öffentlichen GitHub-Repositories unter bertel2020. Die Abbildungen sind die bereits veröffentlichten Original-Screenshots der Projekte (keine nachgebildeten Bedienoberflächen).

## Lokal ansehen
Entpacke das ZIP. Öffne `dist/index.html` im Browser. Keine Node-Module, keine API-Schlüssel erforderlich. Alternativ:
```bash
python3 -m http.server 8000 --directory dist
```
Browser: http://localhost:8000

## Veröffentlichen
1. Auf GitHub als bertel2020 ein neues **öffentliches** Repository `bertel2020.github.io` anlegen (falls bereits eines existiert, nicht überschreiben: Inhalte zuerst vergleichen oder ein anderes Repository für eine Projektseite verwenden).
2. Den Inhalt dieses Ordners einschließlich `.github` in den Branch `main` übernehmen. Keine Zugangsdaten speichern.
3. In **Settings → Pages → Build and deployment → Source** die Option **GitHub Actions** wählen. Eventuell erscheint eine Bestätigung für die Umgebung github-pages.
4. Unter **Actions → Build and publish project website** den Workflow manuell starten, wenn er nicht bereits durch den Push ausgelöst wurde.
5. Die von GitHub im Workflow angezeigte Website-URL öffnen. Für das User-Site-Repository lautet die erwartete Adresse https://bertel2020.github.io/.

Der Workflow läuft außerdem täglich um 06:17 UTC (GitHub kann geplante Runs verzögern). Er holt aktuelle GitHub-Metadaten, stabile Releases und die kuratierten Screenshots, baut statische HTML-Seiten und veröffentlicht das Ergebnis. Die Daten werden beim Deployment erzeugt, nicht als zusätzliche Commits in das Repository geschrieben. Ein eingebauter GitHub-Token reicht für die öffentlichen Repository-Daten. Kein Token wird an den Browser ausgeliefert. Ist GitHub nicht erreichbar, wird der mitgelieferte Snapshot verwendet. Bei einzelnen Release-Fehlern wird ein vorhandener Snapshot-Wert beibehalten; Screenshots behalten bei Fehlern ihren vorhandenen Stand. GitHub-Release-Downloads sind **keine** Installationszahlen.

## Inhalte ändern
- `data/projects.json`: Projekte, Texte in DE/EN, Merkmale, Repository-Namen, ausgewählte Original-Screenshots und Medienberichte. Neue Projekte hier ergänzen. Einträge sind bewusst kuratiert: keine automatischen Forks und Experimente.
- `data/snapshot.json`: mitgelieferter öffentlicher GitHub-Datenstand (27.12.2026), wird im Workflow erneuert.
- `assets/style.css`: Design, Layout, mobile Anpassung.
- `scripts/refresh.py`: GitHub-Daten und Screenshots aktualisieren.
- `scripts/build.py`: 24 statische HTML-Seiten, Sitemap, robots.txt und Sprachlinks generieren.
- `dist/`: direkt nutzbares lokales Build-Ergebnis.

```bash
python3 scripts/refresh.py   # optional, braucht Internet
python3 scripts/build.py
```

Wenn eine benutzerdefinierte Domain oder ein Repository-Unterordner genutzt wird, setze die Umgebungsvariable `SITE_URL` beim Build entsprechend; der mitgelieferte Pages-Workflow übernimmt die tatsächliche Pages-Basis-URL. Die Links auf der Website sind relativ, damit auch die lokale Vorschau funktioniert.

## Vor öffentlicher Veröffentlichung
- Prüfen, ob die öffentlich vorgesehenen Screenshots keine persönlichen Daten zeigen.
- Die Website enthält keine Cookies, eingebetteten Videos, Werbe- oder Tracking-Skripte. Externe GitHub-, Video- und My-Home-Assistant-Links werden erst beim Anklicken geöffnet.
- Prüfen, ob ein Impressum oder Datenschutzhinweise für deinen konkreten Betrieb erforderlich sind, und eigene Angaben ergänzen. Es wurden bewusst keine privaten Kontaktdaten erfunden.
- Installationslinks sind vorbereitet, aber die Installation wird nicht ausgelöst oder getestet. Die jeweiligen Projektanleitungen sind maßgeblich; insbesondere bei Zeitarchiv müssen App und Integration installiert werden.
- Die ersten drei Projekte (Housekeeper, Zeitarchiv, Device Proxy) sind redaktionell hervorgehoben. Die Auswahl der restlichen Projekte kann in projects.json einfach angepasst werden.

## Projektübergreifende Verlinkung
Nach erfolgreicher Veröffentlichung in jeder Projekt-README ergänzen:
```md
[Alle meine Home-Assistant-Projekte](https://bertel2020.github.io/)
```
Optional die jeweilige Projektseite verlinken, z. B. `https://bertel2020.github.io/projects/zeitarchiv.html` oder auf Englisch `https://bertel2020.github.io/en/projects/zeitarchiv.html`.
