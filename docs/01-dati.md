# PASSO 1 — Analisi dei dati (`nuotomaster.it`)

> **Regola applicata**: tutti i file sorgente (`NUOTO/`, `FONDO/`, `SK/`, `IMAGES/`, root) sono stati analizzati in sola lettura senza alcuna modifica.

---

## 1. Inventario della fonte dati

La copia locale del sito contiene **3.140 file unici** (~231 MB di contenuti utili):

| Sezione | File | Dimensione | Contenuto principale |
| :--- | ---: | ---: | :--- |
| `NUOTO/` (Vasca) | 1.068 | 76,9 MB | Pagina calendario `master.asp.html`, 86 schede gara (`jq_sk_mani`), 20 risultati manifestazioni (`RisMani_2019`), 30 classifiche individuali per categoria (`Risindi` 2027), 8 classifiche Supermaster/Ironmaster + podi, 16 classifiche extra (`Clasxtra01`), 3 ricerche gare lunghe, 655 schede individuali atleti (654 FIN Veneto + 1 esempio `LOM005124`), archivio storico 2014–2026 (`STORICO/`), 162 PDF (calendari, locandine, risultati) |
| `FONDO/` (Acque libere) | 1.006 | 142,0 MB | Pagina calendario `fondo.asp.html`, 95 risultati manifestazioni 2026 (`RisMani`), 8 classifiche generali per settore/sesso (`RisTot2`), 4 riepiloghi per settore (`chiede2`), 271 schede società (`detsoc.asp__*`), 218 schede individuali atleti Top 100/settore (`RisInd3`), classifiche storiche 2007–2014 (`CLASSIFICHE/`), 146 PDF, 2 archivi `.zip` con Excel, 1 video `.mp4` |
| `SK/` (Circuiti e foto) | 943 | 9,5 MB | 17 schede storiche circuiti/manifestazioni (`scheda*.html`), ~770 foto (`IMG/`, `IMGF/`), 19 PDF (`T/`) |
| `IMAGES/` + root + `css/` | 123 | 2,4 MB | Asset grafici del vecchio sito (non riutilizzati nel redesign) |

---

## 2. Entità reali individuate e relazioni

Dall'analisi delle pagine HTML e dei PDF emergono **10 entità reali**:

1. **Stagione (`Season`)**
   - Identifica l'anno sportivo: in vasca la stagione attuale è codificata come `2027` (stagione 2026/2027), in acque libere come `2026` (stagione estiva 2026).
   - Storico disponibile: **2014–2026** in vasca (`NUOTO/STORICO/`), **2007–2014** e **2026** in acque libere (`FONDO/CLASSIFICHE/`, `FONDO/dynamic/`), **2023–2027** all'interno delle 655 schede individuali vasca.
2. **Circuito (`Circuit`)**
   - Vasca: Circuito Supermaster FIN, Fuori Circuito, UISP, CSI, Regionali.
   - Acque libere: Grand Prix / Circuito Nazionale FIN per settore (`FO` Fondo, `MF` Mezzo Fondo, `MS` Sprint, `GF` Gran Fondo), Fuori Circuito, circuiti regionali (`GP_AGO_26`, `GP_SIC_25` in `SK/`).
3. **Manifestazione (`Meet`)**
   - Vasca: codici a 4 caratteri (`A24B`, `B08C`, `F14C`…), dove la prima lettera codifica il mese della stagione (`A` = Ottobre, `B` = Novembre, `C` = Dicembre, `D` = Gennaio, `E` = Febbraio, `F` = Marzo, `G` = Aprile, `H` = Maggio, `I` = Giugno, `J` = Luglio, `K` = Agosto, `L` = Settembre), seguita dal giorno e da un suffisso progressivo.
   - Contiene: nome, data, città/luogo, vasca (25 m / 50 m), scadenza iscrizioni (presente nella colonna *scadenze* di `master.asp.html`), programma gare attese (`jq_sk_mani__*.html`), link a locandina PDF (`CAL/2027*.pdf`) e risultati (`RisMani_2019__*.html`).
   - Acque libere: codici a 4 caratteri (`H17M`, `H24M`, `L19K`…) + settore (`FO`/`MF`/`MS`/`GF`), distanza (es. `1 m`, `3 km`, `5 km`), località, locandina PDF (`CAL/2026*.pdf`), ordini di arrivo (`RisMani__2026_*.html`).
4. **Gara / Specialità (`Event`)**
   - Vasca: 18 specialità standard (`50/100/200/400/800/1500 SL`, `50/100/200 DO`, `50/100/200 RA`, `50/100/200 FA`, `100/200/400 MI`) + staffette, ciascuna con tempo base (`TB`) per categoria e sesso.
   - Acque libere: distanza/settore (`MS` Sprint ~1 miglio, `MF` Mezzo Fondo ~2,5–3 km, `FO` Fondo ~5 km, `GF` Gran Fondo ≥10 km), divise in Agonisti M/F e Master M/F.
5. **Categoria (`Category`)**
   - Master per fascia d'età quinquennale: `U25`, `M20`, `M25`, `M30`, `M35`, `M40`, `M45`, `M50`, `M55`, `M60`, `M65`, `M70`, `M75`, `M80`, `M85` (e `M90+` dove presenti) × sesso (`M`/`F`). In acque libere presenti anche categorie Agonisti.
6. **Atleta (`Athlete`)**
   - In vasca (`Scheda_indi`): nome completo, anno di nascita, categoria, codice FIN numerico (es. `441009`) o alfanumerico (`LOM005124`), società, cronologia tempi 2023–2027, punteggi Supermaster / Ironmaster / Pinna Alata.
   - In vasca (`RisMani_2019`, `Risindi`, `ClasSupe01`, `Clasxtra01`): nome, anno di nascita (in `RisMani`), società, categoria, tempi e punti.
   - In acque libere (`RisTot2`, `RisMani`, `RisInd3`): nome, codice interno a 10 cifre (`0000508064`, corrispondente al codice FIN con zeri iniziali!), categoria, società, gare disputate, punteggio totale e Grand Prix.
   - **Nota chiave di collegamento**: un atleta presente sia in vasca sia in acque libere è collegabile tramite **codice FIN numerico** (rimuovendo gli zeri iniziali dal codice a 10 cifre di `FONDO`) oppure tramite nome normalizzato + categoria/società.
7. **Risultato (`Result`)**
   - Collega `Atleta` ↔ `Manifestazione` ↔ `Gara` ↔ `Società` ↔ `Categoria`: posizione, tempo (es. `01.20.10` / `10.38.60`), punteggio tabellare FIN (es. `742.95`), stato eventuale (`SQ`, `NP`, `RT`), data e luogo.
8. **Società (`Club`)**
   - Nome società, codice FIN società dove presente (es. `ABR000184` in `NUOTO/STORICO/Class_Soce.html`), codice interno fondo (`detsoc.asp__0000824487.html`), atleti tesserati, punteggi nelle classifiche di società (vasca e acque libere).
9. **Classifica (`Ranking`)**
   - Vasca: Supermaster (`S`), Ironmaster (`I`), Podi (`ClasSupe01_podio`), Classifiche individuali per categoria/gara (`Risindi`), Classifiche Extra (`Clasxtra01`: Pinna Alata `LPA`, Tutto Delfo `TFA`, Tutta Rana `TRA`, Solo Dorso `TDO`, Finalmente Libero `TSL`, Tutto Misto `TMI`, Hamburger Midi `HMI`, Hamburger Maxi `HMA`), Classifiche Società e TopStyle (storico 2014–2026).
   - Acque libere: Classifiche per settore/sesso (`RisTot2` 2026: `FO`, `MF`, `MS`, `GF`), Criterium storici (`Crit-07`..`Crit-14`).
10. **Documento (`Document`)**
    - 329 PDF indicizzabili (locandine, regolamenti, calendari regionali, risultati fuori circuito, classifiche storiche) collegati alla manifestazione tramite il codice nel nome file (es. `CAL/2027A24B.pdf` → manifestazione `A24B` della stagione `2027`).

---

## 3. Qualità dei dati

- **Codifica caratteri**: quasi tutte le pagine HTML usano `ISO-8859-1` / `Windows-1252` (non UTF-8), spesso senza meta charset corretto (alcune dichiarano `ISO-10646` ma contengono byte Latin-1 come `è`, `°`, `à`). Lo script di estrazione dovrà decodificare in `cp1252`/`latin-1` e salvare tutto in **UTF-8**.
- **Markup HTML**: generato con Microsoft FrontPage 4.0 e Classic ASP. Molte classifiche e risultati non usano vere tabelle `<table>`, ma blocchi `<pre>` a colonne fisse separati da spazi e `<br>` (es. `RisMani_2019`, `ClasSupe01`, `Clasxtra01`, `detsoc`), oppure `<table>` prive di `<thead>`/`<th>` e con tag non chiusi (`<tr>` al posto di `</tr>`).
- **Formati numerici e tempi**:
  - Tempi espressi con punti (`01.20.10`, `00.29.91`), apostrofi (`08'39.25` per i tempi base `TB`) o due punti.
  - Punteggi misti tra virgola italiana (`3.996,03`) e punto decimale (`0708.36`).
- **Affidabilità dei PDF**: i 329 PDF sono per lo più locandine eterogenee prodotte dalle singole società (layout liberi, font personalizzati, a volte scansioni). **Decisione**: i PDF vanno **indicizzati** (titolo, data, tipo, ambito, collegamento alla manifestazione) ma **non** sottoposti a parsing tabellare automatico fragile.

---

## 4. Dati mancanti (non inventare)

- **Schede individuali vasca fuori dal Veneto**: disponibili 655 schede (`Scheda_indi`, di cui 654 del GP Veneto recuperate via `finveneto.org` + 1 esempio `LOM005124`). Per gli altri atleti di vasca sono comunque presenti i risultati aggregati in `RisMani_2019`, `Risindi`, `ClasSupe01`, `Clasxtra01` e `STORICO/`.
- **Restanti schede individuali acque libere**: disponibili le 218 schede `RisInd3` dei Top 100/settore; per tutti gli altri ~3.687 atleti del 2026 sono comunque presenti i piazzamenti e punti in `RisTot2` e gli ordini di arrivo nelle 95 gare `RisMani`.
- **Stato iscrizioni in tempo reale**: il vecchio sito non espone un'API di stato iscrizioni; per le gare future useremo le date di scadenza presenti nel blocco *scadenze* di `master.asp.html` calcolando lo stato rispetto alla data di build (o mostrando "Verificare locandina" quando la scadenza non è nota).
- **Endpoint rotti sul server originale**: `SingElab02.asp` e `FONDO/smista.asp` (2016) restituivano `HTTP 500` alla fonte; l'area utenti (login) è esclusa per scelta.

---

## 5. Duplicati e incoerenze rilevati

1. **Varianti grafiche di nomi atleta**: stesso atleta scritto in maiuscolo o Title Case e con doppi spazi tra cognome e nome (es. `ROSSI  ALESSANDRO` vs `Rossi  Alessandro`, `COLOMBO MARCO` vs `Colombo Marco`). In `FONDO` individuati almeno 4 casi diretti + differenze di spaziatura sistematiche.
2. **Varianti di nomi società**: doppi spazi e abbreviazioni incoerenti (`Villa Bonelli  ssd` vs `Villa Bonelli ssd`, `asd` / `a.s.d.` / `ssd arl` / troncamenti a 25 caratteri in `RisMani_2019`, es. `CN PUNTA IMPERATORE SSD S`).
3. **Disallineamento stagioni/anni**:
   - `NUOTO/master.asp` punta alla stagione `2027` (2026/2027), mentre `FONDO/fondo.asp` punta al `2026`.
   - `NUOTO/dynamic/Clasxtra01__*.html` riporta nel titolo `Anno 2023` (il server ASP non ha aggiornato quella query agli anni successivi).
   - `NUOTO/STORICO/2026_Class_Soce 2.html` contiene uno spazio e un `2` nel nome file.
4. **File vuoti**: `NUOTO/dynamic/jq_sk_mani__A26B.html` è di 0 byte (nessun programma gare disponibile alla fonte).
5. **Pagine duplicate in root**: `master.html` e `nuoto.html` in root sono copie identiche di `NUOTO/master.asp.html` — in fase di estrazione si leggerà solo la fonte canonica `NUOTO/master.asp.html`.
