# Roberto Martins – Home Assistant Projects

Zweisprachige, statische Projektwebsite für GitHub Pages, mit einer Übersicht von elf kuratierten Home-Assistant-Projekten. Quelle der Inhalte: die öffentlichen GitHub-Repositories unter bertel2020. Die Abbildungen sind die bereits veröffentlichten Original-Screenshots der Projekte (keine nachgebildeten Bedienoberflächen).

[Website](https://bertel2020.github.io/) · [Insights](https://bertel2020.github.io/insights.html) · [News](https://bertel2020.github.io/news.html) · [RSS DE](https://bertel2020.github.io/rss.xml) · [RSS EN](https://bertel2020.github.io/en/rss.xml)

## Lokal prüfen

Python 3.12 genügt. Die folgenden Schritte verwenden die mitgelieferten Daten.

```bash
python3 scripts/build.py
python3 -m unittest discover -s tests
python3 scripts/promotion.py
python3 -m http.server 8000 --directory dist
```

[Lokale Vorschau](http://localhost:8000/). Für den Abruf der App-Konfigurationen einmalig `python3 -m pip install PyYAML==6.0.2` ausführen. Für neue Messungen zuerst `python3 scripts/refresh.py` und `python3 scripts/collect_insights.py` ausführen. Beide verändern lokale Daten.

## Betrieb und Redaktion

Der Workflow in `.github/workflows/pages.yml` läuft bei Push auf main, manuell und täglich um 06:17 UTC. GitHub Pages verwendet GitHub Actions als Quelle. Der Build lädt die Daten aus dem Branch `insights-data`, aktualisiert sie, testet die Seiten und speichert den neuen Stand dort. Bei Fehlern einzelner Quellen können die Projektseiten den letzten bekannten Stand zeigen. Im Dashboard bleiben fehlende Tageswerte offen. Für die zwei erfassten Videos ist das Actions-Secret `YOUTUBE_API_KEY` optional. [Messverfahren und Einrichtung](INSIGHTS-UPDATE.md).

- `data/projects.json` enthält den zweisprachigen Katalog, die freigegebenen Screenshots und Medienlinks.
- `data/insights-config.json` ordnet Repositories den HA-Datenquellen und Videos zu.
- `data/news.json` enthält redaktionelle Meldungen. Pro Meldung eine dauerhafte eindeutige ID, einen UTC-Zeitpunkt mit Z, einen sprachrelativen Zielpfad und je ein Paar aus Titel und Text für de und en eintragen. Der Build veröffentlicht alle Einträge sofort.
- `scripts/news.py` kombiniert Meldungen mit stabilen GitHub-Releases. Pro Sprache erscheinen die neuesten 50 Einträge im RSS-Feed. Die News-Seite zeigt das Archiv. Ohne Archiv verwendet der lokale Build den Snapshot.
- `scripts/release_summaries.py` übernimmt zusammengehörige deutsche und englische Einträge aus den Changelogs am GitHub-Release-Tag. Mindestens eine Fassung muss auch in den GitHub-Versionshinweisen stehen. Bei älteren Audi-Connect-Releases mit Commit-Listen prüft das Skript den Vergleichslink zum Release-Tag und verlangt die vollständige englische Themenüberschrift in einem verlinkten Commit-Titel. Die Auszüge stehen im Release-Archiv im Branch `insights-data`. Redaktionelle Texte in `data/release-notes.json` haben Vorrang. Fehlt ein passendes Paar, bleibt der Release-Link sichtbar und der nächste Lauf prüft die Quellen erneut.
- `scripts/check_release.py` enthält die gemeinsamen Regeln für die Website und die lokalen Kopien unter `.github/check_release.py` in den Projekt-Repositories. Der Workflow `check-release.yml` prüft Änderungen an Version und Changelogs sowie manuelle Starts. Automatische Releases prüfen zusätzlich die fertigen GitHub-Notizen vor dem Veröffentlichen. Bei manuellen Releases den Check vorab ausführen.
- Für die Zeitarchiv-App liest der Build den ersten Eintrag aus „Das Wichtigste“ und „Highlights“ für die veröffentlichte Version in `zeitarchiv/config.yaml`. Die Datumsangaben müssen übereinstimmen. Neue Meldungen stehen in `data/zeitarchiv-news.json` im Branch `insights-data`. Redaktionelle Meldungen aus `data/news.json` haben Vorrang.
- `scripts/refresh.py` prüft die Home-Assistant-Mindestversionen in `hacs.json` und die Prozessorarchitekturen in den App-Dateien `config.yaml`. Bei einem Fehler bleiben die zuletzt bestätigten Angaben und ihr UTC-Prüfdatum in `data/snapshot.json` erhalten.
- `scripts/promotion.py` erzeugt pro Sprache zehn Textentwürfe und README-Links für jedes Repository. Das Actions-Artefakt **promotion** steht 14 Tage zum Prüfen und Kopieren bereit. Der Ordner liegt außerhalb von `dist`. Es erfolgt kein automatischer Versand und keine Änderung anderer Repositories.
- `dist/` enthält das lokale Build-Ergebnis. `SITE_URL` steuert kanonische URLs, Sitemap und Feed-Links. Im Workflow liefert GitHub Pages die Basis-URL.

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
