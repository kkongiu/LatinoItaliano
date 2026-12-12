# Fabbrica lessicografica — 12 dicembre 2026

## Baseline verificata
B070-A: 4.503 chiavi, 4.528 voci, 5.998 accezioni, 106.265 analisi, 72.500 forme distinte; 15 associazioni d'autore. Nessuna revisione indipendente certificata.

## Separare le cadenze
- Lotti originali append-only: build SQLite unica per commit, test sullo stesso file e audit editoriale bloccante. Non ricompilare la PWA per ogni lotto. Conservare identificativi, accezioni, esempi e metadati esistenti.
- Inventario generato dal database (non rilettura di 17 file per ogni lotto), coda di parole non riconosciute ordinate per frequenza su opere di sviluppo già utilizzate. Download concorrente, hash verificati; nessun dizionario esterno acquisito. I suggerimenti di radice sono solo ipotesi da controllare. Non confondere parole flesse, varianti, abbreviazioni e lemmi.
- Preparazione PWA quando cambia app/**, su richiesta manuale o aggiornamento del marker release/pwa-build.json. Il workflow produce artefatti testati, non tenta la configurazione Pages non disponibile. La pubblicazione da ramo rimane una fase distinta e autorizzata.
- Cinque workflow storici non partono più per app/**; test nativi su richiesta o quando cambiano le relative componenti. Nessun gate editoriale rimosso.

## Prossimi incrementi
Obiettivo diretto V3: inventario di 50.000 chiavi lessicali normalizzate distinte, con identità omonime conteggiate a parte. 5.000, 15.000 e 30.000 sono checkpoint di prestazione, non limiti di produzione. Generazione, controllo automatico, revisione indipendente e pubblicazione avanzano separatamente. Le fonti esterne non approvate possono essere studiate in staging autorizzato ma non incluse in repository pubblico o pacchetto PWA. Vedi reports/2026-12-12-b070-license-audit-v3.md. Prima risolvere copertura morfologica delle parole più frequenti. Generare bozze in batch con schema, paradigmi dichiarati, identificativi immutabili, deduplicazione e revisione. Riservare una nuova valutazione su opere indipendenti mai usate nella coda. Risorse lessicografiche esterne restano sospese fino ad approvazione delle licenze; nessuna ingestione di Olivetti.
## Misure
Tempo per 1.000 voci: separare generazione editoriale, preflight, append, audit, build, browser test, deploy. Confrontare output logico di append veloce con riferimento storico. Misurare errori di paradigma e senso su campioni stratificati; non usare il numero di voci come indicatore di correttezza.
## Performance del client: da misurare
Ricerca refusi attuale O(N) con trasferimento delle righe, ricerca inversa scansione accezioni. Obiettivi: indicizzazione dei refusi a distanza 1, filtro per lunghezza, ricerca inversa indicizzata conservando comportamento; misure p50/p95/p99 su iPad reale, picco RAM e cache. PWA ora carica SQLite in memoria: dimensione del database e costo del primo avvio dovranno essere misurati prima di 50.000 lemmi. Separare pacchetto shell e aggiornamenti lessicali versionati, cache dei file invariati con hash e attivazione atomica. Non cambiare architettura offline senza test di aggiornamento da B070-A e rollback. 

## Authoring compatto
`pipeline/compact_lexicon.py` trasforma un TSV di otto colonne (lemma, classe, radice, perfetto, supino, POS esplicito, paradigma esplicito, glosse) in un lotto JSON originale. Campi deducibili da una classe dichiarata possono restare vuoti; casi speciali e paradigmi non regolari richiedono dati espliciti. `--inventory-db` è obbligatorio per i nuovi lotti, così le collisioni sono respinte prima della build. L'encoder verifica il round-trip del lotto B070-A esistente senza alterarlo. I lotti pubblicati sono immutabili; usare un prefisso univoco e aggiungere un nuovo file, mai inserire righe in un lotto precedente.
