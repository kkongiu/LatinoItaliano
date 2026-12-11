# Accessibilità cognitiva e inclusione — 2026-12-11

## Requisito vincolante
LatinoItaliano è progettato per studenti su tablet Android e iPad, con particolare attenzione a dislessia, altri DSA e ADHD. Tutte le funzioni essenziali sono offline. Stessa ricchezza lessicografica per tutti: accessibilità della presentazione, non impoverimento delle voci. Nessuna diagnosi richiesta o registrata; preferenze locali e personalizzabili da chiunque.

## P0 — requisiti della prima release
- Tipografia sans serif leggibile di default; caratteri alternativi opzionali solo con licenza verificata e copertura dei segni latini. Dimensioni, interlinea, spaziatura lettere e parole indipendenti; supportare impostazioni di sistema e almeno 200% di ingrandimento senza perdita del contenuto. Evitare corsivo e maiuscole estese nella vista accessibile. Conservare macron e altri segni filologici, con opzione visuale.
- Contrasto testo normale almeno 4.5:1, testo grande almeno 3:1; temi chiaro, scuro e tenue verificati. Non usare solo colore per distinguere latino, italiano, grammatica o selezione. Target touch 48x48 unità logiche come obiettivo comune.
- Voce strutturata: lemma, paradigma, grammatica, reggenze, accezioni gerarchiche, esempi, citazioni e provenienza. Identificatori stabili per ogni accezione; vista sintetica, guidata e completa derivate dalla stessa struttura; nessun significato nascosto definitivamente o riassunto AI in consultazione.
- Abbreviazioni espandibili in linguaggio esteso; etichette esplicite; esempi latini separati visivamente dalle rese italiane.
- Ricerca per prefisso e lemma, forme flesse quando autorizzate, normalizzazione Unicode, suggerimenti locali per refusi e varianti i/j, u/v; mostrare sempre la stringa originale e le alternative, non autocorreggere in silenzio. Risultati esatti prima degli approssimati; omonimi e ambiguità visibili.
- Modalità concentrazione a pannello singolo, una accezione alla volta se desiderata; indice delle accezioni, posizione persistente, ritorno immediato alla ricerca, righello di lettura opzionale, niente animazioni superflue, notifiche, timer o gamification obbligatori.
- TalkBack e VoiceOver, ordine semantico, etichette, navigazione con tastiera, focus visibile, compatibilità orientamenti e riduzione movimento.
- Lettura vocale italiana on demand: verificare disponibilità effettiva di voce locale sui dispositivi; non usare voci di rete. Se necessaria una voce integrata, scegliere motore e risorse redistribuibili. Pronuncia latina distinta, da validare (classica/ecclesiastica); non affidarla automaticamente alla voce italiana. Non promettere disponibilità finché verificata. Evidenziazione sincronizzata come obiettivo, verificare timing reale.
- Modalità verifica: mantenere font, contrasto, spaziatura, navigazione e strumenti di lettura autorizzati; configurare separatamente suggerimenti, morfologia, audio e strumenti di studio secondo docente e PDP ove applicabile. Nessuna traduzione automatica. Nessuna pretesa di autorizzazione universale o blocco OS garantito.

## P1 — dopo validazione
Profili di presentazione (lettura, concentrazione, tradizionale) modificabili senza indicare diagnosi. Eventuale dettatura solo se realmente offline su entrambe le piattaforme, dizionario italiano-latino, esercizi e flashcard esclusi durante verifica. Le funzioni opzionali non devono appesantire il flusso principale.

## Impatto sul modello dati L02
Separare struttura semantica da layout: tabelle lemmi, accezioni con parent_id e sort_order, esempi con testo latino e resa italiana, reggenze, abbreviazioni/glossario, riferimenti e fonti. Etichette estese e originali; indici di ricerca normalizzati separati dal testo filologico. Supporto lingua per accessibilità e sintesi. Preferenze locali separate dal database lessicale in sola lettura.

## Test e accettazione
- Test automatici Flutter di contrasto, etichette e target touch; verifiche manuali TalkBack/VoiceOver, tastiera e focus.
- Su tablet Android e iPad fisici: modalità aereo dal primo avvio, ricerca e consultazione, zoom 200% e massimo di sistema, portrait/landscape, lettura vocale dove prevista, nessuna richiesta di rete.
- Scenari: lemma semplice; refuso; forma ambigua (es. rosae); voce lunga (res, fero, ut); ritorno al punto precedente dopo interruzione; modifica impostazioni senza perdita del contenuto.
- Con docenti e studenti volontari (consenso appropriato, tutela minori, niente raccolta di diagnosi): confronto tra layout tradizionale e accessibile, successo di ricerca, errori di scelta del lemma/ significato, tempo, numero di passaggi, percezione di affaticamento e facilità di ripresa. Registrare risultati aggregati; non dichiarare efficacia clinica o conformità prima dei test.
- Riferimenti di progetto: WCAG 2.2 AA applicabili alle app native tramite WCAG2ICT e guidance W3C COGA, non equivalenti a certificazione.

## Fonti
- W3C Making Content Usable for People with Cognitive and Learning Disabilities: https://www.w3.org/TR/coga-usable/
- W3C WCAG 2.2: https://www.w3.org/TR/WCAG22/
- W3C WCAG2ICT: https://www.w3.org/TR/wcag2ict/
- Dyslexia Ireland inclusive communications: https://dyslexia.ie/info-hub/assistive-technology/inclusive-communications/
- Dyslexia Scotland typed formats: https://dyslexiascotland.org.uk/dyslexia-friendly-typed-formats/
- Flutter accessibility testing: https://docs.flutter.dev/ui/accessibility/accessibility-testing

Stato: specifica progettuale, nessuna implementazione o verifica su utenti ancora eseguita. Parametri numerici e priorità P0/P1 proposti; da convalidare durante i test.
