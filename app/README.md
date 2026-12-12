# Prototipo tablet — sviluppo locale

Stato C32: database dimostrativo originale di 1.000 chiavi, morfologia ampliata, elenco delle forme e suggerimenti contestuali facoltativi. CI Android/iPad simulator separata; verificare il report C27–C32 per l'esito. Non è un vocabolario scolastico validato.

## Compilazione
Richiede Flutter 3.50.3 (versione verificata nel primo CI), Python 3 e toolchain Android; Xcode su macOS per iPadOS. Da root repository:

```bash
bash app/bootstrap.sh
cd build/flutter_app
flutter pub get
flutter analyze
flutter test
flutter build apk --debug
# su macOS:
flutter build ios --simulator --debug
```

Bootstrap crea i progetti nativi sotto build/ e copia codice e database SQLite dimostrativo. Per rigenerare spostare la precedente directory build/flutter_app; nessuna cancellazione automatica. Per dispositivi reali usare firma e toolchain appropriate; nessuna distribuzione store automatizzata. L'asset include solo dati editoriali demo originali (1.000 chiavi, 1.025 identità, 2.038 accezioni in bozza, analisi morfologiche originali e temi grammaticali). Nessun dump di terzi. I 5.000 lemmi sperimentali multifuente non sono inclusi; eventuali componenti esterni devono superare i gate di diritti, integrità e revisione.

## Funzioni
- Lookup esatto, prefisso, varianti i/j v/u e refusi di distanza 1, con distinzione esplicita. Ricerca inversa semplice; scansione full corpus per refusi solo accettabile sul piccolo demo, sostituire con indice prima del lessico esteso.
- Forme ambigue mantenute (es. rosae, vis), omonimi distinti.
- Layout tablet adattivo, testo scalabile, interlinea, spaziatura, tema scuro, concentrazione reversibile, ripresa query/voce facoltativa, segnalibri locali.
- 15 profili indirizzo-anno e neutralità; solo scientifico II e classico IV hanno priorità editoriali dimostrative. Non rappresentano programmi nazionali rigidi; argomenti e istituto specifico da aggiungere.
- Schede grammaticali e ripasso v0.2 con stato locale, senza account, timer, classifica, notifiche o modalità restrittiva.
- SQLite lessico read-only; preferenze e ripasso separati. Test di migrazione non distruttiva e stabilità bookmark tra versioni future ancora necessari.

## Limiti
Primo CI Android/iPad simulator dimostra compilazione, non installazione offline, performance o conformità di accessibilità. Nessun test su dispositivi fisici o utenti. Nessuna sintesi vocale ancora implementata; verificare voci effettivamente locali su entrambi i sistemi. Il database è DEMONSTRATION_ONLY e viene respinto dal gate di release editoriale. Non usare durante verifiche scolastiche come vocabolario definitivo. Nessuna traduzione automatica delle versioni.

## Linux x86-64 testing
Install Flutter 3.50.3 and build prerequisites: clang, cmake, ninja-build, pkg-config, libgtk-3-dev, libsqlite3-dev, liblzma-dev, Python 3. Run `bash app/build_linux_testing.sh` from repository root; the resulting `build/LatinoItaliano-linux-x86_64-testing.tar.gz` is a local testing bundle. Extract, then launch `./latino_italiano` inside linux-package. CI compiles and runs a headless smoke test but does not publish an artifact on the public repository. Existing build/flutter_app must be moved aside. No external lexical sources shipped. GTK/runtime compatibility with distributions older than the build host is not guaranteed.
