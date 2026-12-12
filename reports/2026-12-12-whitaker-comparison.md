# L08 — Confronto Whitaker e LEMLAT sul campione frequente
12 dicembre 2026, 09:37 CET. Ramo experiment/l08-morphology-comparison, nessun merge in main.
CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48953192505, job 150565011145: quattro test e benchmark riusciti. Port Python blagae/whitakers_words al commit 7e92275f28998c68926a90c928e48ef69016ca39, sorgenti e dati ottenuti in directory temporanea, generazione moduli e SQLite (24.403.968 byte, 6,619 s CI). Parser file-based con filtri di default; ricostruzione conservativa della forma di dizionario per nomi, aggettivi, verbi e categorie invarianti CONJ/PREP/INTERJ. Nessuna attribuzione di una radice arbitraria a un lemma. Pronomi, numerali, avverbi e forme uniche senza ricostruzione sono ancora lacune del nostro adattatore. Zero eccezioni sulle 3000 forme, 2757 riconosciute, 2522 con almeno una chiave ricostruita, 5306 analisi, 11467 nodi di flessione, 4072 analisi con lemma ricostruito, 1234 senza, 451 analisi con enclitica. 6/7 controlli del lemma atteso (sunt non ricostruito; non affermare che il motore non riconosca la forma). Elaborazione 0,180 s dopo inizializzazione, non misura mobile né confronto di velocità omogeneo con LEMLAT via MariaDB e isolamento crash.
## Confronto
Stesso campione di 24114 occorrenze, 3000 tipi ASCII frequenti, UD r2.17, identici checksum di corpus, LS, Kaikki e formario generato al test LEMLAT. Il port non rappresenta necessariamente l'accuratezza del motore Ada originale. Nessun addestramento.
| Corpus | Token | Base gold recalled | Base+Whitaker | Base+LEMLAT |
|---|---:|---:|---:|---:|
| CIRCSE |7445|6644|7088|7210|
| PROIEL |10695|9643|10264|10386|
| Perseus |5974|5326|5705|5759|
| Totale |24114|21613|23057|23355|
| Recall (%) | |89.628|95.617|96.852|
| Token con >1 chiave candidata | |10482|12080|17449|
Incrementi vs base Whitaker 1444, LEMLAT 1742. Non sommare gli incrementi: sovrapposizione ignota. Ambiguità baseline 43.47%, Whitaker 50.10%, LEMLAT 72.36%. Analisi/tag grammaticali non confrontabili direttamente come quantità o accuratezza (schema e granularità diversi). Nessun errore del parser Whitaker sul campione, non prova di assenza di bug. LEMLAT 110 tipi falliti singolarmente e 351 crash complessivi, recupero diagnostico non fix.
## Decisione sperimentale
Priorità al perfezionamento della ricostruzione Whitaker (forme uniche, avverbi, pronomi; prove controllate) e al confronto in memoria di unione e cascata: base, base+W, base+L, unione, fallback L sui soli casi senza risultati (misurare perdita di recall in forme già coperte ma errate). Benchmark su tutto il corpus e gold tratti; poi eventuale precomputazione separata e lookup offline. Non fondere in archivio persistente licenze diverse; nessun export di sorgenti o dati, nessuna distribuzione, L06/L08 e diritti aperti. Riferimento LEMLAT reports/2026-12-12-lemlat-benchmark.md.
