# Calonghi: verifica dei confini automatici su DjVu

**Esito:** utile per suggerire dove guardare, non per ritagliare voci senza revisione. A soglia media il criterio riconosce 15 inizi su 22, ma produce una sola voce con entrambi i confini esatti sulle 8 annotate. Non importare voci generate in app.

Il comando adatta le righe DjVu al punteggio già usato su ABBYY, senza inventare il grassetto mancante. Mantiene l'ordine XML e verifica manifest, SHA-256, numeri di scansione e riga. L'indice esterno è il Lewis & Short usato dalla pipeline; il punteggio non riceve i lemmi o i confini annotati. Confronta le soglie preesistenti (media ≥4, alta ≥7), senza taratura su questo campione. I 7 inizi di controllo per edizione provengono dal precedente audit puntuale ma **non** dalle quattro voci con entrambi i confini annotati; non sono un campione casuale o una validazione indipendente. Nessuna metrica per l'italiano-latino.

| Edizione e soglia | Inizi nelle voci complete | Fine esclusiva rilevata | Intervalli esatti | Inizi di controllo |
|---|---:|---:|---:|---:|
| 1896, media | 1/4 | 1/4 | 0/4 | 5/7 |
| 1898, media | 3/4 | 2/4 | 1/4 | 6/7 |
| 1896, alta | 1/4 | 0/4 | 0/4 | 3/7 |
| 1898, alta | 2/4 | 2/4 | 1/4 | 2/7 |

Un intervallo è esatto solo con l'inizio corretto, un candidato alla riga esclusiva di fine, e nessuna divisione interna. Zero candidati interni sulle otto voci non misura la precisione nell'intero volume. Nel 1898 entrambi gli inizi di *ius* emergono separatamente, ma la seconda fine manca; nel 1896 il secondo inizio manca. *Virtus* sfugge in entrambe le copie; nessuno dei quattro intervalli a cavallo di pagina viene ricostruito esattamente. Le proposte non verificano significati, citazioni o reggenze. Le copie non sono fonti filologicamente indipendenti.

## Riproduzione

Usare i due DjVu XML già elencati con SHA-256 nel [manifest](../data/audit/calonghi-anchor-sample.json). Per l'indice usare il [TEI Lewis & Short](https://raw.githubusercontent.com/PerseusDL/lexica/master/CTS_XML_TEI/perseus/pdllex/lat/ls/lat.ls.perseus-eng1.xml), SHA-256 del file usato: `421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c`.

```sh
python3 pipeline/benchmark_djvu_boundaries.py \
  --sources data/audit/calonghi-anchor-sample.json \
  --entries data/audit/calonghi-entry-spans.json \
  --ocr-dir /path/to/local/djvu --headword-tei /path/to/local/ls.xml
python3 -m unittest discover -s pipeline -p 'test_*.py' -v
```

[Esiti per voce](../data/audit/calonghi-djvu-boundary-baseline.json), nove test con fixture locali. Nessun OCR o dato d'uso nell'app viene distribuito; nessun gate L06 superato. Passo successivo: annotare alla cieca voci complete a campione, incluse voci brevi e transizioni fra colonne/pagine; verificare se geometria e tipografia aggiungono segnale prima di cambiare soglie. Per l'inverso serve una valutazione separata con un indice italiano o una strategia senza lessico.
