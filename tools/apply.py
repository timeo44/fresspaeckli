#!/usr/bin/env python3
"""Fresspäckli-Shop: Daten aktualisieren und index.html bauen.

  python3 tools/apply.py build                       # nur index.html aus src/ + data/ bauen
  python3 tools/apply.py prices  <scrape.json>       # Preise der bekannten Produkte aktualisieren
  python3 tools/apply.py add <kategorie> <scrape.json> [ids...]   # neue Produkte hinzufügen

<scrape.json> ist die Ausgabe von tools/scrape.js: [[id, brand, name, size, price, img, query], ...]
"""
import datetime, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "products.json")
CATS = ["fleisch", "salzig", "nuss", "schoggi", "suess", "riegel", "drinks", "energy", "essen", "pflege"]
BRAND_BY_IMG = [("aus-der-region", "Aus der Region"), ("bio-", "Migros Bio"), ("m-budget", "M-Budget"),
                ("m-classic", "M-Classic"), ("kinder", "Kinder"), ("blevita", "Blévita"), ("aha-", "aha!"),
                ("rio-mare", "Rio Mare"), ("mini-babybel", "Mini Babybel")]


def load():
    return json.load(open(DATA, encoding="utf-8"))


def save(d):
    d.sort(key=lambda x: CATS.index(x[1]))
    with open(DATA, "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in d) + "\n]\n")


def build():
    d = load()
    t = open(os.path.join(ROOT, "src", "template.html"), encoding="utf-8").read()
    t = t.replace("/*PRODUCTS*/[]", json.dumps(d, ensure_ascii=False, separators=(",", ":")))
    t = t.replace("/*STAND*/", datetime.date.today().strftime("%d.%m.%Y"))
    open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(t)
    print(f"index.html gebaut: {len(d)} Produkte")
    # Preischeck-Skript: scrape.js + Suchbegriffe aller Produkte
    qs = sorted({f"{p[2]} {p[3]}".replace("Migros Bio ", "Bio ").strip() for p in d})
    js = open(os.path.join(ROOT, "tools", "scrape.js"), encoding="utf-8").read()
    js += "\n// Automatisch erzeugt von tools/apply.py – Suchbegriffe für den Preischeck\n"
    js += f"window.__known = {json.dumps([p[0] for p in d])};\n"
    js += f"window.__scrapeStart({json.dumps(qs, ensure_ascii=False)}, 6);\n"
    open(os.path.join(ROOT, "tools", "pricecheck.js"), "w", encoding="utf-8").write(js)


def fix_brand(brand, name, img):
    if not brand:
        fn = img.split("/")[-1]
        brand = next((b for p, b in BRAND_BY_IMG if fn.startswith(p)), "Migros")
    if name.startswith(brand + " "):
        name = name[len(brand) + 1:]
    return brand, name.replace(" Ohne Zuckerzusatz", "")


def prices(path):
    d, scraped = load(), json.load(open(path, encoding="utf-8"))
    if isinstance(scraped, dict):  # kompaktes Format {id: preis}
        scraped = [[k, "", "", "", v, None] for k, v in scraped.items()]
    found = {s[0]: s for s in scraped}
    changed, missing = [], []
    for p in d:
        s = found.get(p[0])
        if not s:
            missing.append(p); continue
        if abs(s[4] - p[5]) > 0.001:
            changed.append((p, p[5], s[4])); p[5] = s[4]
        if s[5]: p[6] = s[5]  # Bild-URL kann sich ändern
    save(d)
    print(f"{len(changed)} Preise geändert, {len(missing)} Produkte nicht gefunden")
    for p, a, b in changed:
        print(f"  {p[2]} {p[3]} ({p[4]}): {a:.2f} -> {b:.2f}")
    for p in missing:
        print(f"  NICHT GEFUNDEN: {p[0]} {p[2]} {p[3]} ({p[4]})")


def add(cat, path, ids):
    assert cat in CATS, f"Kategorie muss eine von {CATS} sein"
    d, scraped = load(), json.load(open(path, encoding="utf-8"))
    have = {p[0] for p in d}
    n = 0
    for s in scraped:
        if s[0] in have or (ids and s[0] not in ids):
            continue
        brand, name = fix_brand(s[1], s[2], s[5])
        d.append([s[0], cat, brand, name, s[3].strip(), s[4], s[5]]); have.add(s[0]); n += 1
        print(f"  + {brand} {name} {s[3]} {s[4]:.2f}")
    save(d)
    print(f"{n} Produkte hinzugefügt")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "prices": prices(sys.argv[2])
    elif cmd == "add": add(sys.argv[2], sys.argv[3], set(sys.argv[4:]))
    if cmd in ("build", "prices", "add"): build()
