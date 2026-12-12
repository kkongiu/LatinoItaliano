# LatinoItaliano

Vocabolario digitale latino–italiano indipendente, destinato allo studio liceale e alla consultazione approfondita dei testi classici.

Avvio: 11 dicembre 2026 (Europe/Rome).

## Licenza e finalità (12 dicembre 2026)

Repository pubblico, progetto educativo gratuito e non commerciale (source-available, non licenza OSI open source). Il software originale è concesso sotto [PolyForm Noncommercial 1.0.0](LICENSE); i contenuti originali sotto CC BY-NC-SA 4.0 nei limiti dei diritti detenuti. I materiali di terzi conservano le proprie licenze, incluse eventuali facoltà commerciali; i dati storici di pubblico dominio non vengono relicenziati. Vedi [politica dati](DATA_LICENSES.md), [attribuzioni](THIRD_PARTY_NOTICES.md) e [conformità](docs/legal-compliance.md). Nessun dump o DB di staging è autorizzato alla redistribuzione. Niente pubblicità, abbonamenti o monetizzazione.

## Visione

Il progetto mira a costruire un lessico originale e documentato utilizzando fonti legittimamente riutilizzabili, con una struttura delle accezioni utile a chi traduce.

## Requisiti

- Lemmi distinti per omonimia e categoria grammaticale; paradigmi, genere, reggenze e varianti.
- Accezioni italiane gerarchiche, significati propri e figurati, locuzioni e costruzioni.
- Citazioni latine verificabili con autore, opera e riferimento puntuale.
- Ricerca per lemma, forma flessa e significato italiano; gestione delle analisi ambigue.
- Consultazione offline senza dipendenza da AI; AI eventualmente utilizzata durante la redazione, con revisione.
- Revisione editoriale delle accezioni e riferimenti puntuali delle citazioni; documentazione sintetica delle acquisizioni e delle licenze dove necessarie.

## Piattaforma e uso scolastico

Un'unica app web installabile (PWA) per iPad, Android e computer. Dopo il primo caricamento online, il vocabolario è consultabile offline. Nessun login, backend, pubblicità, telemetria o AI online. Interfaccia adattiva, vista essenziale facoltativa e strumenti didattici. Le regole di utilizzo durante le verifiche spettano alla scuola.

## Accessibilità prioritaria

Progettazione inclusiva per dislessia, altri DSA e ADHD: stesso vocabolario integrale, viste progressive, tipografia e spaziatura personalizzabili, ricerca tollerante ai refusi, modalità concentrazione, sintesi vocale realmente offline da validare, accessibilità di sistema. Nessuna raccolta di diagnosi. Requisiti P0 e criteri di test in [docs/accessibility.md](docs/accessibility.md); incidono su L04 (schema), L06 (pilota), L11–L15 (client) e L17–L18 (validazione).

## Supporto attivo all'apprendimento

Priorità P0: ridurre lo sforzo di ricerca, comprensione grammaticale e navigazione, con spiegazioni progressive, mappe grammaticali, lettura assistita offline e ripresa del punto di lettura. Nessuna diagnosi obbligatoria né restrizione delle funzioni. Criteri misurabili e test con studenti: [supporto all'apprendimento](docs/learning-support.md).

## Personalizzazione didattica

Profilo offline e facoltativo per indirizzo scolastico, anno e argomenti svolti. Suggerimenti, esempi e spiegazioni contestualizzati senza ridurre il vocabolario o nascondere ambiguità; modalità neutra sempre disponibile. Specifiche e test: [profili didattici](docs/educational-profiles.md).

## Principi editoriali

Vocabolario unitario e indipendente, con contenuti in revisione. I riferimenti testuali delle citazioni e gli avvisi obbligatori sono conservati; la politica editoriale è documentata nei file dedicati.

## Roadmap

Piano operativo aggiornato: [Biennio 1.0](docs/roadmap-biennio.md) e [L01–L20](docs/roadmap.md). Sostituisce la scaletta iniziale L01–L07. La issue #1 resta il punto di partenza.

## Criteri del pilota

Per ogni lemma: verificare paradigma e categoria, separazione delle accezioni, reggenze rilevanti, qualità della resa italiana, riferimenti testuali e provenienza. Registrare errori e omissioni; non considerare automaticamente validata una voce prodotta da AI. Confronto con il riferimento scolastico solo tramite consultazione lecita, senza copiarne il contenuto.

Obiettivi indicativi a regime: almeno 50.000 lemmi, 150.000 accezioni, 1 milione di forme riconoscibili. Sono target, non dati disponibili o verificati. La qualità ha precedenza sul conteggio.

## Consultazione

LatinoItaliano è un prototipo didattico in sviluppo, non ancora un vocabolario validato. Il servizio PWA è il canale unico di consultazione, con modalità offline. [Guida tecnica](app/README.md).
