# L08 — Confronto di nove politiche morfologiche e contratto offline
12 dicembre 2026, dopo le 09:40 CET. Ramo experiment/l08-morphology-comparison. Nessun merge in main.

## Benchmark verificato
CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48953643405, job 150566453259 completato con successo. Quattro test di policy. Stesso campione di 3000 tipi ASCII frequenti e 24114 occorrenze UD r2.17 (CIRCSE 7445, PROIEL 10695, Perseus 5974); nessun addestramento. Motori upstream e fonti fissati come nei precedenti report; esecuzione congiunta in memoria. 2867 tipi riconosciuti da LEMLAT, 110 tipi falliti, 374 occorrenze fallite mantenute nel denominatore, 351 crash incluse suddivisioni, 506 chiamate. Whitaker 2757 tipi riconosciuti, 2522 con headword ricostruito, zero eccezioni. Non distribuire i motori o i dati.

| Strategia | Gold richiamati | Recall | Occorrenze con >1 chiave | Candidati medi/token |
|---|---:|---:|---:|---:|
| Base | 21613 | 89.628% | 43.47% | 1.776 |
| Base + Whitaker | 23057 | 95.617% | 50.10% | 1.972 |
| Base + LEMLAT | 23355 | 96.852% | 72.36% | 2.695 |
| Unione | 23638 | 98.026% | 73.45% | 2.763 |
| Fallback solo se vuoto | 23210 | 96.251% | 50.43% | 1.983 |
| Fallback su disaccordo | 23471 | 97.333% | 56.32% | 2.221 |
| Consensus top1 | 20363 | 84.445% | 0.00% | 0.997 |
| Consensus top3 | 23344 | 96.807% | 73.45% | 2.163 |
| Consensus top5 | 23602 | 97.877% | 73.45% | 2.551 |

Copertura qualsiasi candidato dell'unione 24041/24114 (99.697%); non confonderla con recall. Sulle 2501 mancanze della base: entrambe 1161, solo Whitaker 283, solo LEMLAT 581, nessuna 476. Unione +2025 occorrenze; fallback per solo risultato vuoto perde 428 rispetto all'unione, fallback su disaccordo perde 167. Quest'ultimo usa LEMLAT quando base o W vuoti oppure nessuna intersezione fra base e W. Non usare il gold per il ranking.
Ranking con voto per famiglia base/W/L, preferenza base/W come spareggio e ordine lessicale finale. Le fonti possono essere correlate: non è una probabilità. Top5 evidenzia 23602/23638 recuperi dell'unione (36 in coda), ma top1 20363/24114; nessuna selezione automatica sicura. Max 29 chiavi per token nell'unione. Preferire unione completa con ordinamento, visualizzazione progressiva e accesso a tutte le alternative; non perdere risultati in nome della semplicità. Il 98% è superato soltanto sul campione frequente già ispezionato; non sull'intero corpus, né per analisi grammaticale completa. Chiavi normalizzate non identificano univocamente omonimi o voci italiane validate.

## Implementazione di riferimento offline
pipeline/morphology_lookup_contract.py: SQLite distinti letti in sola lettura, schema fixture, chiavi raggruppate solo in memoria, identità e provenance per fonte, snapshot espliciti, nessuna fusione semantica, ordine deterministico, stati di disponibilità e incongruenza. Cinque test sintetici: omonimi conservati, assenza/ignoto distinti, snapshot errato, chiave non coerente, nessun troncamento. CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48953865581 job 150567175004 riuscito. Non è verifica giuridica, non è ancora codice Flutter né misura sul tablet. docs/morphology-offline-contract.md definisce vincoli e verifiche. Nessuna modifica dell'app o pubblicazione di dati.

## Prossimo
Benchmark esteso oltre i 3000 tipi su opere non usate per sviluppo; distinguere richiamo lemma, identità, tratti e copertura delle voci italiane; migliorare ranking senza sacrificare alternative. Precomputare fonti in archivi separati solo dopo autorizzazione, misurare latenza e RAM fisiche. Il difetto di memoria LEMLAT non è risolto. Gate editoriali e licenze aperti. Rete neurale sospesa.
