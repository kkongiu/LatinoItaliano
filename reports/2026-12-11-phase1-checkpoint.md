# Fase 1 — checkpoint 2026-12-11, 22:26 CET

## Risultati verificati
| Attività | Esito | Evidenza |
|---|---|---|
| L05.1–L05.2 Calonghi | Estrazione e allineamento candidato | https://github.com/kkongiu/LatinoItaliano/actions/runs/48878364740 |
| L05.3 Kaikki | Import staging verificato | https://github.com/kkongiu/LatinoItaliano/actions/runs/48878515181 |
| L05.3 Forcellini | Verifica del pacchetto v1.3, escluso come fonte dati offline immediata | https://github.com/kkongiu/LatinoItaliano/actions/runs/48879125485 |
| L06 Pilota v0 | Bozza italiana e build SQLite verificata | https://github.com/kkongiu/LatinoItaliano/actions/runs/48879065243 |

## Calonghi
SHA256 ABBYY 16fd4927040e55938370877f495a7a2fd98a37810370ffc97dd3ff8189a7b5d7. 1470 pagine XML, 204509 righe non vuote nei blocchi Text con bounding box. 22025 candidati di inizio voce: 16661 solo inizio paragrafo, 352 inizio riga in grassetto, 5012 inizio paragrafo in grassetto. 8839 chiavi normalizzate distinte; 97/100 parole del pilota hanno almeno un candidato, non necessariamente la voce corretta. Mancanti accipio, rosa, venio. Non confondere le 232 righe fuori dai blocchi Text con righe recuperate. L'ordine delle colonne e i confini delle voci restano da verificare sulle immagini originali. Nessun testo OCR redistribuito.

## Kaikki
90300 record, 162314 sense, 10653 gloss candidate, 151580 form target, 81 non classificati, 5214 chiavi normalizzate con gloss candidate, 1161 chiavi bersaglio delle forme senza gloss corrispondente. SQLite integrity ok. Snapshot SHA256 b6c6ea08ed3fc6defa8d8b69cf5d65da6b09e4c24e347692aeea2a6351ead8cb. Staging 149770240 byte, non distribuire. Form target non equivale ad analisi morfologica verificata.

## Forcellini
Release v1.3: Forcellini-html.zip, 152717 byte, SHA256 6a17066ec435a79d6f78a58b38d9b9f11d4b881becb8bde2022e18a8c138a0e4. Quattro file HTML/JS/CSS, riferimenti a lexica.linguax.com, nessun archivio lessicale separato. Non è stato individuato un database completo locale in questo pacchetto; non usarlo come base offline. Valutare altre edizioni o trascrizioni con licenza documentata, senza scraping massivo del servizio.

## Pilota italiano v0
data/pilot/draft-v0.jsonl: 100 lemmi del campione congelato, 111 record, 331 gruppi di significato italiani, 0 definizioni validate. Bozze originali non allineate alle fonti, senza riferimenti verificati. build_pilot_draft.py crea SQLite di 151552 byte e verifica copertura del campione, omonimi distinti (cum, ius), esclusione della forma vis come lemma verbale, FK e integrity. Marcatura DEMONSTRATION_ONLY. Uso consentito per sviluppo e test dell'interfaccia, non come vocabolario definitivo.

## Gate fase 1
Chiusa la prima costruzione tecnica del pilota, NON la fase lessicografica completa. Restano obbligatori:
- Validazione licenze a livello di snapshot e attribuzioni; archivio persistente dei raw autorizzati.
- Ricostruzione delle voci Calonghi e verifica manuale a campione su scansioni; allineamento semantico conservativo.
- Redazione completa e revisione indipendente del pilota 100 lemmi con fonti puntuali, esempi, reggenze, paradigmi; verifica delle etichette didattiche.
- Solo dopo superamento del gate L06, estensione L07 a lotti. Nessuna promozione automatica di bozze.
- Il prototipo Flutter e il motore possono procedere in parallelo su dati DEMONSTRATION_ONLY, senza dichiarare il lessico pronto.

Non occorre una scelta dell'utente per proseguire con i passi tecnici. Non risultano test filologici eseguiti da revisori indipendenti.
