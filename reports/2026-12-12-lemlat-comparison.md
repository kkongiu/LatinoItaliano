# L08 — LEMLAT, decodifica e recall del lemma
12 dicembre 2026, 09:09 CET. Ramo isolato experiment/l08-morphology-comparison, nessun merge in main.

## Esito verificato
CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48950694127, job 150556924212, 3/3 test, acquisizione e benchmark riusciti.

- 99 coppie posizione/codice univoche nel codebook italiano; 4.741/4.741 righe decodificabili strutturalmente, TUTTE con codice di tre caratteri (lessicale); zero righe con codici di 7 o 10 caratteri. Non abbiamo ancora le analisi complete caso, numero, tempo, modo, ecc.
- 2.376/4.741 righe con n_id riscontrato in lemmario, 2.067 con corrispondenza anche di chiave lemma, codlem e gen; 120 righe con id ambiguo. Non fondere automaticamente le identità; necessaria indagine sulla semantica dei campi, sulle varianti e sui lemmi iper/ipo.
- 2.206 chiavi di superficie, 1.362 con più chiavi di lemma. I dati della tabella analysis non sono un generatore completo.

## Benchmark lemma (UD r2.17)
Token con id intero, lemma non mancante, escluse PUNCT/SYM/UPOS mancante. Match normalizzato i/j, u/v, diacritici e legature. Baseline: headword diretto LS + Kaikki form_of + formario generato con chiavi LS; aggiunta sperimentale dei candidati espliciti LEMLAT, anche senza n_id riscontrato, solo in memoria.

| Corpus | Token | Recall baseline | Recall + LEMLAT | Incremento token |
|---|---:|---:|---:|---:|
| CIRCSE |11130|9453|9456|3|
| PROIEL |14091|12107|12112|5|
| Perseus |9120|7599|7606|7|
| Totale |34341|29159|29174|15|

Recall complessivo 84.910% → 84.954%, +0.044 punti percentuali; copertura LEMLAT isolato 191 token, lemma gold presente in 189. Ambiguità complessiva 12520→12600 token. Nessuna selezione contestuale, nessuna misura completa di morfologia, nessuna approvazione alla distribuzione. Il campione test è già stato ispezionato in precedenza, non è indipendente; qui non si rimuove overlap con train perché non c'è addestramento. I denominatori differiscono dal precedente baseline UD con esclusione delle sovrapposizioni. Non confrontare direttamente i risultati percentuali con quel baseline.

## Decisione
Non integrare in release la piccola tabella analysis come fonte primaria: il beneficio misurato è marginale e mancano codici flessionali completi. Esaminare in modo separato la generazione morfologica effettiva LEMLAT e le risorse Whitaker, confrontando recall, ambiguità e accuratezza su casi annotati. Nessun addestramento. Mantenere separati componenti NC, SA e permissivi. Olivetti escluso da acquisizione e benchmark. L06 e gate licenze restano aperti.
