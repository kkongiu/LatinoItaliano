# L07 — Lotto B e costruzione automatizzata da manifest
12 dicembre 2026, 10:20 CET (log CI). Ramo experiment/l06-sense-evidence; nessun merge in main.
## Risultato verificato
CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48957079185, job 150577488104 riuscito. 4/4 test, build SQLite, gate rilascio, confronto candidati riusciti. Lotto B: 100 nuove chiavi editoriali scelte manualmente, 101 identità (due occido), 216 gruppi di significato originali in italiano. Totale 300 chiavi, 317 identità, 793 gruppi, 793 task. Nessuna accezione approvata; contenuti non esaustivi. Manifest A/B fissa percorso, SHA256, conteggi e omonimie. Nuovo build_expansion_manifest.py controlla collisioni fra lotti, provenienza dichiarata originale, assenza di stati reviewed o locator approvati, integrità e FK; conserva i fingerprint e i task di tutti i lotti precedenti; usa directory privata sullo stesso filesystem e hard-link senza sovrascrittura. Test comparativo con vecchio costruttore A. Nessuna modifica dell'app, nessun DB pubblicato.
## Queue automatica
expansion_review_queue.py rigenera DB da manifest, acquisisce snapshot LS e Kaikki fissati; interrompe in caso di checksum diverso. Indici per fonte distinti; riferimenti a chiave e candidati a livello di singolo sense locator. Probe italiana: almeno una parola esatta di almeno quattro lettere, esclusi stopword selezionati; non è corrispondenza semantica, può dare falsi positivi e negativi, non identifica categoria/omonimo. Non è verifica filologica. Coda con priorità esclusiva: prima identità ambigua, poi assenza di candidato Kaikki, poi nessuna corrispondenza esatta, altrimenti confronto candidato.
| Lotto | Task | Con LS | Con Kaikki | Probe esatta | Ambiguità |
|---|---:|---:|---:|---:|---:|
| Pilota |345|345|308|194|58|
| A |232|232|166|128|16|
| B |216|214|135|89|3|
| Totale |793|791|609|411|77|
Priorità complessive: 356 confronto candidato, 184 senza probe esatta, 176 senza candidato italiano (184 task totali senza Kaikki, 8 prioritizzati come omonimia), 77 identità ambigua. 41848 locator LS, 1118 Kaikki; non sono riferimenti già assegnati semanticamente. SHA LS 421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c, Kaikki 1f2c6ebea4aa569057a5d2ff53906d74c3d47eeeae10f31021acfa2fff9d713d. Tutti i pacchetti temporanei, no esportazione source payload, zero evidenze approvate, zero sense reviewed.
## Limiti e prossimo
L'automazione riguarda build, integrità e priorità di revisione; la redazione delle definizioni resta originale e non automatizzata da fonti. 300 bozze non equivalgono a 300 voci complete/validate. Non ancora misurata la copertura corpus del lotto B o la sua intersezione con inventario prioritario; prossimo intervento: generalizzare il pianificatore a tutti i lotti, scegliere i candidati rimanenti ad alta frequenza, aggiungere controlli di paradigma e lacune per singola identità. Validazione indipendente, gate L06/L07 e diritti aperti. Nessun uso Olivetti, nessun training.
