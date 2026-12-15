# B133 — Misura indipendente dei confini OCR

15 dicembre 2026, ciclo 09:30 Europe/Rome. Secondo dei quattro controlli sulle 60 voci congelate. Snapshot ABBYY B132 e riferimenti manuali B133 invariati, come nel report delle testate. I riferimenti sono gli indici riga dello snapshot allineati visivamente alle scansioni: non una trascrizione automatica.

Il programma propone le testate guardando solo le 30 immagini *indirettamente* tramite le geometrie e il testo del rispettivo OCR: per generare candidati riceve soltanto il catalogo delle pagine, senza coordinate o lemmi delle voci. Usa ordini fisici pagina→colonna sinistra→destra→y, margine robusto e marcatori grammaticali/morfologici. Limiti fissi del baseline: banda verticale 6,5–94%, distanza dal margine mediano ≤2,3% della larghezza; virgola con marcatore, oppure numero con marcatore grammaticale. Nessun recupero da vocabolario o ottimizzazione sui punteggi. Lo scoring separato confronta la prima testata prevista e la successiva con inizio e fine esclusiva congelati. Un candidato intermedio rende errato l'intervallo. Testa e fine rilevate separatamente non implicano un intervallo esatto.

| Campione | Inizi | Fini rilevate | Intervalli esatti |
|---|---:|---:|---:|
| Toronto 1898 | 7/20 | 7/20 | 3/20 |
| Illinois 1896 | 7/20 | 8/20 | 5/20 |
| Italiano–latino 1895 | 0/20 | 0/20 | 0/20 |
| Totale | 14/60 | 15/60 | 8/60 |

Ordinario 7/36, passaggio di colonna 1/12, finestre a cavallo di pagina 0/12. Sono strati deliberatamente scelti, non una stima per il volume intero. Il contatore accessorio di possibili spezzature nel file JSON usa l'ordine degli ID solo per intervalli nella stessa colonna con estremi crescenti: non è una misura globale di falsi positivi. Il risultato italiano–latino riguarda un'euristica orientata alle testate latino–italiano; non contraddice le 18/20 testate leggibili quando si sa già dove guardare. Nessuna voce importata o validata.

Riproduzione: `python -m unittest -q test_b133_boundary_baseline.py`; `python b133_boundary_baseline.py predict B132.zip b133-scan-inventory.json` e poi `python b133_boundary_baseline.py score b133-boundary-candidates.json b133-frozen-coordinates.json b133-ocr-line-selections.json`. Due fixture e replay identico dei due JSON. L'archivio OCR non è incluso: i JSON conservano geometrie/indici, senza parole o trascrizioni. Per la prossima misura, distinguere preservazione del significato e riconoscibilità di esempi/citazioni su span allineati manualmente: non scartare i 52 casi falliti dal controllo semantico solo perché il baseline non produce l'intervallo. Se si sviluppa un rilevatore inverso, convalidarlo su pagine mai usate per sviluppo. L06 e PWA pubblica invariate.
