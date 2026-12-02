# Roadmap — NuotoMaster Italia

This roadmap outlines both the **data completeness & continuous-update strategy** and the **upcoming interactive features** planned for the open-source Italian Master Swimming ecosystem.

---

## 1. Data Completeness & Continuous Updates (Top Priority)

Right now the repository proves the end-to-end architecture on a verified snapshot (14,060 athletes, 46,260 normalized results, 891 clubs, 201 meets, 329 PDFs), but Italian Master Swimming data is fragmented across national and regional portals. Keeping data **complete, accurate, and continuously updated** over every season is the core engineering challenge:

- **Scheduled Automated Ingestion (GitHub Actions Cron)**: weekly incremental pipeline that fetches newly published meet results, calendars, and rankings, runs `tests/test_extract.py` (privacy & parser regression checks), and opens an automated PR or triggers a static rebuild.
- **Multi-Regional Committee Adapters**: modular parsers for all Italian regional FIN portals (beyond FIN Veneto to Lombardia, Lazio, Emilia-Romagna, Toscana, Piemonte, Liguria, Campania, Puglia, Sicilia, Sardegna, Friuli-Venezia Giulia, Marche, etc.) plus national portals (`federnuoto.it`, `microplustiming`, `ficr.it`).
- **Standardized Federation Formats (Lenex `.lef` / `.lxf`, CSV, PDF)**: add reliable ingestion of official Lenex XML timing files published by timing federations, eliminating fragile `<pre>` scraping wherever official structured files exist.
- **Entity Reconciliation & Club Alias Registry**: community-maintained `data/club-aliases.json` to unify truncated 25-character club names across seasons, plus deterministic cross-season athlete matching without ever exposing personal FIN codes.
- **Historical Backfill (2007–2027)**: complete missing seasons in both pool and open water so swimmers can track decade-long progression curves.

---

## 2. Upcoming Interactive & Poolside Features

- **PWA Offline Mode ("Bordo Vasca")**: Service Worker caching for calendars, heat sheets, Race Pace Lab (`/calcolatore`), and pinned athlete cards so the app works reliably inside underground pools with zero signal.
- **Pinned "My Swimmer & My Club" Dashboard**: privacy-friendly `localStorage` favorites (zero accounts/tracking) to pin yourself, teammates, and your club right on the Home screen.
- **Supermaster & Ironmaster Point Optimizer**: interactive planner showing which upcoming meets and missing events will maximize an athlete's Supermaster top-5 score or complete their 18-event Ironmaster badge.
- **Relay Lineup Builder (Staffette)**: interactive tool for coaches and club managers to assemble optimal Master relay teams (4×50 SL/MI) by age-sum category (`M100`, `M120`, `M160`, `M200`, …) using actual club personal bests.
- **Italian & European Master Record Overlays**: compare any swimmer's personal best and progression curve against official Italian and European category records.
- **Dynamic Social Scorecards (OG PNGs)**: auto-generated shareable result cards for WhatsApp/Instagram when a swimmer sets a new personal best or podiums at a meet.
- **Public Open-Data & SQLite / DuckDB Exports**: downloadable `.sqlite` and `.parquet` snapshots alongside JSON/CSV on `/dati` for sports analysts and university researchers.

---

## 3. Next-Gen Platform, Performance & Security Architecture

Built to be **zero-backend, edge-first, progressive, and privacy-by-design**:

- **Installable Offline-First PWA** *(already shipped in `manifest.webmanifest` + `sw.js`)*: Stale-While-Revalidate Service Worker caching so Race Pace Lab, calendars, and athlete pages work offline inside pools with zero cellular reception.
- **Edge-First Global Delivery + Strict Security Headers** *(already shipped in `site/public/_headers`)*: ready for Cloudflare Pages / Netlify Edge with strict Content-Security-Policy (CSP), `X-Frame-Options: DENY`, `Permissions-Policy`, and immutable CDN asset caching.
- **In-Browser SQL Analytics via DuckDB-WASM / Parquet**: enable coaches and analysts to query hundreds of thousands of multi-season results directly in WebAssembly on the client—zero server cost, sub-second analytical queries.
- **Local-First Personal Training Log (IndexedDB + Export/Sync)**: let swimmers pin favorites and log training splits locally on-device with zero central PII database or mandatory accounts.
- **Automated Supply-Chain & Privacy CI**: GitHub Actions running privacy-invariant tests (0 FIN codes leaked), parser regression suites, and Lighthouse CI budgets (≥ 90 Performance & 100 Accessibility) on every PR.

