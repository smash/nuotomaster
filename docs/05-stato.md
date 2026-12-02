# PASSO 5 — Verifica finale e stato del progetto

> **Regole rispettate**: nessun file sorgente del vecchio sito (`NUOTO/`, `FONDO/`, `SK/`, `IMAGES/`) è stato modificato; nessun commit/push effettuato; zero codici FIN esposti in URL o pagine HTML.

---

## 1. Build e indicizzazione

- **Pagine statiche generate (Astro 4 + Tailwind)**: **15.453 pagine** in 41,0 s
  - 14.060 schede atleta (`/atleta/[slug]`)
  - 891 schede società (`/societa/[slug]`)
  - 201 schede manifestazione (`/gara/[slug]`) + 201 pagine documenti PDF dedicate (`/gara/[slug]/documenti`)
  - 72 classifiche (`/classifiche/[tipo]/[slug]`) + 6 hub di tipologia (`/classifiche/[tipo]`)
  - 16 pagine archivio per stagione (`/archivio/[anno]`) + Home, Calendario, Confronta, Glossario, `/sitemap.xml`
- **Pagefind v1.6.0**: **15.451 pagine** indicizzate (**66.122 parole**, lingua `it`) in 20,2 s.
- **Sorgenti PDF**: tutti i 329 PDF indicizzati e serviti in sola lettura via symlink sotto `/pdf/`.

---

## 2. Verifica su 10 atleti scelti a caso (confronto con l'originale)

Campione casuale riproducibile (`seed=42`: 7 atleti `NUOTO/Scheda_indi` + 3 atleti `FONDO/RisInd3`), confrontando la pagina generata `/atleta/[slug]/index.html` con l'HTML sorgente originale:

| # | Fonte originale | Nome / Cat. / Anno originale | Pagina generata | Righe (orig. vs gen.) | Codice FIN esposto? | Differenze rilevate |
| :-: | :--- | :--- | :--- | :---: | :---: | :--- |
| 1 | `NUOTO/Scheda_indi` | `BOZZOLO GIOVANNI ANGELO` (M65, 1949) | `/atleta/bozzolo-giovanni-angelo` (M65) | 0 vs 0 | No | Nessuna differenza (atleta senza gare 2023–2027). |
| 2 | `NUOTO/Scheda_indi` | `MAZZOCCO ALESSANDRO` (M40, 1986) | `/atleta/mazzocco-alessandro` (M40) | 10 vs 12 | No | +2 righe integrate da `RisMani_2019` (stagione 2027). |
| 3 | `NUOTO/Scheda_indi` | `Bertolin Elia` (M25, 2000) | `/atleta/bertolin-elia` (M25) | 27 vs 33 | No | +6 righe integrate da `RisMani_2019` (stagione 2027). |
| 4 | `NUOTO/Scheda_indi` | `ROSSO ANTONIETTA` (M65, 1962) | `/atleta/rosso-antonietta` (M65) | 98 vs 96 | No | −2 righe deduplicate (stessa gara/data/tempo ripetuta nel sorgente). |
| 5 | `NUOTO/Scheda_indi` | `Pianca Spinadin Fabio` (M55, 1969) | `/atleta/pianca-spinadin-fabio` (M55) | 64 vs 66 | No | +2 righe integrate da `RisMani_2019` (stagione 2027). |
| 6 | `NUOTO/Scheda_indi` | `ABATANGELO GIULIA` (M80, 1946) | `/atleta/abatangelo-giulia` (M80) | 55 vs 57 | No | +2 righe integrate da `RisMani_2019` (stagione 2027). |
| 7 | `NUOTO/Scheda_indi` | `Canton Lisanna` (M30, 1997) | `/atleta/canton-lisanna` (M30) | 25 vs 26 | No | +1 riga integrata da `RisMani_2019` (stagione 2027). |
| 8 | `FONDO/RisInd3` | `Campisi Glenda` (M45) | `/atleta/campisi-glenda` (M45) | 9 vs 18 | No | **Duplicazione cross-fonte**: le 9 gare compaiono 1 volta da `RisInd3` (`date="2026 (24 lug)"`) e 1 volta da `RisMani` (`date="2026-07-24"`). Da normalizzare il formato data di `RisInd3` in ISO per deduplicarle. |
| 9 | `FONDO/RisInd3` | `CABONA LAURA` (M50) | `/atleta/cabona-laura` (M50) | 1 vs 2 | No | Stesso motivo del #8 (`RisInd3` vs `RisMani` con formato data diverso). |
| 10 | `FONDO/RisInd3` | `Arcana\` Francesco` (M50) | `/atleta/arcana-francesco` (M50) | 2 vs 4 | No | Accento corretto correttamente in UTF-8 (`Arcanà Francesco`); stessa duplicazione data `RisInd3`/`RisMani` del #8. |

**Esito privacy & qualità**: **0 / 10** codici FIN esposti; nomi con accenti e apostrofi convertiti correttamente in UTF-8 (`Arcanà`, `Acquarè`, `D'Angelo`, `Nicolò`); individuata una duplicazione pulita e facilmente risolvibile sulle date di `FONDO/RisInd3`.

---

## 3. Audit Lighthouse Mobile (375 px, throttling mobile)

Obiettivo richiesto: **90+ su Prestazioni e Accessibilità**.

| Pagina | URL testato | Performance | Accessibility | Best Practices | SEO | FCP / LCP | TBT | CLS |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Home** | `/` | **99** | **100** | 96 | 100 | 1,6 s / 1,6 s | 0 ms | 0.004 |
| **Atleta** | `/atleta/sabbadin-claudio-tiziano-brun/` | **99** | **100** | 96 | 100 | 0,8 s / 0,8 s | 110 ms | 0.004 |
| **Gara** (824 ris.) | `/gara/2027-b29e-fin/` | **93** | **100** | 96 | 100 | 2,6 s / 2,6 s | 0 ms | 0.01 |

*(Nota: la prima misura sulla pagina Gara con tutte le 824 righe in SSR dava Performance 58; riducendo il DOM iniziale a 60 righe con filtro client istantaneo e pulsante "Mostra tutti", il punteggio è salito a **93** con TBT **0 ms**.)*

---

## 4. Cosa funziona

- **Home**: ricerca istantanea unica (autocompletamento 0 ms + fallback Pagefind su 15.451 pagine), selettore Vasca / Acque libere, prossime gare con stato iscrizioni, ultimi risultati, classifiche in evidenza.
- **Atleta (`/atleta/[slug]`)**: migliori tempi in `tabular-nums`, grafico progressi Chart.js per gara/stagione, categorie per stagione, posizioni in classifica, tutte le gare filtrabili per stagione, pulsante **Confronta con…**, zero codici FIN esposti.
- **Confronto (`/confronta`)**: confronto 2 atleti gara per gara con delta esatto in centesimi (`-0.42s` / `+1.10s`) e URL condivisibile.
- **Gara (`/gara/[slug]` + `/gara/[slug]/documenti`)**: 4 tab (Risultati, Info, Programma, Documenti PDF), filtri a chip (specialità, categoria, sesso, ricerca nome), podio evidenziato 🥇🥈🥉, pagina PDF dedicata con apertura diretta dei PDF originali.
- **Società (`/societa/[slug]`)**: medagliere, classifiche storiche, roster filtrabile con link a ogni atleta.
- **Classifiche (`/classifiche`, `/classifiche/[tipo]`, `/classifiche/[tipo]/[slug]`)**: hub unificato con spiegazione in 1 riga per ogni classifica; `Clasxtra01` etichettato esplicitamente **Archivio 2023**.
- **Calendario (`/calendario`)**: vista Lista e vista Mese, filtri a chip (Ambito, Vasca 25/50 m, Con risultati, ricerca città/trofeo).
- **Archivio (`/archivio`, `/archivio/[anno]`)** e **Glossario (`/glossario` + drawer "Come leggere" su ogni pagina)**.
- **Provenienza e SEO**: badge `Fonte dati · Ultimo aggiornamento` in piccolo su ogni pagina, `/sitemap.xml` completo e meta Open Graph / WhatsApp.

---

## 5. Cosa manca / limiti noti

1. **Deduplicazione date `FONDO/RisInd3` vs `FONDO/RisMani`**: normalizzare `24 lug` → `2026-07-24` in `scripts/extract_data.py` eliminerà le doppie righe sugli atleti di Acque Libere.
2. **Regione geografica delle manifestazioni**: non presente nel calendario sorgente (campo `region: null`), quindi il filtro per regione nel calendario potrà essere attivato aggiungendo una tabella statica `città → regione`.
3. **Società con troncamento a 25 caratteri** in `RisMani_2019` (es. `fin-plus-toscana-s` vs `fin-plus-toscana-ssd-a-r-l`): una tabella di alias manuale unificherebbe ulteriormente le società.
4. **Immagini OG dinamiche per singola entità**: attualmente tutte le pagine condividono `og-default.svg` (titolo e descrizione sono invece già personalizzati per ogni atleta, gara e società).

---

## 6. Prossimi passi proposti

1. **Normalizzare le date italiane di `FONDO/RisInd3`** (`24 lug` → `2026-07-24`) e aggiungere la mappa `città → regione` per abilitare il filtro per regione nel Calendario.
2. **Aggiungere una tabella di alias società** per unificare i nomi troncati a 25 caratteri.
3. **Generare immagini OG PNG personalizzate** (con `satori`/`resvg`) per le schede atleta e gara condivise su WhatsApp.
4. Quando sei soddisfatto, fare **commit e push** su `smashmixtape/swim-master` (e configurare il deploy automatico su GitHub Pages / Cloudflare Pages).
