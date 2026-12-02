# PASSO 3 — Report estrazione, validazione `<pre>` e problemi dati

- **Data estrazione**: 2026-12-01 16:44 UTC
- **Atleti normalizzati**: 14060 (di cui 868 con scheda individuale completa; nessun codice FIN esposto nei JSON o negli URL)
- **Società normalizzate**: 891
- **Manifestazioni**: 201
- **Risultati individuali estratti**: 47663 (tutti i tempi convertiti in centesimi interi `timeCs` + stringa `timeRaw`)
- **Classifiche**: 72 (incluse le 16 classifiche `Clasxtra01` marcate esplicitamente come **Archivio 2023**)
- **Documenti PDF indicizzati**: 329

## 1. Validazione parser `<pre>` (5 pagine diverse, 10 righe confrontate con l'originale)

| Fonte | File | Riga originale (raw) | Risultato parsato (JSON) | Esito |
| :--- | :--- | :--- | :--- | :---: |
| RisMani_2019 (vasca) | `NUOTO/dynamic/RisMani_2019__A25B.html` | `1   POLICICCHIO  GIADA                      2007   Acquarè Franciacorta asd      00.34.74  0791.88` | `{"eventCode": "50DO", "category": "M20", "gender": "F", "rank": 1, "name": "POLICICCHIO GIADA", "birthYear": 2007, "club": "Acquarè Franciacorta asd", "timeRaw": "00.34.74", "timeCs": 3474, "points": 791.88, "status": "OK"}` | OK |
| RisMani_2019 (vasca) | `NUOTO/dynamic/RisMani_2019__A25B.html` | `2   MORABITO  CATERINA                      2004   Canottieri Baldesio           00.41.45  0663.69` | `{"eventCode": "50DO", "category": "M20", "gender": "F", "rank": 2, "name": "MORABITO CATERINA", "birthYear": 2004, "club": "Canottieri Baldesio", "timeRaw": "00.41.45", "timeCs": 4145, "points": 663.69, "status": "OK"}` | OK |
| ClasSupe01 (Supermaster) | `NUOTO/dynamic/ClasSupe01__2027_S_M.html` | `SGRILLI  ALICE                        5   4.294,05  4.294,05` | `{"category": "M20", "name": "SGRILLI ALICE", "races": 5, "pointsSuper": 4294.05, "pointsIron": 4294.05}` | OK |
| ClasSupe01 (Supermaster) | `NUOTO/dynamic/ClasSupe01__2027_S_M.html` | `Airoldi  Giulia                       7   4.285,87  5.891,13` | `{"category": "M20", "name": "Airoldi Giulia", "races": 7, "pointsSuper": 4285.87, "pointsIron": 5891.13}` | OK |
| Clasxtra01 (Archivio 2023) | `NUOTO/dynamic/Clasxtra01__TFA_M.html` | `TERZIARI  TOMMASO                2786,67` | `{"category": "M20", "name": "TERZIARI TOMMASO", "points": 2786.67}` | OK |
| Clasxtra01 (Archivio 2023) | `NUOTO/dynamic/Clasxtra01__TFA_M.html` | `SALE  TOMMASO                    2642,02` | `{"category": "M20", "name": "SALE TOMMASO", "points": 2642.02}` | OK |
| FONDO detsoc (Società) | `FONDO/detsoc.asp__0000824487.html` | `1  Buzzi Ferraris  Silvia V       16      16` | `{"sector": "Fondo", "rank": 1, "name": "Buzzi Ferraris Silvia Vanda Angela", "pointsTotal": 16, "pointsPrix": 16}` | OK |
| FONDO detsoc (Società) | `FONDO/detsoc.asp__0000824487.html` | `1  Bellicini  Guido Andrea         7       7` | `{"sector": "Fondo", "rank": 1, "name": "Bellicini Guido Andrea", "pointsTotal": 7, "pointsPrix": 7}` | OK |
| Scheda_indi (Atleta) | `NUOTO/dynamic/atleti/Scheda_indi__2027_441009.html` | `100MI  01.20.10     4°  0733.96  14/12 Rovigo` | `{"season": "2026", "eventCode": "100MI", "timeRaw": "01.20.10", "timeCs": 8010, "poolLength": 25, "rank": 4, "points": 733.96, "date": "2025-12-14", "city": "Rovigo", "status": "OK"}` | OK |
| Scheda_indi (Atleta) | `NUOTO/dynamic/atleti/Scheda_indi__2027_441009.html` | `100MI  01.19.13     5°  0742.95  22/03 Padova` | `{"season": "2026", "eventCode": "100MI", "timeRaw": "01.19.13", "timeCs": 7913, "poolLength": 25, "rank": 5, "points": 742.95, "date": "2026-03-22", "city": "Padova", "status": "OK"}` | OK |

## 2. Anomalie e dati mancanti rilevati alla fonte (non inventati)

Totale segnalazioni dirette: **1**

- `NUOTO/dynamic/Clasxtra01__*.html`: il server originale restituisce dati fermi all'**Anno 2023** → esposti come **Archivio 2023** con badge ben visibile.
- `FONDO/smista.asp` (2016) e `NUOTO/RISINDI/SingElab02.asp`: restituivano `HTTP 500` alla fonte → assenti.
- Regione geografica delle manifestazioni: non presente come campo esplicito nelle righe calendario originali → lasciata `null` dove non deducibile in modo certo.
- Stato iscrizioni: calcolato dalle date scadenza di `NUOTO/master.asp.html` rispetto allo snapshot `2026-12-01`, oppure `da-verificare` dove assente.

- File vuoto alla fonte: `NUOTO/dynamic/jq_sk_mani__A26B.html` (0 byte)
