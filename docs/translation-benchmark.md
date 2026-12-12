# L10 — Benchmark di traduzione scolastica e rete contestuale

Protocollo del 12 dicembre 2026. Non costituisce una validazione già eseguita.

## Finalità
Valutare se il dizionario e il supporto grammaticale consentono allo studente di arrivare alla traduzione corretta autonomamente. Le versioni italiane complete sono materiale di collaudo, non una funzione di traduzione automatica nell'app.

## Corpus
Obiettivo progressivo: 20 brani pilota, 100 brani revisionati, poi 1000 brani (100000+ token indicativi) di Fedro, Cornelio Nepote, Eutropio, Cesare, Cicerone, Sallustio, Livio, Seneca, Tacito, Virgilio, Ovidio, Catullo, Orazio. Stratificare per autore, opera, prosa/poesia, costrutto, complessità e uso scolastico; anno e indirizzo sono indicazioni editoriali, non vincoli.
Manifest: edizione, autore, opera, locator, URL, licenza testo e traduzione, checksum, split, identificativi stabili di token e frase. Testi antichi in pubblico dominio non implicano che ogni edizione digitale o traduzione moderna sia redistribuibile. Solo fonti con condizioni verificate; traduzioni italiane originali dichiarate bozze fino a revisione indipendente.
Dividere per opera o autore prima di sviluppare modelli. Deduplicare passi e citazioni; niente leakage dal test di accettazione. I brani di prova già esaminati sono sviluppo, mai test cieco. Congelare i set e registrare hash. Il corpus annotato UD è un benchmark grammaticale distinto dal corpus bilingue.

## Metriche
- Coverage superficie e lemma candidato: denominatori espliciti, anche OOV e forme ambigue; obiettivo indicativo 99% coverage, 98% recall lemma, non confondere con accuracy.
- Morfologia: accuratezza top-1/top-3 su lemma, UPOS e feature (caso, genere, numero, persona, tempo, modo, voce); full match e per feature, denominatore e incertezze separati; target top-1 grammaticale 95%.
- Semantica: annotazione di accezione italiana con sense ID, alternative ammissibili e giudizio indipendente; recall candidati e top-3 condizionato e non condizionato; target 95% top-3.
- Costruzioni: precisione, recall e F1 per costrutto, non solo accuracy; target recall 90% con precisione pubblicata. No label dedotte semplicemente dalla traduzione.
- Incertezza: coverage e accuracy a diverse soglie di astensione; mai nascondere candidati. Profilo scolastico non altera la previsione grammaticale.
- Usabilità: studio volontario con docenti e studenti, confronto contro consultazione tradizionale, errori, tempo, passaggi, sforzo, autonomia; niente dati identificativi o diagnosi; consenso e tutela minori.
- Prestazioni: dispositivo fisico Android 2–3 GB RAM e iPad meno recente compatibile, primo avvio offline, CPU only, modello+vocab+metadati <=2 MiB, RAM incrementale <=15 MiB a regime, p95 inferenza <=100 ms. Misurare, non promettere.

## N01–N03
Usare UD Latin Perseus/PROIEL/CIRCSE con licenze per release, origine delle annotazioni, split ufficiali e verifica di sovrapposizioni. Prima baseline maggioranza per forma e fallback globale; poi baseline suffissi e contesto non neurale. Una Micro CNN/GRU è ammessa solo dopo miglioramento su dati separati, con budget 50k–250k parametri. Registrare configurazioni, seed, hash, denominatori, tempi e risultati effettivi. Le etichette UD non sono automaticamente sense ID italiani.

## Gate
Il corpus bilingue è indipendente dal pacchetto app; nessuna distribuzione delle traduzioni di riferimento nell'app per default. Nessun dato di test o punteggio automatico promuove le bozze lessicografiche. L06 e L17 richiedono revisione. Il pilota e le soglie sono scelte progettuali iniziali, da riesaminare sui dati di sviluppo prima di congelare l'accettazione. Non abbassare soglie a posteriori per dichiarare successo.
