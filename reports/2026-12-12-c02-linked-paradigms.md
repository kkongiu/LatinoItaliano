# C02b — Diagnostica dei rinvii di grado e triage dei paradigmi
12 dicembre 2026, 13:40 CET (log CI). Ramo experiment/l06-sense-evidence.
## Implementazione e test
pipeline/audit_linked_paradigms.py a5aced321719bf6f62d0b3d8ec651b1e9695175a, test 78f111ea203b0d3b58b439d9b82ab258a362dab5, workflow 022db16046f05ae40f9da16600f341b8ee8d99fa. CI https://github.com/kkongiu/LatinoItaliano/actions/runs/48975318833 job 150635338158 success, 3/3 test. Generatore latincy-lexicon 0.13.0, analyzer SHA256 02b0104a321399af87d5c01ed2351afbbd3603d286eb3080e53c4efe96ab7c7c, identico al C02. Confronto a livello di slot dichiarato con tratti attesi di caso/genere/numero e grado Cmp/Sup; per plures corretto Number=Plur nel solo diagnostico, non modifica della voce. Destinatario controllato per draft_id, lemma, categoria. 11 rinvii di grado, 10 interpretabili, plus escluso come categoria mista. 28 alternative, 0/28 diretto con grado, 13/28 via lemma positivo, 13/28 unione, 15 non risolte. Non sommare 13 al numeratore C02 perché il criterio e la popolazione sono diversi. Non convalida i singoli omonimi upstream, non modifica identità o glossario.
## Triage delle 36 identità segnalate dal C02 esteso
| Gruppo | Identità | Stato |
|---|---|---|
| Composti eo | redeo, abeo, adeo, coeo, subeo, ineo, exeo, transeo, pereo, praetereo (10) | Regola generale -ii pertinente; verificare ciascuna forma/identità in fonti puntuali |
| Comparativi/superlativi con rinvio | plures, certior, minor, maior, maximus, minimus, optimus, pessimus, melior, peior (10) | Diagnostico via positivo; 13 slot compatibili, 15 no; controllo grado non conclusivo |
| Altri superlativi | summus, proximus (2) | Richiede rinvio esplicito appropriato; non dedurre automaticamente |
| Plurali lessicalizzati | castra, arma, moenia, hiberna (4) | Verificare morfologia e intestazioni, arma etichetta neutro ma paradigma plurale |
| Perfetti alternativi | peto, audio, desino (3) | Controllo puntuale ancora da completare |
| Forme con riscontro lessicografico | metuo, fugito (2) | Intestazioni consultate supportano i dati dichiarati; nessuna promozione |
| Altri casi | locus, tertius, plerusque, extollo, exsto (5) | Aperto; extollo: extuli documentato da Calonghi, elatum non accertato; exsto: non confondere con exsisto |
Totale 36 identità, raggruppamento operativo, non revisione indipendente.
## Riferimenti effettivamente consultati
- Allen & Greenough, Irregular Verbs: dō, eō and adeō, https://dcc.dickinson.edu/grammar/latin/irregular-verbs-d%C5%8D-e%C5%8D-and-ade%C5%8D — regola sui perfetti del semplice e dei composti.
- Allen & Greenough, Irregular and Defective Comparison, https://dcc.dickinson.edu/sv/grammar/latin/irregular-and-defective-comparison-adjectives — paradigmi irregolari, non verifica di tutte le forme nel generatore.
- Lewis & Short metuo, https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3Alat.ls.perseus-eng2-n28984/ — forma metutum e riferimento Lucrezio 5.1140 (citazione da verificare direttamente prima di inserire esempio).
- Lewis & Short fugito, https://cld.bbaw.de/lemma/lat/fugito — intestazione compatibile con perfetto e supino dichiarati.
- Georges–Calonghi 1896, pagina digitale 527, https://it.wikisource.org/wiki/Pagina%3ADizionario_della_lingua_latina_-_Latino-Italiano_-_Georges%2C_Calonghi_1896.djvu/527 — extuli nell'intestazione extollo, non elatum.
- Lewis & Short extollo, https://cld.bbaw.de/lemma/lat/extollo — intestazione non indica elatum; omissione non prova errore.
- Lewis & Short exsto, https://cld.bbaw.de/lemma/lat/exsto — intestazione non conferma esplicitamente exstiti; confronto https://cld.bbaw.de/lemma/lat/exsisto necessario.
- Lewis & Short castra, https://www.alatius.com/ls/index.php?l=castra — plurale castra; https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3Alat.ls.perseus-eng2-n29412/ — moenia.
Riferimenti web consultati, non snapshot approvati, nessun testo esterno copiato. Nessuna correzione definitiva. Prossimo: verificare i casi aperti con fonti puntuali, registrare proposte reversibili ancorate ai paradigmi attesi; integrare controlli su pronomi, plurali e omonimi. 1000 chiavi, 1025 identità, 2038 gruppi invariati; nessuna validazione indipendente o rilascio.
