# B133 esteso — Primo esito: le testate nell'OCR

Ciclo 15 dicembre 2026, 06:30 Europe/Rome. Confronto delle 60 testate del campione congelato in 187b217637af44eee370dba428b8872598069d1f con lo ZIP B132, SHA-256 `4ef8f4857d791fc8a1b27ca8b60705be8aa9fe56fa023c47d65c9fe2a86623b9`. Verificati hash delle etichette, corrispondenza delle 30 pagine e dimensioni DjVu esatte. La selezione delle righe è assistita dalle coordinate e controllata a vista: sono candidate le righe della colonna a ±1,8% dell'altezza della scansione, non quelle che contengono la parola attesa. Quando la riga geometricamente più vicina è una continuazione, si sceglie la riga effettiva nella stessa finestra. Si ignorano maiuscole, quantità/segni diacritici e rumore esterno al token; si conservano alterazioni interne, anche se simili. Gli indici degli omonimi sono valutati a parte.

| Testate, nel campione | Esatte | Non esatte |
|---|---:|---:|
| Toronto 1898, latino–italiano | 8/20 | 12 |
| Illinois 1896, latino–italiano | 9/20 | 11 |
| Calonghi–Rivoire 1895, italiano–latino | 18/20 | 2 |
| Totale | **35/60** | **25** |

Esatte per strato: ordinarie 20/36, cambi di colonna 6/12, cambi di pagina 9/12. I sette numeri di omonimo sono conservati, anche dove la parola è alterata. Nella direzione inversa, la testata *Conoscere* è integra; non prova che i traducenti o la ricerca nell'app siano corretti. Un caso frammentato non diventa esatto unendo i due token identificati.

Si sono allineati manualmente entrambi gli estremi per tutte le voci: sono un riferimento, **non** una misura di estrazione automatica dei confini. Rettifica terminologica: in una delle tre finestre di cambio pagina l'estremo esclusivo cade sulla pagina seguente ma il corpo termina già nella pagina precedente; due voci, non tre, continuano materialmente fra le pagine in questo strato. Le etichette e l'hash originali non cambiano. Resta da confrontare una vera estrazione con gli estremi e da giudicare significati ed esempi/citazioni, non sostituibili con una semplice somiglianza di stringhe.

Sei fixture locali e riproduzione byte-identica del riepilogo. Il repo contiene linee/indici ed esiti, non parole OCR, etichette o facsimili. Le 60 voci sono un campione stratificato, non uno stimatore della qualità complessiva dei volumi. La PWA e main non sono stati toccati; l'OCR inverso è il candidato migliore da approfondire, non materiale validato per pubblicazione. L06 resta aperta.
