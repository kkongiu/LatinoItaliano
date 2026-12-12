# L08 — Corpus completi e adattatore pronominale Whitaker v3
12 dicembre 2026, 09:58 CET (timestamp CI); ramo isolato experiment/l08-morphology-comparison. Nessun merge in main.
## Benchmark full con v1
CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48954315588, job development 150568609480 e UDante 150568609667 entrambi riusciti. Tre corpus sviluppo: 34341 token, 12310 chiavi distinte, 12262 idonee al motore, 48 non idonee (48 token). LEMLAT: 11383 tipi riconosciuti, 712 tipi falliti, 993 occorrenze fallite mantenute, 1809 crash inclusi retry, 2290 chiamate, 337,345 s CI; 58289 codici flessionali decodificabili strutturalmente. Nessuna correzione della sicurezza della memoria.
| Politica | Gold richiamati /34341 | Recall |
|---|---:|---:|
| Base | 29159 | 84.910% |
| Base+W1 | 32018 | 93.235% |
| Base+L | 32670 | 95.134% |
| Unione | 33295 | 96.954% |
| Fallback vuoto | 32656 | 95.093% |
| Fallback disaccordo | 33079 | 96.325% |
| Top1 | 28536 | 83.096% |
| Top3 | 32933 | 95.900% |
| Top5 | 33246 | 96.811% |
Unione: 34042 occorrenze con qualsiasi candidato, 23852 ambigue. 4136 recuperi in più: 2234 entrambe le fonti, 625 solo W1, 1277 solo L; 1046 ancora errate o mancanti. Frequenti 23638/24114; meno frequenti ASCII 9657/10179; non elaborabili 0/48. Top5 evidenzia 33246 su 33295 recuperi; alternative sempre accessibili. UDante completo 10031/11457, riportato nel checkpoint precedente.
## Whitaker v3
Nuovo whitaker_adapter.py conserva v1/v2, aggiunge v3 con 21 forme pronominali di dizionario scelte a priori, non estratte dal gold. Indicizza solo ID lessicali PRON non nulli, analisi non enclitiche e superficie esatta con caso nominativo (sui genitivo e se acc/abl); nessuna fusione per radice. 14 forme-ancora riscontrate, 43 ID, 3 ID con più ancore; ambiguità preservate. Possibili errori upstream, nessuna validazione filologica indipendente. Due test sintetici superati. Benchmark rapido senza LEMLAT su quattro corpora completi, stessa acquisizione e campione 45798 token, 14992 tipi idonei, 11052 riconosciuti, zero eccezioni catturate. CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48955077334, job 150571087908.
| Versione | Solo W gold | Base+W gold | Base+W recall | Joint grammaticale /33909 |
|---|---:|---:|---:|---:|
| v1 | 30396 | 41414 | 90.428% | 18488 (54.522%) |
| v2 | 33644 | 41516 | 90.650% | 20066 (59.176%) |
| v3 | 36960 | 41665 | 90.976% | 22006 (64.897%) |
Solo W: 66.370%→80.702%. Incremento v3 rispetto a v2 +3316 solo W, ma +149 nella combinazione con base. Rispetto a v1 +251 base+W. PRON: solo W 130→442→2831/3237; base+W 2931→2931→3074. DET: solo W 1244→1244→2144/2751. Joint selezionato v3 22006/33909, condizionato al lemma 22006/26751. Tempo e aspetto non mappati, POS non richiesto per joint, nessuna accuratezza contestuale. Ambiguità base+W: 19707→19766→19888.
Residui base+W3 (non unione con LEMLAT): NOUN 1001, VERB 678, ADJ 666, PROPN 493, X 349. PROPN recall 817/1310. Non ottimizzare sui gold, approfondire dizionario e paradigmi dei nomi propri e rare; benchmark esterno di latino classico ancora da costruire. 
## Integrazione sperimentale
Nuova opzione --compare-adapters con --compare-policies nel client e motore benchmark: esegue LEMLAT una sola volta per corpus, riusa candidati per confrontare W1/W2/W3, impone equivalenza v1 al vecchio adattatore, riporta breakdown per POS. CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48955238090 in corso all'ultimo controllo. Non sommare i guadagni W3 al risultato LEMLAT: sovrapposizione ignota. Nessun dataset misto persistente, nessuna pubblicazione di dati o cambiamento app, diritti e gate L06/L08 aperti. Rete neurale sospesa.
