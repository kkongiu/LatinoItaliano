# L03 — Confini e prove editoriali, campione Calonghi 1896/1898

La pipeline verificava la lettura delle teste già localizzate. Ora registra anche il **limite esclusivo** (l'inizio della voce successiva), l'identità esplicita di ogni omonimo e l'esatta posizione di evidenze grammaticali o bibliografiche. Il controllo dà un avviso diagnostico sul marcatore OCR; non stima confidenza, non promuove voci e non estrae testo. I confini sono stati individuati sul facsimile; l'XML, verificato per SHA-256, permette di riprendere la stessa riga. I numeri `n` sono indici di scansione, non colonne stampate, e le righe XML partono da zero. Le intestazioni e i salti di colonna rendono la coppia di punti inadatta a un ritaglio di testo non revisionato.

| Identità | 1896, da → a escluso | 1898, da → a escluso | Osservazione |
|---|---|---|---|
| ius 1 | [n749:110→114](https://archive.org/details/dizionariolatino02geor/page/n749/mode/1up) | [n755:109→113](https://archive.org/details/dizionariolatino00calouoft/page/n755/mode/1up) | Brodo; non un'accezione da fondere con la voce numerata 2. |
| ius 2 | n749:114 → [n750:59](https://archive.org/details/dizionariolatino02geor/page/n750/mode/1up) | n755:113 → [n756:56](https://archive.org/details/dizionariolatino00calouoft/page/n756/mode/1up) | Diritto; l'OCR 1896 deforma la testa, ma il facsimile distingue gli omonimi. |
| peto | [n1021:25](https://archive.org/details/dizionariolatino02geor/page/n1021/mode/1up) → n1022:9 | [n1025:22](https://archive.org/details/dizionariolatino00calouoft/page/n1025/mode/1up) → n1026:7 | Costruzione con *ut* e congiuntivo; il riferimento a Eutropio II, 24 è stampato. Entrambi sono ancorati, non inferiti dal lemma. |
| virtus | [n1441:43→72](https://archive.org/details/dizionariolatino02geor/page/n1441/mode/1up) | [n1443:40→69](https://archive.org/details/dizionariolatino00calouoft/page/n1443/mode/1up) | La testa è guasta in entrambi gli OCR; due riferimenti, Cicerone *De natura deorum* II, 61 e Livio XXVII, 25, 7, restano rintracciabili sul facsimile. |

**Verifiche:** otto coppie di confini su quattro identità, quattro intervalli a cavallo di due scansioni. In quattro degli otto inizi il lemma non compare nei primi tre token: il candidato mantiene l'identità editoriale lo stesso. Tutte le otto evidenze annotate hanno i marcatori OCR attesi sui due file originali. I rinvii sono osservati come stampati, non confrontati con le edizioni dei classici. Nessuna evidenza separata è stata ancora codificata per le due voci di *ius*; un elenco vuoto significa «non catalogato».

Riproducibilità:

```sh
python3 -m unittest discover -s pipeline -p 'test_*.py' -v
python3 pipeline/audit_entry_spans.py \
  --sources data/audit/calonghi-anchor-sample.json \
  --entries data/audit/calonghi-entry-spans.json --ocr-dir /cartella/locale
```

Localmente passati quattro test editoriali e i due test dell'indice refusi. La scansione delle due copie DjVu XML effettive verifica SHA-256, indice di scansione, ID foglio e riga di ciascuna evidenza. Nessuno snapshot di terzi o testo OCR è distribuito; SQLite e app non cambiano. L06 non è superata. Prossimo passo: usare i confini annotati come confronto per il segmentatore, misurando separatamente inizio, fine e omonimi sul campione annotato e su un gruppo nuovo, senza promuovere automaticamente niente. In parallelo rimangono la verifica dei diritti, la direzione inversa e le prove di accessibilità/offline reali.
