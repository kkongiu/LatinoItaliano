# Politica multilicenza e gate di distribuzione — 12 dicembre 2026

Decisione approvata: mantenere il repository pubblico, nessuna monetizzazione, codice originale PolyForm Noncommercial 1.0.0 e contenuti originali CC BY-NC-SA 4.0 nei limiti dei diritti detenuti. Licenze dei componenti di terzi conservate. Non si tratta di una licenza OSI. Questa politica non è un parere legale professionale.

## Architettura
Componenti autonomi, separabili, con manifest e diritti propri: BY-SA, BY-NC-SA, BY, permissivo, pubblico dominio; dati locali dell'utente separati. La consultazione può essere unificata a runtime; non creare elaborazioni o indici persistenti che combinino risorse BY-SA e BY-NC-SA in una nuova banca dati con restrizioni incompatibili. Non basta cambiare file o tabella: valutare effettiva indipendenza, natura derivata e diritti sui database (direttiva 96/9/CE, L. 633/1941 artt. 102-bis/ter, CC 4.0 sezione 4). Conservare identità e provenienza delle accezioni, non copiare da vocabolari moderni protetti. Nessuna pubblicazione di fonti incerte o contenuti grezzi. La consultazione di materiale NC deve rispettare NC anche in staging. L'app non deve imporre restrizioni aggiuntive ai componenti BY-SA, né impedirne l'estrazione legittima; eventuale EULA/DRM store va verificato. Separare i pacchetti dati scaricabili se necessario.

## Gate tecnico
Registro data/licenses/source-registry.json: tutti gli snapshot terzi inizialmente pending; per approvare servono checksum, origine, attribuzioni, prova dei diritti e canale di distribuzione. Non promuovere automaticamente nessuna fonte. Modificare il registro solo con evidenza documentata, non con una generica etichetta di licenza.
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
