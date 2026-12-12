# Roadmap L01–L20 — 11 dicembre 2026, 22:00 CET

Sostituisce la roadmap preliminare L01–L07. La issue #1 resta il punto di partenza L01; i suoi compiti di acquisizione e misurazione confluiscono in L02–L03. Nessuna milestone dichiarata completata.

## Vincoli
Tablet Android e iPad; Flutter/Dart, SQLite locale, pipeline Python; primo avvio offline dopo installazione; nessun account o servizio necessario; niente traduzione automatica delle versioni. Castiglioni–Mariotti come riferimento qualitativo, non fonte da copiare. Accessibilità DSA/ADHD integrata fin dall'inizio. Nessuna modalità verifica restrittiva, PIN, blocco di app o disabilitazione forzata delle funzioni; eventuale vista essenziale liberamente reversibile, tutti gli strumenti disponibili. Le regole di uso scolastico restano alla scuola.

| ID | Lavoro | Criterio di completamento |
|---|---|---|
| L01 | Audit fonti e licenze | Registro fonti con condizioni di redistribuzione e attribuzione; esclusione di materiali incerti |
| L02 | Acquisizione riproducibile | Manifest con versioni, URL, checksum, script di acquisizione; niente file non autorizzati |
| L03 | Analisi comparativa | Conteggi distinti lemmi/forme/omografie, accezioni italiane e citazioni; report sui 10 lemmi difficili |
| L04 | Schema SQLite | Schema versionato, vincoli e test; lemma, paradigma, reggenze, accezioni gerarchiche, esempi bilingui, fonti, abbreviazioni, indici separati |
| L05 | Importatori Python | Import ripetibile, normalizzazione conservativa, test e report degli scarti |
| L06 | Pilota 100 lemmi | Campione stratificato e revisione linguistica; rubriche per significati, grammatica, esempi, citazioni e provenienza |
| L07 | Estensione | Lotti versionati con revisione e indicatori di copertura; target indicativo 50.000 lemmi e 150.000 accezioni, non garanzia |
| L08 | Morfologia | Forme flesse indicizzate o generate localmente; ambiguità conservate, paradigmi verificati |
| L09 | Ricerca locale | Esatta, prefissi, refusi, varianti i/j u/v, ricerca inversa italiana; mai autocorrezione silenziosa |
| L10 | Benchmark linguistico | Campioni separati da sviluppo su Cesare, Cicerone, Virgilio e Livio; copertura e accuratezza documentate |
| L11 | Scaffold Flutter | Build Android e iPadOS, DB incluso, CI e test unitari; avvio offline dopo installazione |
| L12 | Consultazione | Layout tablet adattivo, viste essenziale e completa, navigazione semantica, citazioni e ricerca inversa |
| L13 | Accessibilità | Font, spaziatura, contrasto, righello, concentrazione, zoom, TalkBack/VoiceOver, tastiera e touch |
| L14 | Lettura assistita | Audio italiano locale verificato; latino solo se qualità e licenza adeguate; evidenziazione dove tecnicamente disponibile |
| L15 | Strumenti didattici | Paradigmi, segnalibri, cronologia locale; flashcard opzionali; nessun blocco in vista essenziale |
| L16 | Prestazioni | Misure su dispositivi reali, p95 ricerca <=200 ms e budget DB indicativo <=250 MB; preservare qualità |
| L17 | Controllo lessicografico | Test di regressione e campionamento indipendente; pubblicare errori e copertura, non dichiarare equivalenza a IL senza evidenze |
| L18 | Usabilità | Test volontari con studenti/docenti, tutela minori e consenso; successo, errori, passaggi, affaticamento e facilità di ripresa |
| L19 | Beta | Build firmate installate su Android e iPad reali; primo avvio in modalità aereo; test regressioni |
| L20 | Release 1.0 | Pacchetti, licenze e attribuzioni offline, guida, changelog, DB versionato, aggiornamenti senza perdita preferenze |

## Requisito trasversale: profili didattici

Vedi [profili didattici](educational-profiles.md). Integrare in L04 metadati didattici e fonti curricolari versionate; L06 etichettatura pilota; L09 ranking contestuale deterministico senza nascondere risultati; L10 test invarianti di copertura; L12–L15 selezione indirizzo, anno, argomenti, esempi e ripasso offline; L18 validazione con docenti e studenti. Nessuna modalità restrittiva, nessuna anagrafica obbligatoria. I profili per singolo anno sono proposte da validare, non programmi nazionali rigidi.

## Gate e parallelismo
L01–L03 prima della scelta delle fonti. L04–L06 prima dell'estensione L07. L11 e prototipo accessibile L12–L13 possono partire dopo L04 con fixture chiaramente dimostrative, in parallelo al lessico. L08–L10 e L07 possono avanzare per lotti. Nessuna release definitiva prima della validazione linguistica, dei test di accessibilità, offline e di distribuzione. Ogni milestone: commit, test eseguiti e risultati effettivi, limiti, eventuali blocker, issue aggiornata. Non inventare metriche o risultati di test.

## Priorità aggiornata — 12 dicembre 2026
Decisione di Gianluca: completare il database e il prodotto di base prima della rete neurale. L01–L07, L08–L10 e funzioni essenziali L11–L19 precedono L20, release base 1.0; N01–N11 sono sospesi fino alla 1.0 validata e sono eventuale filone 1.1. Non rendere la rete necessaria all'app o al rilascio. Conservare gli esperimenti esistenti senza promozione.
L06: consolidare gli ancoraggi, confrontare fonti, mantenere omonimi e provenienza, rivedere indipendentemente tutti i sensi del pilota; estendere a 1000 e poi a lotti più ampi solo dopo il gate. L10: aggiungere corpus bilingue interno di collaudo con traduzioni lecite e annotate, senza traduzione automatica nell'app (protocollo nel ramo experiment/l10-translation-benchmark). Nessuna dichiarazione di completamento sulla base di semplici corrispondenze lessicali.
