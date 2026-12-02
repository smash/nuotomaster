# PASSO 2 — Modello dati e architettura del nuovo `nuotomaster.it`

---

## 1. Modello dati unico (Vasca + Acque libere)

Unico schema condiviso con campo discriminante **`ambito: "vasca" | "acque-libere"`** e **ID stabili/deterministici** (mai auto-incrementali casuali, così rilanciare lo script di estrazione mantiene invariati tutti gli URL).

I JSON normalizzati saranno generati in `data/` (separati dai file sorgente HTML/PDF, che restano intatti).

### 1.1 Entità e chiavi

| File JSON | Chiave `id` stabile | Campi principali |
| :--- | :--- | :--- |
| `data/seasons.json` | Anno sportivo (`"2027"`, `"2026"`, …, `"2007"`) | `id`, `label` (es. `"2026/2027"`), `ambiti[]`, `counts` (manifestazioni, risultati, atleti) |
| `data/circuits.json` | Slug fisso (`"supermaster"`, `"fuori-circuito"`, `"uisp"`, `"csi"`, `"fondo-ms"`, `"fondo-mf"`, `"fondo-fo"`, `"fondo-gf"`, `"gp-veneto"`, …) | `id`, `name`, `ambito`, `shortDescription` (1 riga) |
| `data/clubs.json` | Slug canonico (`"padovanuoto"`, `"sintesi-ssd"`) | `id`, `name`, `aliases[]`, `finCode`, `fondoCode`, `region`, `ambiti[]`, `seasons[]`, `athleteCount`, `medals` (`gold`, `silver`, `bronze`), `rankingPositions[]` |
| `data/athletes.json` | Slug canonico (`"sabbadin-claudio-tiziano-brun"`, con suffisso `-{finCode}` solo in caso di omonimia reale) | `id`, `name`, `surname`, `givenName`, `finCode`, `fondoCode`, `birthYear`, `gender`, `category`, `clubId`, `clubName`, `ambiti[]`, `seasons[]`, `personalBests` (mappa `eventCode → { timeRaw, timeMs, points, date, meetId, season }`), `rankingPositions[]`, `hasDetailedCard` |
| `data/meets.json` | `"{season}-{code}-{citySlug}"` (es. `"2027-a25b-rovigo"`, `"2026-h24m-livorno"`) | `id`, `code`, `ambito`, `season`, `name`, `city`, `region`, `dateStart`, `dateEnd`, `registrationDeadline`, `registrationStatus` (`"aperte" \| "in-scadenza" \| "chiuse" \| "da-verificare"`), `poolLength` (`25 \| 50 \| null`), `sector` (`"MS" \| "MF" \| "FO" \| "GF" \| null`), `distance`, `circuitId`, `programEvents[]`, `documentIds[]`, `hasResults`, `resultCount` |
| `data/results/by-meet/{meetId}.json` & `data/results/by-athlete/{athleteId}.json` | `"{season}-{meetCode}-{eventCode}-{athleteId}"` | `id`, `ambito`, `season`, `meetId`, `meetName`, `date`, `city`, `athleteId`, `athleteName`, `clubId`, `clubName`, `eventCode`, `category`, `gender`, `rank`, `timeRaw`, `timeMs`, `points`, `status` (`"OK" \| "SQ" \| "NP" \| "RT"`) |
| `data/rankings.json` (indice) + `data/rankings/{rankingId}.json` | `"{ambito}-{season}-{type}-{code}-{gender}"` (es. `"vasca-2027-supermaster-s-m"`, `"acque-libere-2026-settore-fo-f"`) | `id`, `ambito`, `season`, `type`, `code`, `title`, `description` (spiegazione in 1 riga), `gender`, `category`, `sector`, `entryCount`, `entries[]` |
| `data/documents.json` | Slug dal path (`"nuoto-cal-2027a24b-pdf"`) | `id`, `ambito`, `season`, `type` (`"locandina" \| "risultati" \| "regolamento" \| "calendario" \| "classifica" \| "altro"`), `title`, `date`, `meetId`, `publicPath`, `sizeBytes` |
| `data/glossary.json` | Sigla (`"M45"`, `"SQ"`, `"NP"`, `"SL"`, `"DO"`, `"RA"`, `"FA"`, `"MI"`, `"TB"`, `"MS"`, `"MF"`, `"FO"`, `"GF"`, `"SUPERMASTER"`, `"IRONMASTER"`, `"PINNA_ALATA"`) | `code`, `label`, `category`, `shortExplanation` (tooltip), `detail` |

### 1.2 Regole di normalizzazione e deduplicazione
- **Atleti**: normalizzazione spazi multipli, rimozione doppi spazi cognome/nome, Title Case pulito per visualizzazione, chiave di matching su `finCode` (con strip degli zeri iniziali dal codice `FONDO` a 10 cifre: `0000441009` → `441009`), fallback su `(nome_normalizzato, categoria/anno_nascita)`.
- **Società**: normalizzazione suffissi legali (`asd`, `a.s.d.`, `ssd`, `s.s.d. arl`, spazi doppi) e riconciliazione troncamenti a 25 caratteri con tabella di alias tracciata in `docs/03-problemi-dati.md`.
- **Nessuna invenzione**: campi non presenti alla fonte restano `null` (mai stimati) e le anomalie vengono loggate automaticamente in `docs/03-problemi-dati.md`.
- **Partizionamento JSON**: i risultati individuali sono partizionati per manifestazione e per atleta così le pagine statiche restano leggere (< 50 KB per pagina HTML) e il caricamento su mobile resta sotto 1 secondo.

---

## 2. Architettura delle informazioni (3 profili, obiettivo ≤ 2 clic)

```mermaid
flowchart TD
  HOME["/ Home\nRicerca istantanea unica\nSelettore Vasca / Acque libere\nProssime gare · Ultimi risultati · Classifiche"]
  HOME -->|"1 clic (ricerca)"| ATLETA["/atleta/{slug}\nMigliori tempi · Grafico progressi\nGare fatte · Classifiche · Confronta con…"]
  HOME -->|"1 clic (ricerca)"| SOCIETA["/societa/{slug}\nAtleti · Medaglie · Stagioni · Classifiche"]
  HOME -->|"1 clic (Prossime gare / Ultimi risultati)"| GARA["/gara/{slug}\nInfo · Programma · Risultati · Documenti PDF"]
  HOME -->|"1 clic"| CAL["/calendario\nLista & Mese · Chip Regione/Vasca/Ambito/Circuito"]
  HOME -->|"1 clic"| CLASS["/classifiche\nHub unico con spiegazione 1 riga"]
  HOME -->|"1 clic"| ARCH["/archivio\nStagioni 2007–2027"]
  HOME -->|"1 clic"| GLOSS["/glossario + Tooltip ovunque"]

  CAL -->|"2° clic"| GARA
  CLASS -->|"2° clic"| CLASS_DET["/classifiche/{slug}\nTabella filtrabile con link ad atleta/società"]
  GARA -->|"clic atleta"| ATLETA
  ATLETA -->|"2° clic (Confronta)"| COMPARE["/confronta?a={slug1}&b={slug2}"]
```

### Flussi per i 3 profili utente

| Profilo | Cosa cerca | Percorso nel nuovo sito | Clic |
| :--- | :--- | :--- | :---: |
| **1. Il nuotatore** | I suoi tempi, i migliori crono per gara, i progressi nelle stagioni, il confronto con un compagno | Digita cognome o codice FIN nella barra in Home (risultati live mentre scrive) → clic sul proprio nome → `/atleta/{slug}`. Per il confronto: pulsante **"Confronta con…"** → seleziona il 2° atleta. | **1 clic** (2 per il confronto) |
| **2. Il responsabile di società** | Elenco atleti tesserati, medaglie, risultati della stagione, posizione nelle classifiche società | Digita il nome società nella barra in Home → `/societa/{slug}` (atleti, medaglie, stagioni, classifiche in un'unica vista); oppure Home → **Classifiche** → tab **Società**. | **1 clic** (2 da Classifiche) |
| **3. Chi cerca la prossima gara** | Gare imminenti nella propria regione/vasca, scadenza iscrizioni, programma gare e locandina PDF | In Home vede subito **"Prossime gare"** con stato iscrizioni → clic sulla gara → `/gara/{slug}` (tab Info / Programma / Documenti PDF). Per filtrare per regione, vasca 25/50 m o circuito: Home → **Calendario** → chip rapidi → clic gara. | **1 clic** (2 con filtri) |

---

## 3. Mappa delle rotte (URL leggibili e condivisibili)

| URL | Scopo | Elementi chiave |
| :--- | :--- | :--- |
| `/` | **Home** | Barra di ricerca istantanea unica (atleti, società, gare, città); switch `Vasca` / `Acque libere`; **Prossime gare** con stato iscrizioni; **Ultimi risultati**; **Classifiche in evidenza** |
| `/atleta/[slug]` | **Scheda Atleta** (cuore del sito) | Intestazione (nome, società, categoria, codice FIN); card **Migliori tempi** per specialità in cifre tabulari; **Grafico progressi** per stagione/gara (uPlot/Chart.js); tabella filtrabile di tutte le gare disputate; posizioni in classifica; pulsante **"Confronta con…"** |
| `/confronta` | **Confronto Atleti** | Selezione 2 atleti (`?a=...&b=...` condivisibile), confronto fianco a fianco dei migliori tempi per gara con delta (`-0.42s` / `+1.10s`) e grafico sovrapposto |
| `/gara/[slug]` | **Manifestazione** | Intestazione chiara (date, città, regione, vasca 25/50 m o distanza, circuito, scadenza iscrizioni); 4 tab: **Info**, **Programma**, **Risultati** (filtri a chip per gara/categoria/sesso + ricerca nome + podio 🥇🥈🥉 evidenziato + link ad ogni atleta), **Documenti (PDF)** |
| `/societa/[slug]` | **Scheda Società** | Medagliere, numero atleti, posizioni nelle classifiche storiche e attuali, risultati per stagione, lista atleti cliccabile |
| `/classifiche` | **Hub Classifiche** | Accesso unificato a Supermaster, Ironmaster, TopStyle, Classifiche Extra (Pinna Alata, Tutta Rana, ecc.), Individuali per categoria, Società, Acque libere per settore. **Ogni card spiega in 1 riga come funziona.** |
| `/classifiche/[slug]` | **Dettaglio Classifica** | Tabella ordinabile/filtrabile a chip (categoria, sesso, ricerca nome), tempi/punti in `tabular-nums`, link diretti ad atleti e società |
| `/calendario` | **Calendario Gare** | Switch **Vista Lista / Vista Mese**, filtri a chip (Ambito, Regione, Vasca 25/50 m, Circuito, Stato iscrizioni), link diretto a scheda gara e PDF locandina |
| `/archivio` e `/archivio/[anno]` | **Archivio Storico** | Navigazione per stagione (2007–2027) con accesso rapido a classifiche società, Supermaster, Ironmaster, TopStyle e Criterium dell'anno |
| `/glossario` | **Glossario** | Spiegazione chiara di tutte le sigle (`M45`, `SQ`, `NP`, `SL`, `DO`, `RA`, `FA`, `MI`, `TB`, `MS/MF/FO/GF`, punteggi FIN), richiamata anche tramite tooltip / drawer **"Come leggere"** su ogni pagina |

---

## 4. Scelte tecniche, UX e struttura del progetto

### Stack e performance (< 1s su mobile)
- **Framework**: **Astro 5** (output 100% statico SSG, zero JS inviato di default tranne isole leggere dove serve interattività).
- **Stili**: **Tailwind CSS** con token dedicati per light e dark mode:
  - Blu piscina `#0B5FA5` · Blu notte `#0B1F33` · Sfondo `#F4F8FB` · Arancio azioni `#FF8A3D` (con testo `#0B1F33` per contrasto AA+) · Grigio secondario `#4A6178`.
  - Tipografia: **Archivo** (titoli e numeri grandi) + **Inter** (corpo), con `font-variant-numeric: tabular-nums` su tutti i tempi, punti e posizioni.
- **Ricerca istantanea**: **Pagefind** (indicizzato al build) + indice leggero JSON client-side per l'autocompletamento immediato in Home (atleti, società, gare, città) senza latenza di rete.
- **Grafici**: **Chart.js** (caricato solo nella pagina `/atleta/[slug]` e `/confronta`, con fallback accessibile in tabella).
- **Condivisione social/WhatsApp**: meta Open Graph (`og:title`, `og:description`, `og:type`) specifici per ogni atleta, gara e società.
- **Mobile-first a bordo vasca**: tap target ≥ 44×44 px, filtri a chip scrollabili orizzontalmente (niente `<select>` infiniti), tabelle responsive con scorrimento fluido e prima colonna leggibile, stati vuoti espliciti (*"Nessun risultato per M85 in questa gara"*).

### Struttura delle cartelle (sorgenti intatte)
```text
swim-master/
├── NUOTO/          # (intatto — sola lettura)
├── FONDO/          # (intatto — sola lettura)
├── SK/             # (intatto — sola lettura)
├── IMAGES/         # (intatto — sola lettura)
├── docs/           # Documentazione decisioni passo per passo
│   ├── 01-dati.md
│   ├── 02-architettura.md
│   ├── 03-problemi-dati.md   (Passo 3)
│   └── 05-stato.md           (Passo 5)
├── scripts/        # Script Python rilanciabile di estrazione e normalizzazione (Passo 3)
├── data/           # JSON normalizzati generati da scripts/ (Passo 3)
└── site/           # Applicazione Astro + Tailwind + Pagefind (Passo 4)
```

---

## Decisioni prese e motivazioni
1. **Unificazione codici FIN tra Vasca e Acque libere**: abbiamo scoperto che i codici a 10 cifre di `FONDO` (`0000441009`) corrispondono al codice FIN numerico di `NUOTO` (`441009`) con padding di zeri; questo permette di collegare automaticamente gli atleti multi-ambito su un'unica pagina `/atleta/[slug]`.
2. **Partizionamento dei risultati in `data/results/`**: invece di un singolo JSON monolitico da decine di MB, partizionare per gara e per atleta mantiene il build Astro veloce e il payload mobile leggerissimo.
3. **PDF indicizzati, non parsati in tabelle**: i 329 PDF hanno layout e font eterogenei; indicizzarli per titolo, data, tipo e manifestazione offre affidabilità 100% senza introdurre errori nei tempi.
4. **Progetto nuovo isolato in `site/`, `data/`, `scripts/`**: garantisce zero modifiche ai file originali di `nuotomaster.it` e permette di rilanciare l'intera pipeline in qualsiasi momento.
