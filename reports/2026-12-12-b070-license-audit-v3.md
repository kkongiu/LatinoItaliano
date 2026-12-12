# B070-L — LatinoItaliano V3: audit preliminare e inventario 50k
12 dicembre 2026. Baseline cc7899d3016105a47aba1ca3a050f71fbf66f7da, ramo experiment/l06-sense-evidence. Audit documentale e dei metadati, non parere legale né certificazione linguistica.

## Evidenze osservate
- B070-A: 4.503 chiavi, 4.528 identità, 5.998 accezioni, 106.265 analisi morfologiche, 15 associazioni d'autore secondo docs/lexical-factory.md. Workflow B070 run 49025810264 e benchmark 49025810258: success.
- data/b070/lot-a.json: 696 record, 696 ID univoci, 1.046 glosse, tutti origin=original_editorial_draft e status=pending_independent_review. La dichiarazione non dimostra l'origine indipendente.
- pipeline/build_b070.py esige source_document vuota, DEMONSTRATION_ONLY, integrità SQLite e preservazione delle identità; release_audit deve respingere la release lessicografica definitiva.
- Registro precedente: 13 fonti pending, zero snapshot approvati. Nessuna autorizzazione desunta dai test verdi. Aggiunta LiLa come quattordicesima fonte pending.
- Software originale PolyForm Noncommercial 1.0.0; contenuti originali CC BY-NC-SA 4.0 nei limiti dei diritti detenuti. Nessuna modifica delle licenze deliberate.
- Non verificati: tutti i contributi storici, corrispondenza tra dichiarazioni e contenuti, pacchetto realmente online, dipendenze/asset, termini dei singoli file digitali e diritti dei dati di addestramento. Audit preliminare, non nulla osta.

## Risorse prioritarie e condizioni
| Fonte | Evidenza documentale | Decisione |
|---|---|---|
| LiLa Lemma Bank | https://github.com/CIRCSE/LiLa_Lemma-Bank ; https://projects.dharc.unibo.it/knot/view-lila-lemma-bank (CC BY-SA 4.0) | Inventario candidato. Fissare versione, esatto file, licenza e checksum; non contare varianti/forme automaticamente come lemmi. |
| Lewis & Short | https://github.com/PerseusDL/lexica ; https://github.com/CIRCSE/LewisShort (CC BY-SA 4.0 per edizione digitale) | Semantica; conservare fonte, attribuzioni TEI e indicazione delle traduzioni/modifiche; mantenere derivati SA distinguibili da NC-SA. |
| Georges-Calonghi 1896 | https://commons.wikimedia.org/wiki/File:Dizionario_della_lingua_latina_-_Latino-Italiano_-_Georges,_Calonghi_1896.djvu (Public Domain Mark) | Priorità italiana: OCR della scansione identificata, verificare edizione, condizioni del file e riferimenti pagina. Nessuna approvazione automatica delle altre edizioni o trascrizioni. |
| Whitaker | https://github.com/mk270/whitakers-words/blob/master/LICENCE.txt | Testo di licenza permissivo specifico; verificare file e contributi, conservare avvisi e attribuzioni. |
| Perseus testi | https://github.com/PerseusDL/canonical-latinLit | Citazioni: condizioni per singolo documento/edizione, attribuzione e riferimento autore/opera/passo. |
| Olivetti e altri dizionari proprietari | Nessuna autorizzazione di estrazione sistematica documentata | Esclusi dall'ingestione, anche tramite riformulazione sistematica. |

Per ogni snapshot: URL esatto, revisione immutabile, checksum dei byte e testo licenza, titolare/attribuzione, condizioni supplementari, trasformazioni, canale e decisione documentata. Il registro esistente resta fail-closed. Nessun dump acquisito o pubblicato in questa fase.

## Produzione V3
- Inventario: 50.000 chiavi normalizzate distinte; identità grammaticali e omonimi conservati. Varianti e forme flesse separate. Staging isolato per fonte e licenza. Dedupe per chiave come raggruppamento, non fusione automatica dei sensi.
- Produzione: lotti append-only di 1.000–5.000 candidati (dimensione regolabile dopo benchmark); schema e ID stabili; paradigmi, glosse italiane, riferimenti e origine. Target indicativi 150.000 accezioni, 1.000.000 analisi, 30.000 esempi autentici; mai inventare citazioni.
- Stati separati: identificato, elaborato, controllato automaticamente, validato linguisticamente; licenza e pubblicazione sono assi indipendenti. Zero validazioni indipendenti attribuite alla semplice generazione.
- Controlli: dedup, coerenza morfologica, omonimi, copertura e regressione. Test indipendenti su campioni stratificati; risultati per lotto e non solo volume.
- Distribuzione: demo originale esistente invariata; nessun nuovo materiale di terzi prima del gate licenze e del controllo del pacchetto effettivo. Release definitiva solo dopo gate editoriale. SA e NC-SA non confluiscono in un adattamento incompatibile; UI unica con componenti separabili dove necessario.
- Rete neurale: censire corpus e diritti di addestramento separatamente, distinguere training e valutazione, non attribuire validazione lessicografica al modello.
- B071: acquisizione autorizzata e riproducibile, importatori in staging e conteggio reale; B072: inventario fino a 50k; B073–B076: morfologia, accezioni, citazioni, verifiche e rilascio progressivo; B077: rete neurale. Nessun checkpoint numerico blocca gli altri processi.

## Criterio di completamento
B070-L = audit preliminare registrato e obiettivo aggiornato. Audit integrale e approvazioni snapshot ancora aperti. Nessun nuovo lemma elaborato né PWA ricompilata da questo commit.
