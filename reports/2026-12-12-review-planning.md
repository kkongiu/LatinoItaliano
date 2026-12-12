# L06/L07 — Fascicolo delle accezioni e inventario 1.000 candidati
12 dicembre 2026, 09:01 CET (esecuzione CI). Ramo experiment/l06-sense-evidence; nessun merge in main.
## Fascicoli L06
pipeline/build_sense_review_packets.py costruisce v3 e crea un task con chiave stabile draft_id:ordine e fingerprint SHA256 dei contenuti (lemma, categoria, paradigma, glossa). Indici candidati per fonte distinti; consultazione a livello di chiave, senza attribuzione automatica del senso. Il contratto validate_evidence respinge riferimento stantio, checksum assente o sostegno di senso basato sul solo lemma; non certifica identità del revisore o significato. 345 task, 112 identità, 100 chiavi. 58 task su identità omonimiche; 345 con locator candidati LS, 308 con locator Kaikki, 16 con intervalli Calonghi per identità, non per senso. 20.656 locator LS, 535 Kaikki, 8 intervalli storici. Packet temporaneo 3.794.325 byte, zero evidenze specifiche approvate, zero sensi revisionati indipendentemente. Fonti LS SHA256 421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c e Kaikki 1f2c6ebea4aa569057a5d2ff53906d74c3d47eeeae10f31021acfa2fff9d713d. Job 150554578440, 4/4 test.
## Inventario L07, non dizionario
pipeline/plan_expansion_1000.py preserva 100 chiavi pilota, seleziona 900 chiavi ulteriori da Lewis & Short tramite supporto nei primi 10.000 token di ciascuno di Cesare, Virgilio, Livio e Cicerone. Ogni occorrenza distribuisce peso fra tutte le chiavi candidate, con formari Kaikki e Zenodo e match diretto; non è frequenza lemmatizzata gold. Parità risolta deterministicamente con numero di autori e chiave. 841/900 nuove chiavi sostenute da più autori. Nessuna nuova accezione generata o validata.
| Autore | Token selezione | Pilota 100 | Inventario 1000 |
|---|---:|---:|---:|
| Cesare | 10000 | 38,44% | 74,28% |
| Virgilio | 10000 | 24,07% | 63,48% |
| Livio | 10000 | 32,28% | 70,13% |
| Cicerone | 10000 | 37,04% | 77,20% |
| Totale | 40000 | 32,96% | 71,27% |
Campione successivo delle stesse opere (5.000 token per autore ove disponibili; Cicerone 2.629): 17.629 token, 5.596→11.680 con almeno un candidato nell'inventario (31.74%→66.25%). Non è test indipendente per autore/opera, non prova precisione, correttezza semantica o completezza delle analisi. Kaikki e Zenodo possono sovragenerare; Zenodo SHA256 98d9bfde5b19e4aa0e0d5fa76a305a94f637577184123f3d291c0c86f04f0bbc. Job 150554578190, esito positivo. Edizioni e checksum corpus nei log.
## Riproduzione e limiti
CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48949970077. Eseguire python3 pipeline/build_sense_review_packets.py --report reports/local/sense-review-packets.json e python3 pipeline/plan_expansion_1000.py --report reports/local/expansion-1000.json. Entrambi generano candidati e fascicoli temporanei, rimossi a fine esecuzione. Nessuna promozione, nessun DB distribuito. L06 e gate diritti restano aperti.
## Riferimento esterno proposto: Olivetti
https://www.dizionario-latino.com/ — i termini del servizio (https://www.dizionario-latino.com/dizionario-latino-termini.php) limitano uso e riproduzione; non importare, non estrarre sistematicamente, non creare gold dataset derivato da Olivetti. Possibile riferimento occasionale per controllo qualitativo, nei limiti del servizio e della normativa; per benchmark sistematico/automatizzato richiedere autorizzazione scritta e verifica giuridica. Confermare le carenze sulle fonti legittimamente riutilizzabili e nei classici. Nessun contatto, estrazione o benchmark Olivetti eseguito. Proposta, non modifica delle autorizzazioni.
