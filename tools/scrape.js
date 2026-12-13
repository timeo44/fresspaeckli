// Läuft in einem Browser-Tab auf https://www.migros.ch/de (eingeloggt sein ist nicht nötig).
// Öffnet für jede Suche ein unsichtbares iframe mit der Migros-Suche und liest die Produktkarten aus.
// Normalpreis: Bei Aktionen wird der "statt"-Preis (original-price) genommen.
//
// Nutzung (im Tab ausführen):
//   window.__scrapeStart(["red bull", "minipic"], 6)   -> startet im Hintergrund
//   window.__scrapeState                                 -> {done, total, running}
//   window.__scrapeShow()            -> schreibt Ergebnis als JSON in die Seite ("prices" = nur {id: preis})
// Ergebnis: [[id, brand, name, size, price, imgPath, query], ...]
(() => {
  const T = e => (e?.textContent || "").replace(/\s+/g, " ").trim();
  async function scrapeOne(q, n) {
    const f = document.createElement("iframe");
    f.style.cssText = "position:fixed;left:0;top:0;width:1200px;height:2000px;opacity:0.01;pointer-events:none;z-index:-1";
    f.src = "/de/search?query=" + encodeURIComponent(q);
    document.body.appendChild(f);
    const out = [];
    for (let t = 0; t < 30; t++) {
      await new Promise(r => setTimeout(r, 700));
      let d; try { d = f.contentDocument } catch (e) { break }
      const imgs = [...(d?.querySelectorAll('img[src*="image.migros.ch/d/mo-custom"]') || [])];
      const noRes = d && /keine (Produkte|Treffer|Ergebnisse)/i.test(d.body?.textContent || "") && t > 5;
      if (noRes) break;
      if (!imgs.length || t < 4) continue;
      const seen = new Set();
      for (const i of imgs) {
        let c = i;
        for (let k = 0; k < 12 && c; k++) { c = c.parentElement; if (c?.querySelector("[data-testid=current-price]")) break }
        if (!c || seen.has(c)) continue; seen.add(c);
        const nameEl = c.querySelector("[data-testid^=product-name-]");
        const cur = [...c.querySelectorAll("[data-testid=current-price]")].map(T);
        const orig = [...c.querySelectorAll("[data-testid=original-price]")].map(T);
        if (!nameEl || cur.length !== 1) continue;
        const price = parseFloat((orig[0] || cur[0]).replace(/[^\d.]/g, ""));
        if (!price) continue;
        const all = T(c), name = T(nameEl);
        const nameIdx = all.indexOf(name, all.indexOf(cur[0]) + 1);
        const m = all.slice(0, nameIdx).match(/(\d+\.\d\d)\s*(?:statt\s*\S+\s*\d+ Franken( \d+)?,)?\s*(.*)$/);
        let brand = m ? m[3].replace(/^,/, "").trim() : "";
        if (/Franken|Rappen|statt/.test(brand)) brand = "";
        const rest = all.slice(nameIdx + name.length).split(",")[0].trim();
        const full = name + (rest && rest.length < 40 && !/^\d/.test(rest) ? " " + rest : "");
        out.push([nameEl.dataset.testid.split("-").pop(), brand, full,
          T(c.querySelector("[data-testid=default-product-size]")), price,
          i.src.split("/").slice(-2).join("/"), q]);
        if (out.length >= n) break;
      }
      break;
    }
    f.remove();
    return out;
  }
  window.__scrapeResult = [];
  window.__scrapeState = { done: 0, total: 0, running: false };
  window.__scrapeStart = (queries, n = 5, parallel = 3) => {
    if (__scrapeState.running) return "läuft schon";
    __scrapeResult = []; __scrapeState = { done: 0, total: queries.length, running: true };
    (async () => {
      for (let i = 0; i < queries.length; i += parallel) {
        const r = await Promise.all(queries.slice(i, i + parallel).map(q => scrapeOne(q, n).catch(() => [])));
        r.forEach(x => __scrapeResult.push(...x)); __scrapeState.done += r.length;
      }
      __scrapeState.running = false;
    })();
    return "gestartet";
  };
  // mode "prices": nur {id: preis} (kompakt, für den Wochen-Preischeck)
  window.__scrapeShow = (mode) => {
    const known = window.__known ? new Set(window.__known) : null;
    const data = mode === "prices" ? Object.fromEntries(__scrapeResult.filter(r => !known || known.has(r[0])).map(r => [r[0], r[4]])) : __scrapeResult;
    document.body.innerHTML = "<pre id=o style='white-space:pre-wrap'></pre>";
    document.getElementById("o").textContent = JSON.stringify(data);
    return __scrapeResult.length;
  };
})();
