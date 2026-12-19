# B162: controllo delle bozze italiane Perseus

19 dicembre 2026. **Nessun aggiornamento della beta o di Pages.** L'audit distingue rintracciabilità della fonte e qualità della resa italiana. Il modulo B161 resta locale.

Sul B130 effettivo (SHA fissato nello script) e sul TEI autorizzato (SHA fissato in B160), abbiamo congelato 12 righe per ciascuna di tre fasce, con ordine SHA di seed e ID deciso indipendentemente dal testo. Abbiamo poi letto il senso TEI corrispondente senza inglobare i sensi figli. Per 24/24 righe di prima passata, un solo frammento di partenza estratto con la regola B074 riproduce esattamente il digest salvato. Per le 12 righe recuperate il collegamento è al senso, non a una singola unità TEI. Il confronto non costituisce revisione indipendente.

| Fascia B161 | Righe dopo quarantena B143 | Righe con almeno un nuovo segnale | Campione: plausibili / incomplete / residui non adatti come glossa / corrotte |
| --- | ---: | ---: | --- |
| Prima passata, senza flag precedente | 177.528 | 105 | 9 / 2 / 0 / 1 |
| Prima passata, con flag precedente | 38.145 | 8.327 | 0 / 0 / 8 / 4 |
| Recuperi | 7.408 | 1.217 | 1 / 2 / 7 / 2 |
| Totale | 223.081 | 9.649 | 10 / 4 / 15 / 7 |

Il campione è esplorativo e non rappresenta proporzionalmente il corpus: non usare 26/36 come tasso generale di errore. “Plausibile” indica una resa circoscritta al frammento o al senso, non un'approvazione editoriale. Frammenti grammaticali, rinvii e riferimenti possono essere informazioni utili se etichettati come tali, ma non devono apparire come traduzioni. Nel campione abbiamo trovato anche un output corrotto in prima passata senza flag, non riconosciuto dai tre nuovi segnali.

Il conteggio a corpus intero è il numero di bozze che soddisfa almeno uno dei tre segnali: istruzione residua al traduttore, marker di metadati o sequenza ripetuta di almeno otto cicli (unità da uno a quattro token). Sono regole esplorative a seguito di osservazione, non un filtro di qualità convalidato; non sommare categorie sovrapposte e non approvare per esclusione. Le 567 righe già escluse dal modulo B161 non sono incluse nel nuovo conteggio. Le bozze provengono dal database B130, ma qui non abbiamo misurato quante il ranking dell'app effettivamente mostri.

## Riproduzione

```sh
python -m unittest discover -s benchmarks/b162 -v
python benchmarks/b162/sample_glosses.py B130.sqlite lat.ls.perseus-eng1.xml /tmp/b162-worksheet.json
```

Quattro test di unità passati; due invocazioni sulle fonti fissate restituiscono lo stesso file privato, SHA nel report JSON. Il report pubblico salva solo contatori, rubriche e ID, senza testo TEI, traduzioni automatiche o credenziali.

## Decisione

Non offrire le glosse B161 nella ricerca per studenti come una nuova banca dati italiana, nemmeno filtrando i soli 9.649 segnali. Prossimo passo: congelare un campione di conferma disgiunto e un lotto di voci prioritarie da verificare sulle fonti; preparare una corsia chiaramente separata per il dizionario storico in inglese, con attribuzioni, sole fonti e asset autorizzati, navigazione ragionevole e formato scaricabile BY-SA. La scelta non certifica L06, non modifica B130, non risolve WebKit offline e non richiede una decisione adesso.
