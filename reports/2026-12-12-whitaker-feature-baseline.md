# L08 — Richiamo dei tratti grammaticali Whitaker, baseline v1
12 dicembre 2026. Ramo isolato experiment/l08-morphology-comparison; nessun merge in main.
CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48954419585, job 150568928713, esito positivo. Quattro test unitari. Port Python fissato a 7e92275f28998c68926a90c928e48ef69016ca39, nessuna distribuzione.
## Campione
Test UD r2.17 completi per CIRCSE, PROIEL, Perseus e UDante. 45.798 occorrenze con lemma e UPOS, escluse PUNCT/SYM, id non interi; 14.992 tipi ASCII idonei al motore (11.052 riconosciuti, zero eccezioni catturate). I tipi non elaborabili rimangono nel denominatore applicabile. UDante è latino letterario medievale (CC BY-NC-SA 3.0 secondo README upstream), corpus nuovo per questo benchmark, non dimostrato indipendente dalle fonti lessicali. Non usare dati gold per ricostruire il lemma.
## Metriche
Richiamo del lemma corretto solo Whitaker/adattatore v1: 30.396/45.798. La metrica per tratto richiede lemma normalizzato corretto e valore compatibile in almeno una analisi, non la scelta contestuale del valore. Il richiamo congiunto richiede UNA sola analisi con tutti i tratti gold selezionati; non accreditare combinazioni di tratti provenienti da analisi diverse. Nessuna equivalenza UPOS obbligatoria; non è accuratezza dell'intera analisi. Tense, Aspect, altri campi esclusi in assenza di mappatura verificata; valori sconosciuti dei campi selezionati rimangono nel denominatore.
| Corpus | Token totali | Lemma richiamato | Token con tratti selezionati | Lemma richiamato tra questi | Richiamo congiunto |
|---|---:|---:|---:|---:|---:|
| CIRCSE |11130|8097|9282|6594|5522|
| PROIEL |14091|9594|10009|6342|5479|
| Perseus |9120|6250|6929|4697|4191|
| UDante |11457|6455|7689|3908|3296|
| Totale |45798|30396|33909|21541|18488|
Richiamo congiunto 18488/33909 = 54.522%; condizionato alla presenza del lemma corretto 18488/21541 = 85.827%. 
| Tratto | Slot gold | Slot richiamati |
|---|---:|---:|
| Caso |24304|14850|
| Grado |3565|1706|
| Genere |23564|12926|
| Modo |7547|5528|
| Numero |31809|20425|
| Persona |9237|5531|
| Forma verbale |11027|7943|
| Voce |9892|7919|
Checksum e metriche per corpus nei log. No payload sorgente, no addestramento.
## Intervento successivo
Adattatore v2 opzionale: avverbi da prima radice lessicale secondo struttura upstream; sum soltanto su inflection unique verbale con firma esatta corrispondente a record esplicito esse del medesimo snapshot. Non trasferire tratti da un'analisi all'altra. V1 resta riproducibile, non modificare retroattivamente il confronto con LEMLAT. Test comparativo avviato, nessun miglioramento ancora certificato al momento di questo checkpoint.
Benchmark full e UDante per l'unione: https://github.com/kkongiu/LatinoItaliano/actions/runs/48954315588, ancora in corso al checkpoint. Non affermare che il 98% si generalizzi. Resta aperto il difetto di memoria LEMLAT, i gate L06/L08, licenze e validazione italiana.
