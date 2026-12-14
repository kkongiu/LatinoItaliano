# B132 — Riscontro visivo mirato di quattro inizi di voce
14 dicembre 2026. Copia Toronto 1898, archivio [B132](https://github.com/kkongiu/LatinoItaliano/actions/runs/49265002705) e facsimile [Internet Archive](https://archive.org/details/dizionariolatino00calouoft). SHA-256 OCR XML: 97682f3eda92c788867219a53978537886132f59839930ab34c3a53f40176838. Nessun testo o immagine inclusi.

Campione mirato per posizione (non cieco, non casuale). Ho confrontato ritagli della scansione e la tavola centrale completa con le righe OCR dentro ciascun oggetto `usemap`. Indici riga da 0; foglia digitale, non numerazione a stampa. Nel controllo testata ignoro segni di quantità vocalica, mai le lettere né il numero di omonimo.

| Foglia / riga | Verifica visiva | Confronto OCR |
|---|---|---|
| 64 / 124 | Inizio del lemma nella colonna destra | Testata riconoscibile; sequenza greca corrotta. |
| 766 / 109 | Primo inizio numerato, colonna destra | Testata e numero riconoscibili; il successivo inizio è quattro righe più sotto. |
| 766 / 113 | Secondo inizio numerato, stessa colonna; voce non conclusa al piede della tavola | Testata e numero riconoscibili; non unire al precedente né chiudere per fine foglio. |
| 1466 / 40 | Inizio riconoscibile in grassetto | Due lettere OCR sostituiscono una lettera della testata; il match esatto perde la voce. |

Totale: quattro inizi sulle immagini; tre testate recuperabili su quattro mediante trascuranza dei diacritici. Misura diagnostica solo per questi punti, non accuratezza globale, recall di un algoritmo di segmentazione, copertura semantica B130 o pubblicabilità. Separare identità omonime, ordine di colonne, continuità fra foglie e categorie di errori. Prima di scegliere correzioni automatiche: campionamento cieco con casi negativi e verifica di entrambe le foglie ai confini. Nessun dato importato o distribuito.

## Controllo aggiuntivo, immagine prima dell'OCR
Sulla colonna sinistra della stessa tavola 766 (già disponibile) ho scelto due voci consecutive osservando il grassetto e prima di interrogare le rispettive righe OCR. Le testate alle righe 23 e 31 coincidono entrambe secondo lo stesso criterio ortografico. Le righe 24–30 sono la continuazione della prima: anche due parole in corsivo o grassetto nella descrizione non aprono una voce. Questo controllo non è indipendente per foglia, ma le due testate non sono nel gruppo di ancore sopra e non sono state scelte in base al loro esito OCR.
