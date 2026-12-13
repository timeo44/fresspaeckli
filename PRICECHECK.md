# Wöchentlicher Preischeck

Die Migros blockiert Abfragen ohne Browser (HTTP 403). Darum läuft der Check in einem echten Chrome-Tab.

1. Repo holen: `git clone https://github.com/timeo44/fresspaeckli.git` (oder `git pull`).
2. In Chrome `https://www.migros.ch/de` öffnen.
3. Den ganzen Inhalt von `tools/pricecheck.js` im Tab ausführen. Er startet alle Suchen im Hintergrund (~7 Min.).
4. `window.__scrapeState` abfragen, bis `running: false`.
5. `window.__scrapeShow("prices")` ausführen. Die Seite zeigt dann `{id: preis}` als JSON. Den Text auslesen und als `prices.json` speichern.
6. `python3 tools/apply.py prices prices.json` – aktualisiert `data/products.json`, baut `index.html` neu und listet Änderungen und nicht gefundene Produkte.
7. Falls ein Produkt mehrere Wochen nicht gefunden wird: aus `data/products.json` entfernen (vermutlich nicht mehr im Sortiment).
8. Committen und pushen: GitHub Pages aktualisiert sich automatisch.

Neue Produkte: In Chrome `tools/scrape.js` ausführen, `window.__scrapeStart(["suchbegriff"], 6)`, dann `__scrapeShow()`,
Ergebnis speichern und `python3 tools/apply.py add <kategorie> neu.json <id> <id> ...`.
Kategorien: fleisch, salzig, nuss, schoggi, suess, riegel, drinks, energy, essen, pflege.
