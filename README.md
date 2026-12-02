# NuotoMaster Italia — Open-Source Redesign & Data Pipeline

[![License: MIT](https://img.shields.io/badge/License-MIT-0B5FA5.svg)](./LICENSE)
[![Astro](https://img.shields.io/badge/Built%20with-Astro%20%2B%20Tailwind%20%2B%20Pagefind-0B1F33.svg)](./site)
[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https%3A%2F%2Fgithub.com%2Fsmash%2Fnuotomaster)

An open-source, mobile-first, installable PWA web application and ETL data pipeline for **Italian Master Swimming** (pool & open water), transforming legacy static/ASP archives into a blazing-fast static site with instant search, Race Pace Lab, athlete progress & radar charts, head-to-head comparisons, and Open Data JSON/CSV exports.

## Highlights

- **14,060 athletes** (868 with multi-season individual cards, privacy-safe slugs with zero FIN codes exposed)
- **47,663 normalized race results** (UTF-8, exact integer centiseconds `timeCs`, per-season Master age categories)
- **891 swimming clubs**, **201 meets**, **72 rankings** (Supermaster, Ironmaster, per-category, open-water sectors, and clearly labeled 2023 archive), and **329 indexed PDFs**
- **Poolside Mobile-First UX**: 44 px+ tap targets, chip filters, tabular numerals, dark mode, built-in glossary drawer, and **1–2 click** flows
- **Verified Lighthouse Mobile scores**:
  - Home: **99 Performance · 100 Accessibility · 100 SEO**
  - Athlete page: **99 Performance · 100 Accessibility · 100 SEO**
  - Meet page (824 results): **93 Performance · 100 Accessibility · 100 SEO**

## Repository Structure

- `scripts/extract_data.py` — Repeatable Python ETL pipeline (UTF-8 normalization, `<pre>` parser validation, centisecond conversion, athlete deduplication & uncertainty logging)
- `tests/test_extract.py` — Automated unit & privacy-invariant tests (run in GitHub Actions CI)
- `data/` — Normalized JSON datasets (`athletes.json`, `clubs.json`, `meets.json`, `rankings.json`, `documents.json`, `glossary.json`, partitioned `results/`)
- `site/` — Static web application built with **Astro + Tailwind CSS + Pagefind + Chart.js** (including `/calcolatore` Race Pace Lab, `/dati` Open Data Hub, and global `⌘K` Command Palette)
- `ROADMAP.md` & `CHANGELOG.md` — Planned features and strategy for complete, continuously updated multi-regional data
- `docs/` — Architecture and verification reports:
  - [`docs/01-dati.md`](./docs/01-dati.md) — Source audit & entity analysis
  - [`docs/02-architettura.md`](./docs/02-architettura.md) — Unified data model & UX architecture
  - [`docs/03-problemi-dati.md`](./docs/03-problemi-dati.md) — `<pre>` parser validation & data quality report
  - [`docs/03-unioni-da-verificare.md`](./docs/03-unioni-da-verificare.md) — Homonyms & uncertain cross-source merges
  - [`docs/05-stato.md`](./docs/05-stato.md) — 10-athlete manual verification & Lighthouse Mobile audit
- `NUOTO/`, `FONDO/`, `SK/`, `IMAGES/` — Read-only archived HTML/PDF sources used by the extraction pipeline

## Quick Start

```bash
# 1. (Optional) Re-run the data extraction pipeline
python3 scripts/extract_data.py

# 2. Build the static site and Pagefind search index
cd site
npm install
npm run build

# 3. Preview locally
npm run preview
```

## License

All source code (`scripts/`, `site/`) and documentation (`docs/`) in this repository are released under the **MIT License** (see [`LICENSE`](./LICENSE)). Public sports results and PDF documents belong to their respective original publishers and are archived here solely for open data accessibility and community reference.
