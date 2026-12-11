# Profili didattici contestuali — 11 dicembre 2026

## Requisito
Profilo facoltativo e modificabile offline per indirizzo scolastico (inizialmente classico, scientifico ordinario, scienze umane con latino, altro/studio autonomo) e anno 1–5. Nessun account, diagnosi, nome della scuola o identificativo dello studente richiesto. Eventuale denominazione dell'istituto o programma del docente inseriti localmente, facoltativi; nessuna interrogazione di anagrafi online. Il profilo influenza ordine, suggerimenti, esempi e profondità delle spiegazioni, non la disponibilità delle voci o degli strumenti. Modalità neutra/tradizionale immediatamente accessibile e reset del profilo.

## Dati e fonti
Indicazioni nazionali e programmi pubblicati/riutilizzabili sono riferimenti da verificare nella versione vigente; D.M. 211/2010 (https://www.normattiva.it/atto/caricaDettaglioAtto?atto.codiceRedazionale=010G0232&atto.dataPubblicazioneGazzetta=2010-12-14) come punto di partenza. Non attribuire a una singola classe un programma nazionale rigido: i riferimenti sono spesso per biennio e possono variare per istituto/docente. Profili per anno sono proposte editoriali, con fonti, revisione e versioni, personalizzabili tramite argomenti effettivamente svolti. Distinguere indirizzi/opzioni senza latino obbligatorio. Nessuna copia di manuali scolastici proprietari.

## L04 schema aggiuntivo
- curriculum_profile(id, track_code, year, version, source_ref, review_status)
- grammar_topic(id, code, label_it, prerequisite)
- profile_topic(profile_id, topic_id, priority, rationale, source_ref, review_status)
- sense_topic(sense_id, topic_id, relevance, evidence, review_status)
- example_topic(example_id, topic_id, relevance, evidence, review_status)
- corpus_frequency(entity_id, corpus_id, count, denominator, corpus_version): usare statistiche reali e distinguere lemma da accezione; non inferire frequenze semantiche da frequenze del lemma.
- preferenze profilo e temi attivi in DB locale separato; nessun dato remoto.
- metadati didattici distinti dai contenuti filologici; nessuna etichetta prodotta automaticamente è considerata validata.

## L09 ranking
Ordine deterministico: corrispondenza esatta prima di prefisso/refuso; non retrocedere un lemma esatto in favore di una parola solo didatticamente frequente. Per risultati equivalenti usare pertinenza grammaticale dei temi attivi, profilo, frequenza di corpus dove pertinente e priorità editoriale, con fallback neutro. Conservare omonimi e analisi ambigue. Per accezioni della stessa voce proporre riquadro iniziale «Più pertinenti al tuo percorso», mantenendo identica numerazione, ordine e gerarchia canonica nella vista integrale. L'utente deve poter vedere tutte le alternative in un tocco. Non dichiarare una traduzione corretta senza contesto testuale. Nessuna traduzione automatica delle versioni. Mostrare motivazione breve (es. «Stai studiando le subordinate temporali»); nessun dato sufficiente => non personalizzare arbitrariamente.

## L12–L15 UI
Onboarding facoltativo con indirizzo, anno, argomenti in corso, livello di spiegazione. Possibilità di selezionare autore/argomento quando utile, cambiare anno e disattivare profilo. Esempi e reggenze pertinenti, abbreviazioni spiegate, suggerimenti di ripasso facoltativi, nessuna notifica o blocco. Tutte le impostazioni di accessibilità indipendenti dal profilo e sempre disponibili. Design senza etichettare le diagnosi.

## Test L10/L18
- Profilo neutro, scientifico II, classico IV; stesso insieme di lemmi, accezioni, paradigmi e strumenti.
- Ricerca di cum, ut, fero, peto, rosae: esatto prima dei refusi; ambiguità intatte; motivazione del suggerimento; nessun risultato nascosto.
- Cambio profilo/anno/argomenti offline, ripristino neutro, persistenza dopo riavvio.
- Confrontare con docenti e studenti volontari tempo di reperimento, errori di scelta di accezione, passaggi e affaticamento; nessuna raccolta di diagnosi o dati identificativi.
- Validare le mappe didattiche e i corpora prima di dichiarare la pertinenza per un anno specifico.

Stato: specifica approvata come requisito di progetto; schema e ranking ancora da implementare. Scelte di dettaglio editoriali e fonti curricolari da validare. Nessun programma di singola scuola acquisito.
