# B172 — segmenti di glossa nella ricerca italiano → latino

**Esito: non promuovere.** La variante rimedia al sorpasso osservato per «terrore» in B171, ma peggiora «dolore» sul campione nuovo. Non modifica contenuti, fonti, applicazione pubblica o moduli di morfologia.

## Metodo

- Baseline B168 esatta: `app.js` SHA-256 `a71a0086cf93d2ca4c7ef1a0d2f2d9ecdbea4dfc0386e6e5f34d98c3d7cb1797`, vocabolario `a3310edf79289d775ce658df09a62263f8e923426b700e11d94e69099b0464f9`. B171 riprodotta con il patch B170 e i quattro rinvii B171, JS `f793859c2eeeb459691e5c257917705488bd7da3571a018d42f0d9833a649203`.
- B172 da B171, solo JavaScript: riscontro esatto di un termine in glossa formata interamente da 2–4 elementi alfabetici singoli separati da virgole. Il termine intero pesa 5; glossa intera esatta 6, prefisso di frase 4, rinvio 3, sottostringa 2. Nessuna promozione per virgola in parentesi, in frase o con punto e virgola. Non implica equivalenza semantica dei sinonimi.
- Il protocollo con 12 chiavi nuove e target plausibili precede gli output, SHA-256 `228591b1d7ce95476f23ab051d3d80979f5ac5b6b38b08519beefaf71f8579f2`. Non sovrapposto alle chiavi nei protocolli B169–B171; non è revisione indipendente, né giudizio di completezza semantica. La sonda diretta chiamata «osanna» nel protocollo è stata corretta nel solo harness in `hosanna`, lemma latino; il primo tentativo si era fermato sul controllo di presenza e non aveva emesso risultati. Nessuna modifica alle 12 chiavi o ai loro target.
- Riproduzione delle tre varianti dal form su HTTP locale con Chrome headless 145.0.7632.6, viewport 768×1024; due risultati identici. Fixture Node: 4 asserzioni su priorità, esclusione dei segmenti contestuali e accenti, più `node --check`. Confronti invariati per tre negativi, sette ricerche latine dirette, forma `amabamus`, elenco completo 35 novità. Nessuna verifica reale iPad/offline o CI per il browser.

## Misure

| 12 nuove query | B168 | B171 | B172 |
|---|---:|---:|---:|
| Target tra i risultati | 12 | 12 | 12 |
| Target primo | 9 | 9 | 10 |
| Target tra i primi 5 | 11 | 11 | 12 |

Stesso insieme integrale di risultati e stesse schede per tutte le 12 query (nessun taglio a 60). `ira` passa da 17ª a 1ª e `timore` da 2ª a 1ª, ma `dolore` passa da `dolor` primo a secondo: `luctus` ha «lutto, dolore» e guadagna il livello 5 contro «dolore fisico», livello 4. Il guadagno medio non supera il requisito di nessun peggioramento. Nella regressione nota `terrore`, `formido` e `terror` tornano davanti al rinvio `pavor`; `mestiere`, `nuvola` e `burrasca` restano recuperabili. Candidato SHA-256 `b91ebbbf325910f54ba4c5dbde6542f721a0c5407ca4ba369282bdf226b17ab4`.

Prossimo passo: testare separatamente primo segmento e segmento secondario rispetto a prefissi di glossa. Usare «dolore» e «terrore» solo come regressioni di sviluppo, e congelare un nuovo campione che controbilanci ordine, polisemia e tipo di glossa. In alternativa avanzare su tablet/accessibilità. Non pubblicare B172, non modificare beta B168, B130 o main.
