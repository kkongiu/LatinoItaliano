# B133 — Perché mancano otto testate nel primo controllo
14 dicembre 2026. Segue il [campione delle nove immagini](2026-12-14-b133-bookreader-audit.md) fissato in `3c04df1ab8a8689bd6cd10d63d2c9220392d5252`. Rilette le immagini e le righe OCR vicino alla stessa altezza; confermati foglia, lato visuale e posizione. La tabella pubblica coordinate e classi, non il testo. Metodo diagnostico post-hoc, non nuova validazione indipendente.

| Edizione / BookReader | Lato | Riga DjVu da 0 | Cosa ha fatto fallire la regola |
|---|---|---:|---|
| Toronto 1898 / 808 | S | 5 | Testata alterata, preceduta anche da un segno OCR estraneo. |
| Toronto 1898 / 808 | D | 85 | Testata esatta: il primo glifo è a x=1079 con metà pagina a 1156. |
| Toronto 1898 / 1374 | S | 4 | Testata in un token non corrispondente. |
| Toronto 1898 / 1374 | D | 72 | Testata esatta: il primo glifo è a x=1153 con metà pagina a 1156. |
| Illinois 1896 / 221 | D | 73 | Testata in un token non corrispondente; un'altra occorrenza più avanti nella stessa riga è parte della voce, non la testata. |
| Illinois 1896 / 595 | D | 72 | Testata frantumata e resa non corrispondente anche concatenando i frammenti. |
| Illinois 1896 / 1376 | S | 8 | Testata frantumata e resa non corrispondente anche concatenando i frammenti. |
| Illinois 1896 / 1376 | D | 76 | Testata in un token non corrispondente. |

**Due degli otto mancati erano errori del nostro filtro di colonna, non del riconoscimento del testo.** Restano quattro testate OCR non corrispondenti nel token individuato e due sia frammentate sia non corrispondenti. Dei tredici inizi visivi, cinque erano passati alla prima regola e altri due sono recuperabili con riscontro posizionale manuale: non è una stima del recall, né una nuova regola convalidata. Il caso con la stessa stringa più avanti sulla riga mostra perché cercare la parola ovunque sovrastimerebbe il recupero dei confini.

Il CLI ricontrolla che l'archivio, le etichette locali e gli otto disaccordi coincidano col campione iniziale; rifiuta duplicati e verifica la mappa, le dimensioni, la prossimità verticale e il riscontro del token o dei frammenti. Quattro fixture locali e controllo reale sulle otto righe. Nessun aggiornamento PWA, nessuna importazione o evidenza a favore di un rilascio L06. Prossimo: confrontare colonne e confini su nuove immagini, includendo un metodo geometrico per la colonna (non x<metà), continuazioni senza testata, omonimi e voci a cavallo di colonna/pagina, prima di B134.
