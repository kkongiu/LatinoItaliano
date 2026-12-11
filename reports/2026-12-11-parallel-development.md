# Checkpoint sviluppo parallelo — 11 dicembre 2026

## Risultati verificati
- L01: evidenze pubbliche di licenza documentate in docs/source-rights.md; Lewis & Short Perseus CC BY-SA 4.0, Wikizionario CC BY-SA 4.0/GFDL, Calonghi storico PD. Condizioni di redistribuzione dei singoli derivati e attribuzioni finali non ancora chiuse.
- L05.1–L05.2: nuovo ranking confini Calonghi (https://github.com/kkongiu/LatinoItaliano/actions/runs/48881564109): 204509 righe, 17324 low, 6109 medium, 3561 high, 8814 chiavi candidate distinte; pilota 97/100 almeno un candidato, 89/100 score >=4, 37/100 score >=7. Diagnostica Wikisource 769/1081 mostra diversi mancati allineamenti, offset pagina da verificare. Non sono probabilità di accuratezza. Nessuna voce Calonghi validata.
- L06: demo 100 lemmi, 111 record, 331 gruppi di significato, 25 analisi, 14 temi, 3 esempi. 15 profili indirizzo-anno, priorità demo per 2 soli profili. Integrità SQLite ok; gate release correttamente respinge demo (https://github.com/kkongiu/LatinoItaliano/actions/runs/48880664264). Zero definizioni italiane validate; nessun export definitivo.
- L08: audit Zenodo v2 (https://github.com/kkongiu/LatinoItaliano/actions/runs/48880840503), SHA256 98d9bfde5b19e4aa0e0d5fa76a305a94f637577184123f3d291c0c86f04f0bbc, 4589835 byte compressi, 1474426 forme distinte normalizzate, 1570002 candidati, 1544961 coppie forma-lemma normalizzate, 54634 forme con più chiavi di lemma. Tutti i candidati hanno riferimento LS dichiarato e chiave normalizzata riscontrata, non identità semantica verificata. Esempi di sovragenerazione: rosae -> rodo/rosa; tulit -> fero/tulo. Nessun dato grezzo redistribuito.
- L08: LatinCy/Whitaker generator 0.13.0 (https://github.com/kkongiu/LatinoItaliano/actions/runs/48881198768), analyzer SHA256 02b0104a321399af87d5c01ed2351afbbd3603d286eb3080e53c4efe96ab7c7c. 98/100 lemmi con paradigmi; idem e se mancanti. Con amo e proficiscor aggiunti come controlli: 8967 analisi candidate, 8958 con feature, 5080 forme distinte, 8918 tuple analisi distinte, 1652 forme con più analisi, 1120 alternate flag. Conserva quattro analisi rosae e due militibus. Verificare anomalie, non scartare alternative automaticamente.

## L10 — confronto su testi reali
Campioni identici di 10000 token per autore, prima porzione di ciascun TEI, non gold corpus.
Baseline https://github.com/kkongiu/LatinoItaliano/actions/runs/48880664264
Extended https://github.com/kkongiu/LatinoItaliano/actions/runs/48881075680

| Autore | Baseline LS + Kaikki | + Zenodo | Guadagno p.p. |
|---|---:|---:|---:|
| Cesare | 57.90% | 85.01% | 27.11 |
| Cicerone | 65.20% | 90.80% | 25.60 |
| Virgilio | 55.32% | 85.24% | 29.92 |
| Livio | 59.16% | 86.92% | 27.76 |
| Totale | 23758/40000 (59.395%) | 34797/40000 (86.9925%) | 27.5975 |

Lookup candidato non equivale a correttezza grammaticale o semantica. Alcune normalizzazioni estese e sovragenerazione incidono sul risultato; benchmark non misura il vocabolario italiano. Target proposto >=95% lookup su gold corpus separato con precisione misurata; non raggiunto.

## L11–L15 — app
v0.1.0: build Android debug e iPad simulatore entrambe PASS, analisi statica Android e test primitivi ricerca PASS. Run https://github.com/kkongiu/LatinoItaliano/actions/runs/48880234055 ; APK ZIP https://github.com/kkongiu/LatinoItaliano/actions/runs/48880234055/artifacts/16572256306 (retention 7 giorni). Non installato su dispositivi fisici.
Codice Flutter: app/lib/main.dart, repository.dart, search.dart, bootstrap.sh. Offline design con SQLite locale e preferenze separate. L13 accessibilità parziale (test su utenti mancanti). v0.2.0: schede grammaticali, spiegazioni per forme, ripasso locale, migrazione DB preferenze v2, test repository FFI. Primo run FFI fallito perché percorso relativo fixture risolto nella directory dati; corretto con percorso assoluto. Run https://github.com/kkongiu/LatinoItaliano/actions/runs/48882034365: 12 test PASS, inclusi 9 test SQLite reali su ambiente FFI. Build Android annullata da nuovo push di documentazione, non errore di compilazione; nuovo run https://github.com/kkongiu/LatinoItaliano/actions/runs/48882173665 in corso all'ultimo controllo. Analisi statica superata con warning per flutter_lints mancante e info di deprecazione da correggere, non zero warning. L14 TTS non implementato; L15 ripasso in sviluppo. Nessun blocco o account.

## Prossimi passi, in ordine di priorità
1. Chiudere L06–L07: estrazione Calonghi più robusta (OCR alternativo/colonne, confronto puntuale con scansioni); fonte complementare italiana; redazione con locator e revisione indipendente di 100 voci, estendere solo dopo gate. Non usare Castiglioni–Mariotti come fonte da copiare.
2. Integrare generatori morfologici in staging mantenendo ogni analisi e POS/feature, allineare a identificativi stabili; verificare risorse/licenze e casi irregolari, test su gold treebank e copertura/precisione.
3. Verificare v0.2 e correggere CI; aggiungere test UI/accessibilità, ricerca indicizzata, profili per argomenti/autori/istituto, TTS realmente offline, righello, paradigmi completi, test prestazioni. Non chiamare release la demo.
4. L16–L20: benchmark su dispositivi fisici, validazione filologica, studenti e docenti con consenso, firma iPadOS e pacchetti release. Nessun acquisto o pubblicazione store senza autorizzazione.

## Limite operativo
Tentativo automazione oraria per prosecuzione autonoma fallito per limite account 5/5 task. Non modificare altri task senza consenso. I workflow CI già attivati eseguono solo script/test deterministici, non sviluppo autonomo AI. Riprendere da questo checkpoint senza ripetere fasi già testate. Non dichiarare completato L20.
