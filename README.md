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

## Piattaforme e uso scolastico (11 dicembre 2026)

Target primario vincolante: tablet Android e iPad; desktop Linux come piattaforma di testing, con vocabolario completo incluso nell'installazione e consultabile dal primo avvio offline. Niente login, backend, pubblicità, telemetria o AI online. Interfaccia tablet in verticale e orizzontale. Proposta tecnica: Flutter/Dart + SQLite; pipeline di costruzione Python separata. Vista essenziale facoltativa, liberamente reversibile, senza PIN, blocchi o disabilitazioni imposte; nessuna traduzione automatica delle versioni. Le regole di utilizzo durante le verifiche spettano alla scuola. Dettagli e test: [requisiti tablet](docs/tablet-offline.md).

## Accessibilità prioritaria

Progettazione inclusiva per dislessia, altri DSA e ADHD: stesso vocabolario integrale, viste progressive, tipografia e spaziatura personalizzabili, ricerca tollerante ai refusi, modalità concentrazione, sintesi vocale realmente offline da validare, accessibilità di sistema. Nessuna raccolta di diagnosi. Requisiti P0 e criteri di test in [docs/accessibility.md](docs/accessibility.md); incidono su L04 (schema), L06 (pilota), L11–L15 (client) e L17–L18 (validazione).

## Supporto attivo all'apprendimento

Priorità P0: ridurre lo sforzo di ricerca, comprensione grammaticale e navigazione, con spiegazioni progressive, mappe grammaticali, lettura assistita offline e ripresa del punto di lettura. Nessuna diagnosi obbligatoria né restrizione delle funzioni. Criteri misurabili e test con studenti: [supporto all'apprendimento](docs/learning-support.md).

## Personalizzazione didattica

Profilo offline e facoltativo per indirizzo scolastico, anno e argomenti svolti. Suggerimenti, esempi e spiegazioni contestualizzati senza ridurre il vocabolario o nascondere ambiguità; modalità neutra sempre disponibile. Specifiche e test: [profili didattici](docs/educational-profiles.md).

## Principi editoriali e fonti

LatinoItaliano costruisce un vocabolario unitario e indipendente. Lemmi, paradigmi, regole grammaticali, fatti linguistici e contenuti storici di pubblico dominio possono essere elaborati e integrati liberamente, nei limiti dei diritti effettivamente applicabili. Non è richiesta un'attribuzione artificiale per ogni parola o desinenza: si conserva la documentazione delle acquisizioni e la verificabilità delle citazioni, oltre agli avvisi obbligatori dei materiali protetti.

Le risorse moderne e le digitalizzazioni con condizioni proprie sono trattate secondo i rispettivi diritti. La qualità delle voci e il rispetto delle licenze restano distinti. Vedi [politica dati](DATA_LICENSES.md) e [conformità](docs/legal-compliance.md).

## Roadmap

Piano operativo aggiornato: [Biennio 1.0](docs/roadmap-biennio.md) e [L01–L20](docs/roadmap.md). Sostituisce la scaletta iniziale L01–L07. La issue #1 resta il punto di partenza.

## Criteri del pilota

Per ogni lemma: verificare paradigma e categoria, separazione delle accezioni, reggenze rilevanti, qualità della resa italiana, riferimenti testuali e provenienza. Registrare errori e omissioni; non considerare automaticamente validata una voce prodotta da AI. Confronto con il riferimento scolastico solo tramite consultazione lecita, senza copiarne il contenuto.

Obiettivi indicativi a regime: almeno 50.000 lemmi, 150.000 accezioni, 1 milione di forme riconoscibili. Sono target, non dati disponibili o verificati. La qualità ha precedenza sul conteggio.

## Stato — 11 dicembre 2026

- L01–L03: audit iniziale e acquisizioni temporanee di Kaikki, Lewis & Short e Calonghi OCR eseguite su CI. Licenze finali, fonti aggiuntive e archivio raw persistente da completare.
- L04–L05: schema SQLite e importatore TEI verificati su dati reali; staging Kaikki (90.300 record, 162.314 sense) verificato. Lewis & Short: 51.596 voci, 101.992 sense, 223.223 cit, zero errori di integrità referenziale. Database di staging, non distribuibile.
- L06: campione 100 lemmi, copertura candidata LS 100/100, Calonghi 97/100, Kaikki 88/100. Pilota italiano v0 costruito e testato (111 record, 331 gruppi di significato), esclusivamente DEMONSTRATION_ONLY. Nessuna definizione italiana validata.
- Calonghi: 1.470 elementi page, 204.509 righe con coordinate e 22.025 candidati inizio voce; confini e accuratezza da verificare. Forcellini v1.3: wrapper HTML, nessun database lessicale separato trovato.
- L07: estensione italiana non ancora completata; gate filologico L06 aperto. L08–L10: 1.474.426 forme candidate Zenodo; generator Whitaker con 98/100 paradigmi pilota. Copertura candidata su 40.000 token 59,395% → 86,9925%, non accuratezza. L11–L15: Flutter v0.1 compilato Android e iPad simulatore, v0.2 con grammatica/ripasso e 12 test PASS; build v0.2 da confermare. L14 audio ancora non implementato. L16–L20 non chiusi: test fisici, accessibilità, filologia e distribuzione. Politica multilicenza approvata; diritti degli snapshot, attribuzioni e condizioni di distribuzione finale da verificare.

Report misurati: [Kaikki](reports/2026-12-11-kaikki.md), [TEI/OCR](reports/2026-12-11-tei-ocr.md), [staging](reports/2026-12-11-staging.md), [pilot](reports/2026-12-11-pilot.md), [layout Calonghi](reports/2026-12-11-calonghi-layout.md). [Checkpoint fase 1](reports/2026-12-11-phase1-checkpoint.md). Pubblicati report numerici e bozze editoriali originali, non i dati grezzi delle fonti. La fase lessicografica non è conclusa.

[Checkpoint sviluppo parallelo](reports/2026-12-11-parallel-development.md) · [Guida prototipo Flutter](app/README.md) · [Registro diritti fonti](docs/source-rights.md).
