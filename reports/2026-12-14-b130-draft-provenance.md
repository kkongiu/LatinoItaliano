# B130: origine delle bozze fuori contesto e impatto sulla ricerca inversa

Verifica di fattibilità, senza cambiare B130, il sito pubblico o il criterio di ordinamento. Baseline Pages SHA-256 `681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d`; copia di prova con 428 righe temporaneamente escluse dalla lingua italiana. Si parte dal [test di quarantena](2026-12-13-b130-quarantine-trial.md), verificato anche dall’interfaccia Flutter su tre schede selezionate.

## Origine documentata

Tutte le 428 righe risalgono a **otto frammenti di due caratteri**. Il locatore e l’hash di ciascun input corrispondono alla stessa unità estratta dal TEI Perseus pinned (51.596 voci percorse); non sono stati trovati sette testi tecnici nella fonte latina. La coppia input/output e il locatore erano già identici nel database consolidato **B074.3**, il cui manifesto attribuisce le bozze al [run B074.2 49030842892](https://github.com/kkongiu/LatinoItaliano/actions/runs/49030842892). L’artefatto consolidato 16642265262 (run 49033092539) ha SHA-256 `4289d000752f6dbd90fb29a81a535989e4eeb362db098f4a7477368475c43fd3`. Tutte le righe avevano già il flag `LENGTH_OUTLIER`, presente anche nel database B130. L’estrazione ha ammesso frammenti brevissimi marcati come glossario o corsivo, il lotto automatico ha registrato output fuori contesto, e la pipeline di assemblaggio ha conservato quegli output tra le glosse italiane consultabili. È verificata la provenienza delle righe, non la causa interna della generazione: non ho riaddestrato né rieseguito il modello, né inferito la fonte del suo testo.

## Ricerca italiano → latino

Replay read-only delle 198 interrogazioni inverse del [benchmark B130](https://github.com/kkongiu/LatinoItaliano/actions/runs/49136876879). Il port Python segue selezione SQL, classi 0/1 e ordinamento del repository Dart; prima del confronto riproduce **198/198** record storici per conteggio grezzo, conteggio ordinato, voci senza categoria, prime dieci con classe e lista ordinata dei lemmi distinti. Non è un nuovo test di qualità semantica o una misura di latenza del browser.

| Metrica | Baseline | Copia senza righe anomale |
| --- | ---: | ---: |
| Occorrenze nei risultati ordinati (somma delle query) | 7.934 | 7.934 |
| Query con ID, ordine o classe cambiati | 0 | 0 |
| Occorrenze nel filtro grezzo per sottostringa | 73.376 | 73.039 |

Le sole differenze nel filtro grezzo sono `re` (22.470→22.461) e `mente` (3.481→3.153); nessuna passa i criteri delle classi mostrate nella ricerca normale. Con l’opzione più ampia non è stato eseguito un benchmark dell’ordinamento. La pulizia corregge le schede e non spiega il problema di precedenza dei traducenti (per esempio domus in “casa”). Non certifica che tutte le altre glosse siano sane.

Decisione: mantenere separati bonifica e ranking. Prossimo passo utile per la bonifica: provare in staging una regola stretta su frammenti ambiguamente classificati con output fuori misura, conservando il flag e la fonte e contando i falsi positivi prima di toccare la distribuzione. Per il ranking, lasciare il confronto Olivetti/Hoepli e i brani indipendenti al benchmark di fattibilità già concordato, senza duplicarlo né sostituirlo con questo replay. Nessun contenuto di terzi o dump viene aggiunto a GitHub.
