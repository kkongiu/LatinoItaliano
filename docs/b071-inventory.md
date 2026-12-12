# B071 — Acquisizione riproducibile e inventario preliminare
12 dicembre 2026. Non è un rilascio lessicografico.

La precedente pipeline L06 aveva già acquisito LEMLAT, Whitaker e WordNet in staging. B071 confronta il B070 originale con LiLa e Lewis & Short, senza trasferire testi esterni nel repo o nella PWA. La risorsa LiLa dichiara CC BY-SA 4.0 e distingue lemma, hypolemma, rappresentazioni scritte, POS e varianti. Il nuovo manifesto fissa revisioni e hash disponibili; il runner calcola SHA256 e verifica anche il blob della licenza LiLa. Per Lewis & Short verifica il SHA256 già rilevato in L02. Nessuna promozione di snapshot.

Il conteggio usa rdfs:label di identità LiLa esplicitamente tipizzate Lemma, esclude hypolemma, tiene separate rappresentazioni scritte, POS mancanti, nomi propri e collisioni. Lewis & Short: normalizzazione conforme all'app, candidati a parola singola, conteggi TEI di sense e cit non equiparati a traduzioni o esempi verificati. Le intersezioni sono solo coincidenze di chiave. Non si scelgono automaticamente i primi 50.000 lemmi in ordine alfabetico: B072 dovrà ordinare per rilevanza, attestazioni e qualità con revisione delle varianti.

Esecuzione: workflow B071 pinned source inventory; test sintetici, baseline B070, download temporanei, report aggregato. Nessun dump, lista di candidati o SQLite esterno pubblicato come artifact. Dipendenza rdflib 7.1.4 soltanto per staging. I dati del report sono misure di candidati, non una certificazione linguistica. Il completamento effettivo è subordinato al run CI.
