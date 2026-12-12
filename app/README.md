# Prototipo tablet — sviluppo locale

Stato corrente: prototipo dimostrativo originale in sviluppo; non è un vocabolario scolastico validato.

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

Bootstrap crea i progetti nativi sotto build/ e copia codice e database SQLite dimostrativo. Per rigenerare spostare la precedente directory build/flutter_app; nessuna cancellazione automatica. Per dispositivi reali usare firma e toolchain appropriate; nessuna distribuzione store automatizzata. L'asset include solo dati editoriali demo originali (accezioni in bozza, analisi morfologiche originali e temi grammaticali). Nessun dump di terzi. Nessun componente lessicale esterno incluso.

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
Install Flutter 3.50.3 and build prerequisites: clang, cmake, ninja-build, pkg-config, libgtk-3-dev, libsqlite3-dev, liblzma-dev, Python 3. Run `bash app/build_linux_testing.sh` from repository root; the resulting `build/LatinoItaliano-linux-x86_64-testing.tar.gz` is a local testing bundle. Extract, then launch `./latino_italiano` inside linux-package. The explicitly authorized Linux testing prerelease is distributed via GitHub Releases, not committed to Git. Normal CI does not publish releases. Existing build/flutter_app must be moved aside. No external lexical sources shipped. GTK/runtime compatibility with distributions older than the build host is not guaranteed.

## Testing su iPad fisico (firma personale)
Prerequisiti: Mac, Xcode, Flutter e iPad collegato. Apple Account gratuito sufficiente per testing personale, profilo valido 7 giorni. Da root, spostare eventuale build/flutter_app, poi:

```bash
PLATFORMS=ios bash app/bootstrap.sh
cd build/flutter_app
flutter pub get
open ios/Runner.xcworkspace
```
In Runner > Signing & Capabilities, Automatically manage signing, Team: Personal Team; se necessario impostare un Bundle Identifier univoco. Selezionare iPad fisico, autorizzare il collegamento e attivare Developer Mode quando richiesto. Per un avvio indipendente dal debugger: flutter run --release. La firma rimane sul Mac del tester: non inserire certificati, password, chiavi o profili personali nel repository. Per testing su più dispositivi valutare Apple Developer Program e TestFlight. Il repository non distribuisce IPA firmate. Guide: https://docs.flutter.dev/platform-integration/ios/setup e https://developer.apple.com/help/account/basics/about-your-developer-account . Nessuna prova fisica ancora eseguita.

## Canale unico PWA — decisione 12 dicembre 2026
La PWA Flutter Web su GitHub Pages è il canale primario per iPad, Android e desktop. Stesso codice e lessico; SQLite WASM e IndexedDB, nessun servizio esterno a runtime. Primo avvio online, attendere il messaggio di disponibilità offline; aggiungere a Home da Safari o installare dal browser Android/desktop. Nessuna firma Apple. Il browser può eliminare dati locali/cache per pressione di spazio o impostazioni dell'utente; nessuna garanzia di conservazione indefinita. Il workflow pwa-pages.yml verifica il riavvio offline su Chromium e WebKit prima della pubblicazione. Impostare Settings > Pages > Source > GitHub Actions se non già attivo. Nessuna modifica a Running Fast. Prototipo in bozza, non release editoriale.

La pagina principale non presenta elenchi delle risorse candidate, numerazioni delle versioni o link alle release native. Conservare cronologia Git, release storiche e avvisi obbligatori. Le citazioni autentiche mantengono autore, opera e passo.

Offline restart fix: browser SQLite runs in the page to avoid shared worker reload dependencies. Browser persistence is local; use one active app tab to avoid concurrent writes (multi-tab preference writes are not yet guaranteed). Flutter bootstrap explicitly loads local CanvasKit and does not register the deprecated Flutter service worker. Chromium/WebKit tests close the first page and reopen offline in the same browser context.

Offline restart implementation: the SQLite WASM engine is embedded in a generated local JavaScript asset. The immutable dictionary is loaded in memory from the cached database at startup; settings, bookmarks and review state persist as a small localStorage JSON snapshot. No personal data is sent to any server. Browser storage may be cleared by the user or platform. Cross-tab concurrent editing is not supported. The offline restart test checks that preferences persist as well as dictionary lookups.

Offline test: both browser engines now restart after the local HTTP server is stopped and direct HTTP access is proven unavailable. Chromium additionally uses the synthetic offline switch; WebKit uses real origin unavailability to avoid its navigation-level simulated network error. Physical iPad airplane-mode testing remains required.

## Statistiche locali

Dalla barra superiore, l'icona a grafico apre la pagina Statistiche del vocabolario. Tutti i conteggi sono query del database installato: lemmi normalizzati, voci con omonimi, accezioni italiane, analisi, forme distinte, esempi d'autore, esempi didattici, locuzioni, note, schede grammaticali e accezioni medie per lemma. Funziona offline e non usa telemetria. Il bootstrap usa il builder B070 che conserva gli identificativi della base B068.
