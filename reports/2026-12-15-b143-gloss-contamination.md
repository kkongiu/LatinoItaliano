# B143 — non basta il primo filtro delle glosse (15 dicembre 2026)

B142 è già sul ramo editoriale a e9c344ce. Questa prova riguarda invece le glosse effettivamente consultabili nella B130: non è un test del ranking inverso B142. Il database pubblico, il ramo editoriale, main e Pages non cambiano. L06 resta aperta.

Il confronto usa la B130 con SHA-256 nel risultato allegato e il [preflight di guardia](2026-12-14-b130-draft-guard.md). Su copia locale ho annullato la quarantena preesistente delle 1.016 righe e confrontato logicamente tutte le 54 tabelle con l'originale: identiche, integrità e chiavi esterne valide. Poi ho testato l'isolamento delle 20 nuove righe giudicate, con verifica degli ID esatti e rollback. Nessun testo rimosso o riscritto nella sorgente.

Prima della lettura ho fissato un pannello di 30 output distinti dal database: 20 con flag di lunghezza, ma fuori dalla vecchia quarantena, e 10 senza flag. Nel primo gruppo ho trovato 18 frammenti di istruzione automatica accodati alla glossa e due ripetizioni degeneri. Nel secondo sette forme sono plausibili all'ispezione, tre incerte, nessuna validata. Il campione è deliberatamente stratificato e per output, non un tasso di falso positivo dell'intero lessico né una misura della sensibilità generale. I 20 output contaminati possono comunque iniziare con un traducente utile.

Il marcatore letterale finale risulta in **4.344 righe** (2.907 testi distinti, 3.093 voci), di cui **4.339 fuori dalla precedente quarantena**. È una coda da rivedere, non 4.344 traduzioni dimostrate sbagliate. Non tagliare automaticamente il marcatore né sopprimere tutto il gruppo: prima confrontare il prefisso con l'originale e misurare la copertura persa. Nessuna promozione editoriale.

Riproduzione: genera manifest e copia isolata usando le CLI del [controllo precedente](2026-12-14-b130-short-output-review.md). Quindi usa `b143_review.py verify BASELINE MANIFEST PANEL --judgments JUDGMENTS --trial ISOLATED --restored NEW_LOCAL_COPY`. Gli input locali usati per manifest e copia isolata avevano digest `5461942a6cf8dbcdc67b3553ec0fbb2d32e7b815c031ccce1ac3c3f4e49e056c` e `e6649aef4cf493378ff66c6c31ee90d8dd7327f6ae6e65ad7556399437108ffc`. Sono archiviati codice, ID/hash e risultati, non il testo del lessico né database. L'opzione inspect stampa il pannello esclusivamente per revisione locale.

Passaggio B144: verificare separatamente il percorso morfologico per `discipulis` e i casi vicini su dati con provenienza, senza usare una glossa automatica come prova; mantenere il difetto B143 come blocco editoriale per B146.
