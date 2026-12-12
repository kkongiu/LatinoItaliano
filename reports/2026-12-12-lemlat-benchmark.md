# L08 — LEMLAT: benchmark completato con isolamento dei crash
12 dicembre 2026, 09:34 CET. Ramo experiment/l08-morphology-comparison. Nessun merge in main.
CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48952747901, job 150563569457, esito positivo. Tre test parser/isolamento; client GCC ricompilato contro connettore moderno dal commit e8328948fb4b9b73b625aeda3639137c5e49a1ff. Patch temporanee dei buffer SQL sovrapposti in tabLES_dtn.c, tabSF.c, sillib.c; nessun binario o sorgente upstream modificato distribuito. Database MariaDB temporaneo locale al runner.
Smoke: 21/21 forme riconosciute, 7/7 controlli lemma, 54 analisi, 63 nodi lemma con id, 118 codici di sette caratteri.
Benchmark: 3000 tipi ASCII più frequenti nei test UD r2.17 già ispezionati; 24114 occorrenze. 2867 tipi con analisi, 110 tipi isolati per abort/segfault, 23 senza risultati. 506 invocazioni, 351 crash inclusi tentativi su gruppi; 97,271 s su CI, non misura mobile. 7179 nodi analisi, 7988 nodi lemma con ID, 16930 codici flessionali di 7 caratteri tutti strutturalmente decodificabili dal codebook. I fallimenti singoli rimangono nel denominatore e nessun output parziale viene usato.
| Corpus | Token | Baseline corretti | +LEMLAT corretti | Incremento |
|---|---:|---:|---:|---:|
| CIRCSE |7445|6644|7210|566|
| PROIEL |10695|9643|10386|743|
| Perseus |5974|5326|5759|433|
| Totale |24114|21613|23355|1742|
Recall normalizzato 89.628% → 96.852% (+7.224 pp). Ambiguità 10482/24114 → 17449/24114, un costo importante. LEMLAT isolato ha 21250 occorrenze con lemma gold fra i candidati (6420+9673+5157). Copertura combinata 23954/24114 (7401+10640+5913). 374 occorrenze di tipi falliti; non esclusi. Le fonti si consultano separatamente e si confrontano soltanto in memoria; nessun dato esterno pubblicato.
Decisione: mantenere come possibile precomputazione offline, NON includere il motore nel tablet. Il recupero dei crash è una diagnostica, non una correzione di sicurezza o stabilità. Risultato sui tipi frequenti non estendibile a tutto il corpus. Richiamo del lemma non accuratezza del tagging, non analisi contestuale. Separare licenze; validazione editoriale e diritti aperti. Prossimo confronto Whitaker sul medesimo campione, poi benchmark esteso e verifica dei tratti grammaticali. Nessun addestramento.
