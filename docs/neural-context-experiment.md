# L08-N01 — Esperimento rete neurale contestuale offline
Data: 11 dicembre 2026. Proposta sperimentale, nessun modello addestrato o integrato.

## Obiettivo
Migliorare l'autonomia di studenti con difficoltà di apprendimento riducendo il numero di interpretazioni da esaminare, senza eliminare risultati. SQLite rimane fonte delle definizioni, reggenze e spiegazioni. Nessun LLM generativo necessario, nessuna traduzione automatica delle versioni.

## Architettura candidata
Input facoltativo: parola, finestra di contesto locale (frase o 16–32 token circostanti), insieme di analisi morfologiche candidate; profilo didattico separato dalla predizione linguistica. Encoder caratteri/subword + piccola BiGRU o CNN contestuale, testa di ranking candidato con feature POS, caso, numero, genere, tempo, modo, persona, compatibilità sintattica. Output: punteggi per candidati esistenti, non testo libero. Con parola isolata fallback lessicale/frequenze. Successiva testa semantica solo con etichette di senso affidabili e mapping ai sense ID del nostro dizionario. Spiegazioni da regole verificabili, non razionalizzazioni inventate dalla rete. Nessuna modifica dell'ordine canonico e tutte le alternative in un tocco.

## Benchmark e fonti
- UD Latin: https://universaldependencies.org/la/ ; Perseus, PROIEL, CIRCSE e altri treebank, preferire latino classico per il target. Verificare licenza di ciascuna release e separare training/validazione/test per opera o autore, deduplicando citazioni e passi.
- LatinCy: https://huggingface.co/latincy/la_core_web_sm (MIT dichiarata sul model card, verificare anche diritti dei dati), baseline esterna per POS e morfologia, non necessariamente distribuibile così com'è su tablet.
- LASLA e LiLa: https://lila-erc.eu/data-page/ ; verificare licenze e disponibilità. Latin WordNet: https://latinwordnet.exeter.ac.uk/ ; risorsa semantica, non equivalente a corpus con accezioni contestualizzate. Serve annotazione o allineamento validato per WSD.
- LiteRT: https://developers.google.com/edge/litert/overview ; candidato per inferenza Android/iOS, modello quantizzato incluso nel pacchetto. Valutare anche inferenza Dart per modello piccolissimo. Nessun download al primo avvio, nessuna rete.

## Esperimenti
N01 baseline frequenza + regole, top-1/top-3 su forme ambigue, recall dei candidati, errori per classe e autore.
N02 piccolo modello contestuale supervisionato, obiettivo iniziale 50.000–250.000 parametri, tetto sperimentale 500.000; confronto con baseline e modello esterno. Misurare separatamente coverage e accuratezza condizionata alla presenza del candidato corretto.
N03 calibrazione confidence su validation, misurare selective accuracy e tasso astensione; incertezza visibile, mai nascondere candidati. Profilo scolastico non altera la previsione grammaticale.
N04 WSD su un sottoinsieme annotato dei 100 lemmi, solo dopo allineamento delle accezioni italiane e dei sense ID; nessun claim generalizzato.
N05 quantizzazione INT8 e test parità con modello float; budget iniziale modello+vocab+metadati <=2 MiB, p95 inferenza su tablet <=100 ms (target, non risultato), misure RAM, tempi e batteria.
N06 integrare opzionalmente nel client con fallback deterministico, test offline Android/iPad, mantenere tutti gli strumenti disponibili, nessun blocco verifica. Test con docenti e studenti, misurare errori e passaggi rispetto alla ricerca non neurale.

## Vincolo dispositivi poco potenti — 11 dicembre 2026
CPU ARM come riferimento obbligatorio, nessuna dipendenza da GPU/NPU, cloud o download. Prima baseline deterministica e classificatore lineare, poi CNN a caratteri o GRU a uno strato con 32–64 unità per direzione. Preferire lessico subword/char compatto e finestra 8–16 token, estendibile a 32 solo se utile. Primo budget 50.000–250.000 parametri, tetto sperimentale 500.000; superarlo soltanto dopo misure su dispositivi reali e vantaggio sostanziale. Pesi INT8 indicativamente 50–500 kB, budget modello + vocabolario + metadati <=2 MiB; misurare separatamente dipendenze native e dimensione APK/IPA, perché il runtime può pesare più dei pesi.
Target di accettazione (non misure): inferenza CPU p95 <=100 ms per finestra breve, RAM incrementale <=15 MiB in regime e picco <=25 MiB, nessun blocco UI, nessun lavoro periodico in background. Misurare cold start e warm start, carico ripetuto e batteria; considerare tablet Android con 2–3 GB RAM e iPad meno recenti ancora compatibili con le versioni di OS supportate. Identificare i dispositivi fisici di riferimento e la matrice OS prima della release. Non garantire compatibilità con ogni dispositivo né un limite di RAM per l'intera app sulla base del solo modello.
Caricamento pigro, thread/isolate separato dove appropriato, richieste cancellabili; prima mostrare i risultati deterministici, poi eventuale riordinamento contestuale senza spostare la voce già selezionata o interrompere la lettura. Fallback immediato in caso di memoria insufficiente, timeout, contesto assente o modello disabilitato. La rete è facoltativa; tutte le voci e gli strumenti compensativi restano disponibili. Non addestrare pesi sul tablet; eventuali preferenze adattive locali leggere e resettabili. Se una baseline non neurale è altrettanto efficace, preferirla. Test in modalità aereo dal primo avvio dopo installazione, inclusa verifica su CPU e misure su dispositivi fisici. Nessuna dichiarazione di latenza, accuratezza o autonomia prima dei test.

## Gate
Integrare in release soltanto se migliora realmente i benchmark rispetto alla baseline, senza regressioni rilevanti e con licenze compatibili. Mai trattare punteggi come certezza. Non usare dati degli studenti per training remoto; contesto e preferenze locali, cancellabili. Non inferire diagnosi. Non ritardare la costruzione del vocabolario per questo esperimento. Nessun dato di training o modello acquisito nel presente commit.
