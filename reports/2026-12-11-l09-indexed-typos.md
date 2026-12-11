# L09 — Ricerca di refusi con indice locale

## Esito tecnico
Il prototipo seleziona i candidati con una tabella SQLite di firme a una cancellazione, poi conserva il filtro esistente di distanza ≤1 e la classificazione come suggerimento. Nessuna correzione silenziosa e nessun cambiamento a ricerca esatta, forme flesse, profili o preferenze. L'asset lessicale dimostrativo ha un nuovo nome locale per non riusare la copia precedente; il DB delle preferenze non cambia. Non si aggiungono dipendenze, dati lessicali di terzi o servizi.

## Verifiche
- Due test Python su SQLite in memoria: richiamo esaustivo dei candidati a un singolo refuso su un piccolo alfabeto, chiave indicizzata e omonimi conservati.
- Verifica SQL sulle 111 identità del pilota reale: tutti e quattro i refusi di esempio di `puella` trovano il candidato; `integrity_check` positivo; 12 KiB di pagine aggiuntive per l'indice nel database di prova, senza il testo delle accezioni.
- Prova sintetica, non benchmark tablet: 50.000 chiavi casuali, 400 query mutanti con candidato corretto, 9.523.200 byte di pagine aggiuntive, p95 della sola query su SQLite in memoria 0,057 ms. Non è la latenza del client né una misura sul lessico esteso.
- Aggiunta una regressione Flutter/SQLite per i quattro tipi di refuso e il piano indicizzato. La patch richiede CI Flutter: Flutter/Dart non sono disponibili nell'ambiente locale di questa prova. Il run precedente, non sulla patch, ha compilato Android e iPad simulatore ([run 48882173665](https://github.com/kkongiu/LatinoItaliano/actions/runs/48882173665)).

## Ripresa
Verificare il ramo in CI prima dell'integrazione e misurare indice e latenza su un corpus autorizzato e tablet reali (L16). Restano aperti L09 sulla ricerca inversa a scala reale e, con precedenza per le definizioni da distribuire, L06–L07: estrazione Calonghi, fonti puntuali e revisione indipendente del pilota. Il pacchetto resta DEMONSTRATION_ONLY. Non dichiarare una release né prestazioni su dispositivi.
