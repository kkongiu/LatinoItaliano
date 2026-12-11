# Prototipo tablet — sviluppo locale

Stato: v0.1.0 compilato con successo per Android debug e iPad simulatore il 2026-12-11. v0.2.0 aggiunge schede grammaticali, spiegazioni collegate alle forme e ripasso locale facoltativo; build/test successivi da verificare. Non è un vocabolario scolastico validato.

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

Bootstrap crea i progetti nativi sotto build/ e copia codice e database SQLite dimostrativo. Per rigenerare spostare la precedente directory build/flutter_app; nessuna cancellazione automatica. Per dispositivi reali usare firma e toolchain appropriate; nessuna distribuzione store automatizzata. L'asset include solo dati editoriali demo originali (100 lemmi, 111 record, 331 gruppi, 25 analisi, 14 temi, 3 esempi). Nessun dump di terzi.

## Funzioni
- Lookup esatto, prefisso, varianti i/j v/u e refusi di distanza 1, con distinzione esplicita. Ricerca inversa semplice; indice SQLite per i candidati a un singolo refuso (inserimento, cancellazione, sostituzione o trasposizione); i risultati sono verificati con la distanza di modifica e non sostituiscono la query.
- Forme ambigue mantenute (es. rosae, vis), omonimi distinti.
- Layout tablet adattivo, testo scalabile, interlinea, spaziatura, tema scuro, concentrazione reversibile, ripresa query/voce facoltativa, segnalibri locali.
- 15 profili indirizzo-anno e neutralità; solo scientifico II e classico IV hanno priorità editoriali dimostrative. Non rappresentano programmi nazionali rigidi; argomenti e istituto specifico da aggiungere.
- Schede grammaticali e ripasso v0.2 con stato locale, senza account, timer, classifica, notifiche o modalità restrittiva.
- SQLite lessico read-only; preferenze e ripasso separati. Test di migrazione non distruttiva e stabilità bookmark tra versioni future ancora necessari.

## Limiti
Primo CI Android/iPad simulator dimostra compilazione, non installazione offline, performance o conformità di accessibilità. Nessun test su dispositivi fisici o utenti. Nessuna sintesi vocale ancora implementata; verificare voci effettivamente locali su entrambi i sistemi. Il database è DEMONSTRATION_ONLY e viene respinto dal gate di release editoriale. Non usare durante verifiche scolastiche come vocabolario definitivo. Nessuna traduzione automatica delle versioni.
