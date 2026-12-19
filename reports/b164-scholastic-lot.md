# B164: sei voci scolastiche nuove, candidato locale

19 dicembre 2026. **Non pubblicato.** Sei aggiunte redazionali originali sulla terminologia scolastica medievale: *quidditas*, *transubstantiatio*, *suppositum*, *univocatio*, *aequivocatio*, *substantifico*. Per l'ultima il lemma è ricostruito dalla forma attestata *substantificatur*; non è una rivendicazione di novità della forma o dell'intera famiglia lessicale. L'aggiunta di *suppositum* riguarda il sostantivo tecnico, non sostituisce analisi di forme di *suppono*.

Per ogni voce, [schede con attestazione e locatore](../benchmarks/b164/scholastic.json) da [Summa theologiae I, q. 3](https://www.corpusthomisticum.org/sth1003.html), [III, q. 75](https://www.corpusthomisticum.org/sth4074.html) e [Quodlibet III, q. 2](https://www.corpusthomisticum.org/q03.html). Glosse italiane e descrizioni scritte ex novo, nessuna trascrizione di brani, estrazione di edizioni moderne o riuso di traduzioni. Il candidato visualizza fonte e forma attestata.

Assenza testata come lemma/chiave esatta in B130 reale, nel B163 inglese e fra tutte le 4.557 voci pubbliche beta. Il merge preserva integralmente i record esistenti, incluse le 29 nuove voci, e non modifica i file morfologici. Due esecuzioni danno 4.563 record e JSON uguali: vocabolario SHA-256 `a3310edf79289d775ce658df09a62263f8e923426b700e11d94e69099b0464f9`, mappa fonti `37673a3da4561bba48bddec33dbaaddebd29405ec022ec282f37724be68495ce`.

Eseguito il JavaScript **effettivo** della beta (SHA-256 `a71a0086cf93d2ca4c7ef1a0d2f2d9ecdbea4dfc0386e6e5f34d98c3d7cb1797`) con indice delle forme reale e DOM simulato in Node: 6/6 in testa in latino e 6/6 in italiano, fonti su tutte le schede, pannello 29→35, sei risultati/regressioni identici per *amo*, *sum*, *scutagium*, *feudo*, *osanna* e ricerca negativa. Nessuna prova di browser reale, iPad, riapertura offline o deploy; il DOM simulato non sostituisce questi controlli. B130 e beta live invariate.

```sh
python benchmarks/b164/stage_lot.py beta.json B130.sqlite historical.sqlite stage-b164
node benchmarks/b164/check_live_engine.cjs app.js beta.json stage-b164 forme-originali.json
```

Per promuovere il lotto alla beta separata: applicare al checkout della stessa beta preservando moduli e avvisi, verificare stato concorrente e digest correnti, aprire la vera anteprima sul browser, controllare 35 novità, ricerche e morfologia, poi verificare il candidato con URL invariato. Nessuna commistione con le glosse Perseus in bozza o con B130.
