# Requisiti tablet offline — 2026-12-11

## Vincoli confermati
- Target: tablet Android e iPad; uso scolastico.
- Offline integrale dal primo avvio dopo installazione: lessico, citazioni, ricerca e funzioni abilitate disponibili localmente.
- Nessun servizio remoto necessario.

## Proposta tecnica
Flutter/Dart con SQLite precompilato e incluso nel pacchetto di installazione. Pipeline Python separata dal client. Database del vocabolario in sola lettura e preferenze/segnalibri in un secondo database. Aggiornamento del lessico tramite release dell'app; eventuali pacchetti locali firmati in futuro. Nessun account, telemetria, pubblicità o AI online. Nessuna autorizzazione di rete Android nella build release, verifica equivalente su iPad mediante test di assenza traffico.

UI tablet-first: ricerca e risultati a sinistra, voce a destra in landscape; navigazione a schermate in portrait. Tastiera fisica, dimensione font regolabile, supporto accessibilità, ricerca senza quantità vocaliche, v/u e i/j con disambiguazione; mantenere grafia originale nelle voci.

## Consultazione essenziale facoltativa
Vista essenziale liberamente reversibile, senza PIN, blocchi, disabilitazioni forzate o controllo di altre app. Tutti gli strumenti, inclusi quelli compensativi, rimangono disponibili. Non è una modalità di sicurezza. Le regole di utilizzo nelle verifiche spettano alla scuola. Nessuna traduzione automatica delle versioni.

## Criteri di accettazione (target da misurare)
- Primo avvio dopo installazione, in modalità aereo; tutte le funzioni previste operanti senza rete.
- Ricerca per lemma, prefisso, forma flessa e significato italiano; risultati disambiguati e citazioni leggibili.
- Test su tablet Android e iPad fisici, portrait/landscape, tastiera e touch.
- Ricerca p95 <= 200 ms su dispositivi scolastici di riferimento da definire, dopo avvio.
- Budget indicativo per database e indici <= 250 MB, da rivedere dopo audit; nessuna riduzione della qualità lessicografica solo per rispettare il budget.
- Test integrità SQLite, versionamento, compatibilità, aggiornamento senza perdita preferenze.
- Verifica licenze e attribuzioni consultabili offline.
- Build Android AAB/APK e iPadOS IPA firmate; per iPadOS occorre ambiente macOS/Xcode e firma appropriata. Distribuzione e costi store da definire.

## Riferimenti
- https://docs.flutter.dev/reference/supported-platforms
- https://docs.flutter.dev/cookbook/persistence/sqlite
- https://docs.flutter.dev/deployment/ios
- https://support.apple.com/en-gb/111795

Stato: specifica, non implementazione o test eseguito. Versioni minime dei sistemi operativi, dispositivi di riferimento, politiche scolastiche e distribuzione ancora da definire.
