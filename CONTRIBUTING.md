# Contributing to NuotoMaster

Contributions from swimmers, coaches, club managers, and developers are welcome!

## Development Setup

### 1. Data Extraction Pipeline (Python 3.12+)
```bash
python3 scripts/extract_data.py
```
This reads the archived HTML/PDF sources in read-only mode, converts legacy `cp1252` encodings to UTF-8, normalizes swimming times to integer centiseconds (`timeCs`), computes Master categories per season, and outputs structured JSON in `data/` plus audit reports in `docs/`.

### 2. Static Web App (Astro + Tailwind + Pagefind + Chart.js)
```bash
cd site
npm install
npm run dev      # local development server
npm run build    # production SSG build + Pagefind search index
npm run preview  # preview production build
```

## Guidelines
- **Privacy first**: Never expose personal FIN registration codes in URLs, JSON payloads, or rendered HTML.
- **No fabricated data**: Missing fields from source archives must remain `null` and be documented in `docs/03-problemi-dati.md`.
- **Mobile-first & Accessible**: Keep tap targets ≥ 44×44 px, AA color contrast, keyboard navigation, and Lighthouse Mobile Performance & Accessibility ≥ 90.
- **Pull Requests**: Open an issue or PR with a clear description of the data fix, UI improvement, or new regional committee integration.
