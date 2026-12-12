# Calonghi — facsimili del campione bloccati per l'audit

12 dicembre 2026 · L06, ramo Dot di audit. Scaricate e decodificate le 12 scansioni JPEG delle sei finestre già selezionate: sei per l'edizione 1896 (dizionariolatino02geor) e sei per l'edizione 1898 (dizionariolatino00calouoft). I file sono rimasti locali; il registro conserva solo identificatore, URL, dimensioni e SHA-256. Non contiene trascrizioni, immagini di fonte, nuovi suggerimenti lessicali o approvazioni di licenza.

Il primo riscontro visivo sulle scansioni 131–132 dell'edizione 1898 conferma quattro colonne di stampa numerate 239–242, con continuità fra fondo della colonna 240 e testa della 241. È un riscontro preliminare sul facsimile; non è il censimento degli inizi di voce e non vale come doppia revisione. Nessun OCR di queste pagine è stato aperto durante il riscontro. Le sei finestre restano aperte nella scheda visiva.

## Riproduzione

Richiede Python con Pillow (solo ambiente di audit; nessuna dipendenza aggiunta all'app). Salvare in una cartella locale ciascun URL del registro come `{edition}-{scan}.jpg`.

```sh
python3 pipeline/verify_facsimiles.py \
  --manifest data/audit/calonghi-boundary-holdout.json \
  --images /cartella/locale \
  --compare data/audit/calonghi-facsimile-inventory.json
```

Doppio passaggio sul manifest reale: tutti i 12 JPEG decodificati, nessun duplicato, output identico byte per byte. Prove negative locali: file mancante, HTML, JPEG troncato e immagine duplicata rifiutati. Una modifica del JPEG servito dall'archivio fa fallire il confronto: rieffettuare l'audit della resa e non assumere intercambiabilità delle coordinate. Il registro blocca la versione dei byte ricevuti; non autentica da solo il numero di scansione né la qualità editoriale.

Prossimo passo: numerare righe di stampa, completare i marcatori visuali, fissare la scheda prima di qualsiasi allineamento con OCR e ottenere una revisione indipendente. Non usare il confronto storico B05.1 (candidati da OCR per chiave) come verifica di questa scheda o come prova semantica. Il gate L06 rimane aperto.
