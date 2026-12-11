# LatinoItaliano

Vocabolario digitale latino–italiano indipendente, destinato allo studio liceale e alla consultazione approfondita dei testi classici.

Avvio: 11 dicembre 2026 (Europe/Rome).

## Visione

Il Castiglioni–Mariotti (IL) è il riferimento qualitativo, non una fonte da riprodurre o estrarre. Il progetto mira a costruire un lessico originale e documentato utilizzando fonti legittimamente riutilizzabili, con una struttura delle accezioni utile a chi traduce.

## Requisiti

- Lemmi distinti per omonimia e categoria grammaticale; paradigmi, genere, reggenze e varianti.
- Accezioni italiane gerarchiche, significati propri e figurati, locuzioni e costruzioni.
- Citazioni latine verificabili con autore, opera e riferimento puntuale.
- Ricerca per lemma, forma flessa e significato italiano; gestione delle analisi ambigue.
- Consultazione offline senza dipendenza da AI; AI eventualmente utilizzata durante la redazione, con revisione.
- Tracciabilità di ogni accezione e citazione, distinzione fra dati importati e redatti, stato di revisione.

## Piattaforme e uso scolastico (11 dicembre 2026)

Target primario vincolante: tablet Android e iPad, con vocabolario completo incluso nell'installazione e consultabile dal primo avvio offline. Niente login, backend, pubblicità, telemetria o AI online. Interfaccia tablet in verticale e orizzontale. Proposta tecnica: Flutter/Dart + SQLite; pipeline di costruzione Python separata. Modalità verifica come opzione da validare con docenti, con solo le funzioni autorizzate; nessuna traduzione automatica delle versioni. Il blocco delle altre app è responsabilità del sistema operativo/gestione scolastica. Dettagli e test: [requisiti tablet](docs/tablet-offline.md).

## Accessibilità prioritaria

Progettazione inclusiva per dislessia, altri DSA e ADHD: stesso vocabolario integrale, viste progressive, tipografia e spaziatura personalizzabili, ricerca tollerante ai refusi, modalità concentrazione, sintesi vocale realmente offline da validare, accessibilità di sistema. Nessuna raccolta di diagnosi. Requisiti P0 e criteri di test in [docs/accessibility.md](docs/accessibility.md); incidono su L02 (schema), L03 (pilota), L06 (client) e L07 (validazione).

## Fonti candidate (da verificare prima dell'importazione)

| Fonte | Uso previsto |
|---|---|
| Georges–Calonghi, edizioni storiche | Base lessicografica italiana; verificare completezza e diritti della specifica digitalizzazione |
| Lewis & Short / Perseus | Struttura semantica, esempi e citazioni; verificare licenza del file XML e obblighi della traduzione |
| Forcellini | Confronto storico e semantico; verificare licenza della trascrizione |
| Wikizionario italiano / Kaikki | Integrazione e forme; verificare licenze e attribuzione |
| Whitaker's Words / Collatinus | Morfologia; verificare separatamente licenza del software e dei dati |

Riferimenti di partenza: https://kaikki.org/itwiktionary/Latino/index.html ; https://github.com/PerseusDL/lexica ; https://it.wikisource.org/wiki/Dizionario_Latino-Italiano_(Georges,_Calonghi) ; https://latin-dict.github.io/dictionaries/Forcellini.html ; https://github.com/biblissima/collatinus .

Non importare materiali di diritto incerto nel repository pubblico. Conservare attribuzioni, versioni, URL, checksum e licenze per fonte; non assegnare una licenza unica ai dati di terzi senza verifica.

## Roadmap

- **L01 — Audit fonti:** individuare download integrali, verificare licenze, misurare lemmi reali, copertura italiana, duplicati e qualità.
- **L02 — Modello dati:** SQLite, importatori Python riproducibili, provenienza per accezione, normalizzazione Unicode e indici.
- **L03 — Pilota 100 lemmi:** campione fisso, stratificato per frequenza e complessità; includere res, ago, fero, ratio, cum, ut, peto, virtus, mos, ius. Valutazione semantica, grammaticale e citazioni.
- **L04 — Importazione estesa:** deduplicazione conservativa, mantenimento di omonimi e accezioni, traduzione italiana con controllo umano.
- **L05 — Morfologia e benchmark:** confronto fra analizzatori, test su passi di Cesare, Cicerone, Virgilio e Livio; misurare copertura per token e lemma.
- **L06 — App offline:** ricerca rapida, pagina lemma, analisi di testo e dizionario inverso; Flutter/Dart come scelta preliminare, build Android e iPadOS e test in modalità aereo.
- **L07 — Revisione e release:** dati versionati, report di qualità, attribuzioni, aggiornamenti incrementali.

## Criteri del pilota

Per ogni lemma: verificare paradigma e categoria, separazione delle accezioni, reggenze rilevanti, qualità della resa italiana, riferimenti testuali e provenienza. Registrare errori e omissioni; non considerare automaticamente validata una voce prodotta da AI. Confronto con il riferimento scolastico solo tramite consultazione lecita, senza copiarne il contenuto.

Obiettivi indicativi a regime: almeno 50.000 lemmi, 150.000 accezioni, 1 milione di forme riconoscibili. Sono target, non dati disponibili o verificati. La qualità ha precedenza sul conteggio.

## Stato

Progetto inizializzato. Nessun dataset acquisito o validato, nessuna app implementata. Licenze del codice originale e politica di distribuzione finale da definire; le licenze delle fonti restano separate.
