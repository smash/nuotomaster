# NuotoMaster Italia — Mirror & Redesign

Redesign mobile-first, veloce e accessibile di `nuotomaster.it` (vasca e acque libere), costruito con **Astro + Tailwind CSS + Pagefind + Chart.js** a partire dai dati estratti e normalizzati dalla copia locale del sito originale.

## Struttura del repository

- `docs/` — Documentazione passo per passo:
  - `docs/01-dati.md` — Analisi fonti, entità, qualità e limiti
  - `docs/02-architettura.md` — Modello dati unico e architettura UX (≤ 2 clic)
  - `docs/03-problemi-dati.md` — Validazione parser `<pre>` e anomalie dati
  - `docs/03-unioni-da-verificare.md` — Report omonimie e unioni atleti senza codice FIN
  - `docs/05-stato.md` — Verifica su 10 atleti casuali e audit Lighthouse mobile (93–99 Perf, 100 A11y)
- `scripts/extract_data.py` — Pipeline Python rilanciabile di estrazione UTF-8 e normalizzazione (tempi in centesimi, categorie per stagione, zero codici FIN esposti)
- `data/` — Dataset JSON normalizzati (14.060 atleti, 891 società, 201 manifestazioni, 47.663 risultati, 72 classifiche, 329 PDF indicizzati)
- `site/` — Applicazione web statica Astro + Tailwind + Pagefind + Chart.js
- `NUOTO/`, `FONDO/`, `SK/`, `IMAGES/` — Copia statica di sola lettura del sito originale usata come fonte dati

## Avvio rapido

```bash
# 1. (Opzionale) Rieseguire l'estrazione dati in data/
python3 scripts/extract_data.py

# 2. Installare dipendenze e generare il sito statico + indice Pagefind
cd site
npm install
npm run build

# 3. Anteprima locale
npm run preview
```
