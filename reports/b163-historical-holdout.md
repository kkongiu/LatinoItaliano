# B163: lessico storico separato e campione di conferma

19 dicembre 2026. **Prototipo locale, nessuna pubblicazione.** La versione pubblica B130 e la beta con 29 nuove voci restano separate e invariate.

## Consultazione della fonte

Il prototipo legge direttamente il TEI Lewis & Short autorizzato (hash B160), mai la tabella delle glosse italiane. Produce una banca SQLite separata con **51.596 ID Perseus e 69.322 coppie chiave/ID**, nessuna voce con testo vuoto. Le chiavi conservano gli omonimi; la ricerca esatta ignora i diacritici. Mostra una resa lineare della voce originale con spazi normalizzati e senza i blocchi TEI di tipo nota, inclusi nel TEI originale; non ricostruisce la gerarchia di stampa. Non è un modulo di traduzione, non aumenta la copertura italiana e non fa richieste esterne per consultare i lemmi. Attribuzione e link CC BY-SA 4.0 sono visibili, e incorporati anche come metadati nel database.

Due build SQLite coincidono, SHA-256 `951429f5da0a795e6881f9a5fce3ab8822443daf9b471a5009ab41c1c07e8b42`. Otto unit test B162/B163 passati. Sul server locale effettivo: pagina iniziale, ricerca amō con diacritico, apertura della voce con ID, tre risultati per sum, lemma inesistente, ID inesistente e avviso licenza controllati via HTTP. Non è un test iPad/WebKit, né un test di riapertura offline della PWA. Chromium locale non disponibile per questo giro (eseguibile mancante dietro il launcher). Il repository contiene solo il codice e i report, non XML, SQLite, testo estratto o glosse.

```sh
python -m unittest discover -s benchmarks/b163 -v
python benchmarks/b163/historical.py build authorized.xml /tmp/historical.sqlite
python benchmarks/b163/historical.py serve /tmp/historical.sqlite
# Aprire http://127.0.0.1:8763 sullo stesso computer.
```

Per un candidato pubblico servono ancora struttura delle voci leggibile su tablet, pacchetto autonomo conferito con testo integrale della licenza/attribuzioni e accesso alle modifiche, provenienza nel registro e collaudo con i risultati core, le 29 nuove voci, la morfologia e l'offline. Non basta esporre il server di prova, che ascolta solo in locale.

## Holdout delle glosse italiane

Congelate altre 36 righe nelle tre fasce di B162 (12 per fascia), con seed nuovo e **tutte le 35 voci TEI esaminate in B162 escluse**. IDs e digest nel JSON. Due fogli privati identici; 24/24 riscontri sul frammento di partenza alla prima passata; per i 12 recuperi si ha solo il senso TEI, non un frammento verificato. Il primo controllo del gruppo senza flag precedenti trova ancora rese non utilizzabili: ad esempio l'ID 123597 contiene ripetizioni e un significato non sostenuto dal frammento, l'ID 180689 lascia una voce inglese nel campo italiano; nessuno dei due è intercettato dai tre pattern B162. Non è stata completata una revisione semantica, il campione non stima la percentuale di errore dell'intero lessico e nessuna bozza è approvata.

```sh
python benchmarks/b163/freeze_holdout.py B130.sqlite authorized.xml /tmp/holdout-b163.json
```

Prossimo passo pratico: migliorare la vista storica per sensi e il pacchetto indipendente, oppure avanzare sul lotto prioritario di nuove voci italiane con definizioni originali e verifica di assenza. Non cambiare B130 o pubblicare B161 filtrando soltanto i segnali noti.
