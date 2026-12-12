# Calonghi — Scheda visiva separata dall'OCR

12 dicembre 2026 · L06, ramo Dot di audit. La scheda è uno strumento per annotare le sei finestre già campionate (12 scansioni, 24 colonne); non contiene nuove letture. Lavora su coordinate tipografiche, non sul testo. Nessuna approvazione, valutazione del classificatore o pubblicazione di fonti.

```sh
M=data/audit/calonghi-boundary-holdout.json
python3 pipeline/prepare_visual_worksheet.py --manifest "$M" > /tmp/calonghi-scheda.json
python3 pipeline/prepare_visual_worksheet.py --manifest "$M" --worksheet /tmp/calonghi-scheda.json
# Solo dopo aver annotato tutte le finestre da facsimile e prima di aprire l'OCR:
python3 pipeline/prepare_visual_worksheet.py --manifest "$M" --worksheet /tmp/calonghi-scheda.json --freeze
```

Per ogni colonna effettivamente esaminata, aggiungere `[scan, colonna]` a `checked_columns`. Per ogni inizio di voce visibile registrare `scan`, `column`, `visual_line` (riga di stampa nella colonna, non riga OCR), `visual_character` (posizione del primo carattere nella riga, numerata da 1) e `kind: "start"`; usare `"uncertain"` per i dubbi senza scartarli. Ordinare i marcatori per scansione, colonna, riga, carattere. Segnare il margine sinistro come `continuation` oppure `starts_entry`, il destro come `continues` oppure `ends_entry`, poi cambiare lo stato in `complete`. Se il margine resta incerto, non dichiarare completata quella finestra. Eventuali nomi dei lemmi o note omonimiche vanno tenuti separati, in locale, con le stesse coordinate. Per gli intervalli completi, il punto successivo certo è il limite esclusivo soltanto quando non c'è alcun marcatore incerto in mezzo; gli estremi parziali restano separati. Nulla è dedotto dal numero di righe OCR.

Il controllo rifiuta coordinate ripetute o estranee alla finestra, campi liberi e finestre aperte al congelamento. Usa una firma SHA-256 del JSON canonico per vincolare la scheda al manifest e poi i marcatori alla versione congelata: non è una firma personale, né una garanzia di indipendenza o correttezza lessicografica. Dopo il congelamento, allineare le coordinate all'OCR in un file separato, tenere anche i non allineabili, e verificare i marcatori con un secondo revisore prima di misurare le soglie già fissate. Fino a quel momento il gate L06 resta aperto.

Verifica locale: sei test mirati; CLI sul manifest reale crea sei finestre aperte, accetta la scheda vuota come lavoro non iniziato e rifiuta di congelarla. Nessuna trascrizione o immagine aggiunta al repository, ramo editoriale C08 invariato.
