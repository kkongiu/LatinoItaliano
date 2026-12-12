# L08 — Whitaker v2 e valutazione esterna UDante
12 dicembre 2026. Ramo experiment/l08-morphology-comparison; nessun merge o rilascio.
## Adattatore Whitaker v2
CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48954631082 job 150569611281 riuscito; v1 riprodotto, v2 aggiunge ricostruzione avverbi e sum solo con corrispondenza esatta alla firma flessionale del modulo esse upstream. Nessuna modifica delle fonti.
| Corpus | Token | Lemmi v1 | Lemmi v2 | Joint v1 | Joint v2 |
|---|---:|---:|---:|---:|---:|
| CIRCSE | 11130 | 8097 | 8695 | 5522 | 5947 |
| PROIEL | 14091 | 9594 | 10697 | 5479 | 6061 |
| Perseus | 9120 | 6250 | 6820 | 4191 | 4319 |
| UDante | 11457 | 6455 | 7432 | 3296 | 3739 |
| Totale |45798|30396|33644|18488|20066|
Richiamo lemma 66.370% → 73.462%, +3248 occorrenze. Joint 18488→20066 su 33909 token con tratti selezionati. Zero eccezioni catturate in entrambe le versioni. Non è accuratezza contestuale; tratti Tense e Aspect non mappati. L'adattatore v2 non è ancora incluso nel benchmark combinato, che usa v1.
## UDante completo, adattatore v1
CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48954315588 job 150568609667 riuscito. 11457 token, 3928 chiavi distinte, 3914 tipi elaborabili dal motore, 14 non idonei (32 token, mantenuti nel denominatore); corpus letterario medievale, non test cieco di latino classico, non dimostrato indipendente dalle fonti lessicali. 3250 tipi riconosciuti da LEMLAT, 190 falliti, 297 occorrenze fallite, 556 crash incluse suddivisioni, 763 chiamate. Nessun output parziale utilizzato.
| Configurazione | Gold richiamati | Recall |
|---|---:|---:|
| Base | 8825 | 77.027% |
| Base + Whitaker | 9396 | 82.011% |
| Base + LEMLAT | 9876 | 86.201% |
| Unione | 10031 | 87.553% |
| Top 1 | 8457 | 73.815% |
| Top 3 | 9949 | 86.838% |
| Top 5 | 10019 | 87.449% |
Unione: +1206 rispetto alla base; 7250/11457 occorrenze ambigue. 7018/7231 sulle forme già presenti nei tre corpus sviluppo, 3013/4226 sulle forme nuove. Quest'ultima è una misura di novità della forma rispetto al campione precedente, non rispetto a dizionari o generatori. Il 98% del precedente benchmark frequente non si generalizza.
Prossimo: verificare job development della stessa CI, integrare v2 nel confronto senza sovrascrivere baseline, mappare tratti LEMLAT e tempo/aspetto con documentazione esplicita, ampliare copertura delle forme rare. Motore originale instabile, nessuna distribuzione, L06/L08 e licenze aperti. Rete neurale sospesa.
