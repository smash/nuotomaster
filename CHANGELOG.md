# Changelog

All notable changes to **NuotoMaster** are documented in this file.

## [1.1.0] - 2026-12-01
### Added
- **Race Pace Lab (`/calcolatore`)**: interactive FIN Master points calculator, target time reverse calculator, and 25 m / 50 m split pacer (Even, Negative, and Positive pacing strategies) with visual split bar chart.
- **Open Data Hub (`/dati`)**: schema explorer and 1-click JSON & CSV dataset downloads (`athletes`, `clubs`, `meets`, `rankings`, `documents`).
- **Global Command Palette (`⌘K` / `Ctrl+K`)**: instant keyboard & mobile search modal accessible from every page.
- **Athlete Stroke Radar & Share Button**: multi-stroke Chart.js radar visualization + native Web Share / Copy Link on `/atleta/[slug]`.
- **Calendar Region Filters**: deterministic Italian city-to-region mapping enabling interactive region chips on `/calendario`.
- **Automated Test Suite & CI**: `tests/test_extract.py` + GitHub Actions CI workflow (`.github/workflows/ci.yml`), `CODE_OF_CONDUCT.md`, `SECURITY.md`, issue & PR templates.

### Fixed
- Normalized Italian open-water short dates (`24 lug` → `2026-07-24`) in `FONDO/RisInd3` and tightened cross-source result deduplication, removing duplicate swims on open-water athlete cards.

## [1.0.0] - 2026-12-01
### Added
- Initial open-source release: Python ETL pipeline (`scripts/extract_data.py`), normalized UTF-8 datasets (`data/`), Astro + Tailwind + Pagefind + Chart.js static web app (`site/`), and full audit documentation (`docs/`).
