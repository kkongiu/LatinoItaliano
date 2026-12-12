# L07 — Lotto editoriale A, 200 lemmi in bozza
12 dicembre 2026, 10:08 CET (ultimo log). Ramo experiment/l06-sense-evidence, nessun merge in main.
## Build e verifiche
data/expansion/lot-a-original.jsonl: 100 nuove chiavi scolastiche selezionate editorialmente, non copiate da un inventario esterno; 104 identità, 232 gruppi di significato originali in italiano, tutti pending. Quattro omonimie esplicite: lego, populus, liber, latus. Le nuove voci non sono esaustive e non hanno citazioni verificate. pipeline/build_expansion_lot_a.py conserva ogni fingerprint delle 345 accezioni v3 pilota e aggiunge 232 task, rifiuta collisioni, promozione, sovrascrittura. Totale 200 chiavi, 216 identità, 577 gruppi, 577 task, zero reviewed, zero sense_source validati; 88 costruzioni pregresse conservate. SQLite integrity e FK OK, release bloccata. CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48956028058 job 150574112843: 4/4 test, build, release gate e confronto fonti riusciti.
## Controllo inventario
100/100 nuove chiavi riscontrate LS, 71/100 con candidati glossa Kaikki, 82/100 appartenenti all'inventario prioritario dei 1000. Quindi 182/1000 chiavi dell'inventario hanno bozza, 18 aggiunte fuori inventario, non affermare 200/1000. Tutte le corrispondenze sono a livello chiave, non prova del significato o identità. Nessuna glossa esterna importata. Stessi checksum LS/Kaikki/formario/corpus del precedente piano.
| Autore | Token | 100 pilota: almeno una chiave candidata | 200 bozza: almeno una chiave candidata |
|---|---:|---:|---:|
| Cesare |10000|3844|4609|
| Virgilio |10000|2407|3208|
| Livio |10000|3228|4027|
| Cicerone |10000|3704|4673|
| Totale |40000|13183|16517|
Proxy 32.96%→41.29%; campione adiacente 5596→7003 su 17629 (31.74%→39.72%). Non è precisione lemmatizzata o semantica, né test indipendente. Inventario 1000: 28509/40000, non confondere con voci italiane disponibili.
## Aggiornamento morfologia
Ramo separato experiment/l08-morphology-comparison, CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48955238090 completata per entrambi i corpus. Tre corpus iniziali 34341 token: unione v1 33295, v2 33344, v3 33355 (97.129%); top1 v3 28939, top5 33336. UDante v3 10052/11457. Miglioramento marginale dell'unione, nessuna accuratezza semantica contestuale. Non trasferire dati tra componenti. LEMLAT instabile.
## Prossimo
Scelta editoriale reversibile: espandere in lotti originali senza aspettare la revisione indipendente, ma senza superare gate L06/L07 e senza promuovere o distribuire. Privilegiare le chiavi rimanenti ad alta frequenza, con evidenza a livello di accezione; collegare fascicoli di revisione anche al lotto A. Verifiche indipendenti e diritti aperti. Nessun aggiornamento app, nessun training.
