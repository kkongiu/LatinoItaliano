# Politica multilicenza e gate di distribuzione — 12 dicembre 2026

Decisione approvata: mantenere il repository pubblico, nessuna monetizzazione, codice originale PolyForm Noncommercial 1.0.0 e contenuti originali CC BY-NC-SA 4.0 nei limiti dei diritti detenuti. Licenze dei componenti di terzi conservate. Non si tratta di una licenza OSI. Questa politica non è un parere legale professionale.

## Politica editoriale aggiornata
Decisione del titolare, 12 dicembre 2026: il vocabolario è un'opera lessicografica unitaria, non una raccolta di dizionari. Fatti linguistici, lemmi, paradigmi e regole non protetti possono essere integrati direttamente; le opere storiche in pubblico dominio possono essere riutilizzate dopo aver identificato l'edizione e le eventuali condizioni della specifica risorsa digitale. Non imporre una provenienza artificiale a ciascuna desinenza o traduzione elementare elaborata autonomamente. Documentare acquisizioni e trasformazioni a livello di lotto o snapshot, conservare le citazioni verificabili e gli avvisi richiesti. Non rivendicare copyright sui fatti o sul pubblico dominio.

Una fonte moderna o una banca dati non diventa libera solo perché descrive una lingua antica. Conservare attribuzioni e licenze obbligatorie e rispettare i diritti di estrazione, riutilizzo e opere derivate. Non incorporare materiale protetto in una licenza incompatibile. Per contenuti effettivamente liberi, l'integrazione in una banca dati unitaria è l'obiettivo; per componenti soggetti a condizioni incompatibili, mantenere separabilità e consultazione unificata. Nessun obbligo di duplicare dati liberi per ragioni puramente formali. La revisione filologica rimane indipendente dai diritti.

## Gate tecnico
Registro data/licenses/source-registry.json: gli snapshot non ancora documentati restano pending; per approvare servono checksum, origine, attribuzioni, prova dei diritti e canale di distribuzione. Non promuovere automaticamente nessuna fonte. Modificare il registro solo con evidenza documentata, non con una generica etichetta di licenza.
Il nuovo pipeline/license_audit.py valida un bundle lessicale (non APK/IPA): inventario esatto, checksum, assenza di symlink e file extra, lane di licenza, fonti approvate, corrispondenza con source_document nei DB, avvisi e licenza presenti. Il manifesto è descritto nel modulo e nei test; non creare un bundle reale finché L06/L17 non sono superate. Il gate editoriale pipeline/release_audit.py rimane distinto e obbligatorio per i dizionari di release; nessun esito del gate licenze promuove una bozza. Pipeline da invocare prima di qualsiasi confezionamento pubblico. Non certifica che i dati dichiarati corrispondano davvero all'origine, non prova indipendenza giuridica, non controlla il contenuto dell'APK/IPA o tutte le dipendenze; per la release audit manuale di fonti, titolarità, copyright di contributi umani, storico Git/artefatti, SBOM, asset e store. Nessuna autorizzazione a pubblicare nello store per effetto di un test verde.
Per LEMLAT chiedere conferma scritta per distribuzione gratuita tramite Apple/Google quando necessario; non contattare terzi senza approvazione. Nessuna restrizione aggiuntiva sulle fonti che ammettono uso commerciale.

## Fonti normative e licenze
- https://polyformproject.org/licenses/noncommercial/1.0.0
- https://creativecommons.org/faq/ (collections, database rights, license compatibility)
- https://creativecommons.org/licenses/by-sa/4.0/legalcode
- https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode
- https://eur-lex.europa.eu/legal-content/IT/TXT/?uri=CELEX:31996L0009
- https://www.normattiva.it/ (legge 22 aprile 1941 n. 633 e modifiche)
- https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository
- https://developer.apple.com/app-store/review/guidelines/
- https://play.google.com/about/developer-distribution-agreement.html

## Priorità
L01–L07 prima dell'espansione e della release del lessico; L08–L19 base verificata, poi L20 v1.0. Rete neurale N01–N11 rinviata a eventuale v1.1. Test bilingui interni con diritti documentati, non traduttore automatico. Nessun nuovo addestramento. L'architettura è obiettivo, non implementazione già completa.
