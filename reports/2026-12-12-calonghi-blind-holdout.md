# L06 — Campione cieco per i confini delle voci Calonghi

Il test precedente misurava 1/8 intervalli esatti su voci scelte a mano per la loro difficoltà. Quel dato non va usato come stima per il dizionario. Questo ciclo prepara un campione nuovo prima di modificare il punteggio. Il campione è **da annotare**, non è un risultato di accuratezza o un'approvazione L06.

## Come è stato scelto

- Due edizioni latino–italiano (1896 e 1898), tre finestre di due scansioni consecutive per edizione; una finestra per ciascun terzo dell'intervallo tra le prime e le ultime ancore note.
- Scelta deterministica con seed 20261212 e ordine SHA-256; esclusi gli intorni di due scansioni delle ancore precedenti. Il filtro di almeno 100 righe OCR per scansione esclude le pagine poco dense. Non assume che i blocchi PAGECOLUMN coincidano con le colonne tipografiche, spesso spezzate dall'OCR.
- Il risultato contiene pagine, collegamenti ai facsimili, conteggi strutturali e checksum; non contiene parole OCR, immagini, suggerimenti del classificatore o nuove definizioni.
- Non è un campione dell'intero alfabeto e privilegia le pagine dense. Le due edizioni sono correlate: i risultati andranno riportati per edizione, senza trattare tutte le occorrenze come indipendenti.

## Come annotare senza vedere le previsioni

1. Aprire solo i facsimili nel [manifest delle finestre](../data/audit/calonghi-boundary-holdout.json). Leggere nell'ordine tipografico, da sinistra a destra, includendo il passaggio da una colonna/pagina alla successiva.
2. Marcare tutti gli inizi di voce nel tratto esaminato, comprese le voci di una riga, i rinvii e gli omonimi numerati. Distinguere gli inizi effettivi dai titoletti di pagina, dalle citazioni e dalle sottoaccezioni. Registrare a parte le continuazioni senza inizio e le voci senza successore visibile. Non contarle come intervalli completi.
3. Per ogni voce completa conservare lemma, omonimo, primo carattere di inizio ed estremo esclusivo alla successiva voce, con scan, colonna e riga visiva; non trascrivere la definizione. Conservare separatamente i casi dubbi. Allineare ai numeri di riga DjVu solo dopo aver congelato le annotazioni visive; marcare come non allineabili quelli senza una riga OCR corrispondente. Non sostituirli con successi.
4. Confrontare con entrambe le soglie già fissate (4 e 7) solo dopo la revisione indipendente delle annotazioni. Riportare inizi, falsi tagli interni, intervalli esatti, righe non mappabili e passaggi tra colonne/pagine per edizione. Nessuna promozione di voci da questo test.

## Riproduzione

```sh
python3 -m unittest discover -s pipeline -p 'test_*.py'
python3 pipeline/prepare_boundary_holdout.py \
  --sources data/audit/calonghi-anchor-sample.json \
  --ocr-dir /percorso/locale/djvu --seed 20261212
```

Con i due DjVu locali e gli SHA-256 del manifest la CLI ha generato lo stesso risultato byte per byte in due esecuzioni. Dodici test locali, inclusi determinismo, esclusione delle vecchie ancore, blocco con snapshot diverso e assenza di testo OCR nell'output. I rami editoriali correnti (fascicolo delle 345 accezioni) e L08 (motore morfologico) non sono stati modificati. Nessun aggiornamento all'app o alle licenze.
