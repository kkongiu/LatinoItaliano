# L06/L08 — Staging multilicenza di LatinWordNet, Whitaker e LEMLAT
12 dicembre 2026, 08:27 CET. Ramo experiment/l06-multisource-staging, base main 541513dbc6a02c41e68f6abfb4df87553445d543 (politica multilicenza presente).
CI iniziale: https://github.com/kkongiu/LatinoItaliano/actions/runs/48946934023; CI indicizzazione finale: https://github.com/kkongiu/LatinoItaliano/actions/runs/48947026055, job 150545166690 completato con successo, sei test parser, import reale e controlli integrità.
## Implementazione
pipeline/stage_lexical_sources.py acquisisce sette file a commit e SHA256 fissati, rifiuta snapshot inattesi, interpreta solo i valori degli INSERT ammessi (nessuna esecuzione dei dump SQL). Quattro SQLite autonomi, provenienza per file, stato pending, marker SOURCE_STAGING_ONLY. Nessun dato grezzo, DB o modello esportato in CI. Il join WordNet è temporaneo e read-only; non crea una banca dati derivata mista su disco. Gli indici normalizzati non sostituiscono le identità originali. Licenze dichiarate sono candidate, non clearance.
| Componente | Righe / chiavi | Byte finali |
|---|---|---:|
| LatinWordNet (SA) | 25.904 record lemma/synset | 2.895.872 |
| MultiWordNet italiano (BY) | 38.741 synset | 8.052.736 |
| Whitaker (permissiva originale da verificare) | 39.338 righe DICTLINE, 1.247 continuazioni, 90.970 riferimenti a radici, 48.460 chiavi normalizzate di radice | 9.756.672 |
| LEMLAT (NC-SA) | 134.045 righe lemmario, 127.631 chiavi normalizzate, 97/100 pilota | 27.758.592 |
Totale 48.463.872 byte (~48,5 MB decimali) dopo indicizzazione; prima 43.438.080 byte. Non stima finale app. Tutti integrity_check ok e FK check senza errori.
## Risultati WordNet
9.046 chiavi latine non frase con parole italiane via ID concetto; 61.464 coppie distinte chiave/parola, 78.255 collegamenti forma originale/POS/synset/parola, 4 chiavi con collisioni di normalizzazione. 70/100 pilota. Ricerca inversa: parità del conteggio coppie, non precisione semantica. GAP!/PSEUDOGAP! esclusi dai candidati lessicali; gloss e phraset conservati nello staging italiano, non uniti ai testi latini. Nessun senso italiano validato.
## Risultati morfologici
Whitaker: 2.374 righe INFLECTS, 222 UNIQUES, 1.200 ADDONS (conteggi non vuoti incluse righe non regole). Conservazione posizioni, radici e codici, nessuna generazione di forme validata. LEMLAT: lessario 157.058, cod_morf e cod_morf_it 99 ciascuno, forme_ecc 12.578, lemma_ending 374, analysis 4.741 righe e 2.206 chiavi di superficie indicizzate; formario vuoto nel dump acquisito. Nessuna decodifica dei codici morfologici o ricostruzione delle forme, 97/100 copertura per chiave di lemma non accuratezza. Non sommare queste chiavi come lemmi del dizionario italiano.
## Riproduzione
```sh
python3 -m unittest discover -s pipeline -p test_stage_lexical_sources.py -v
python3 pipeline/stage_lexical_sources.py --report reports/local/multisource-staging.json
```
Per conservare localmente i DB di staging (solo uso consentito dalle licenze, nessun upload): aggiungere --staging-dir build/source-staging, nuova directory ignorata da git. CI verificata in modalità temporanea, non testata la modalità di persistenza opzionale. Non approvare o forzare add dei file. I gate di distribuzione restano bloccati.
## Prossimo
Usare i candidati WordNet nella coda editoriale via lookup read-only con provenienza e senza fusione di licenze; rivedere i 100 lemmi a partire da ius, peto, virtus. Decodificare e verificare LEMLAT e Whitaker contro morfologia esistente e corpora, preservare omonimie; verificare diritti snapshot e canali prima di ogni release. Nessun merge in main, nessun addestramento. L06 non superato.
