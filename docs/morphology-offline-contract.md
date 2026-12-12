# L08/L09 — Contratto di integrazione morfologica offline (proposta)
12 dicembre 2026. Non è un'approvazione per la release.
## Separazione dati
Ogni sorgente rimane un componente SQLite distinto, con manifest e diritti verificati prima di qualsiasi distribuzione. L'identità completa di una candidatura include source_key, snapshot, source_lemma_id, forma originale, chiave normalizzata, categoria e tratti grammaticali originali. Una chiave condivisa non autorizza fusione di omonimi né equivalenza fra categorie grammaticali diverse.
La ricerca usa indici di forma nei componenti locali, aperti in sola lettura. Il coordinatore confronta chiavi in memoria; nessun indice trasversale persistente, nessuna duplicazione di glosse. Se una fonte è assente o non autorizzata, fallback esplicito, non download automatico. L'analisi non deve dipendere da MariaDB, Python, rete o motori nativi instabili sul tablet.
## Risultati
Mantenere tutte le alternative e provenienze, anche quando si evidenziano le prime tre. Ordinare deterministicamente; accordo tra fonti come indizio, non probabilità, poiché possono condividere dati storici. Non mostrare il ranking come certezza grammaticale; una chiave può rappresentare più lemmi omonimi e più analisi.
Eventuali costrutti o casi grammaticali non decodificabili restano tali. Distinguere forma sconosciuta, componente assente, errore di accesso e candidati senza voce italiana validata.
## Verifiche prima dell'integrazione
1. Confrontare unione e cascata sullo stesso campione; usare recall gold, quota di occorrenze ambigue, candidati medi, max, richiamo top1/top3/top5. Misurare recuperi complementari e persi.
2. Estendere a tutti i tipi di un corpus e a opere tenute fuori dallo sviluppo. Valutare accuratezza di POS, caso, numero, genere, tempo, modo, voce e persona con mappature esplicite; non assumere equivalenza fra schemi.
3. Verificare che ogni lemma restituito punti a una voce realmente consultabile, non solo a una chiave presente in un formario. Separare richiamo del lemma e copertura del vocabolario italiano.
4. Validare su dispositivi fisici a bassa potenza: avvio a freddo, latenza p50/p95, RAM, spazio e modalità aereo dal primo avvio. Obiettivo p95 ricerca 200 ms, da misurare, non risultato.
5. Verificare gate di licenza, contenuto editoriale e attribuzioni. Nessuna integrazione in app pubblicata finché aperti.
## Decisione sperimentale corrente
Non imporre cascata sui soli risultati assenti senza misurarne la perdita: una parola può avere candidati ma nessuno corretto. La graduatoria non deve nascondere le alternative. LEMLAT, con crash noti, al massimo precomputazione isolata; non incorporare il binario. Nessun addestramento.