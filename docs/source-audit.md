# L01 — Audit fonti, 11 dicembre 2026

Audit documentale iniziale; file non ancora scaricati e conteggi non misurati. Le licenze vanno registrate sulla versione effettivamente acquisita prima di ogni redistribuzione.

| ID | Fonte e accesso | Licenza dichiarata | Decisione |
|---|---|---|---|
| kaikki-it-la | https://kaikki.org/itwiktionary/Latino/index.html ; https://kaikki.org/itwiktionary/Latino/kaikki.org-dictionary-Latino.jsonl | CC BY-SA e GFDL come Wikizionario; verificare versione e attribuzione | Prima importazione di prova; conservare record e provenienza |
| calonghi-1896 | https://archive.org/details/dizionariolatino02geor ; https://archive.org/stream/dizionariolatino02geor/dizionariolatino02geor_djvu.txt | Opera storica di pubblico dominio in Italia (traduttore morto 1945); controllare condizioni della specifica digitalizzazione | Candidato base italiana. OCR esistente da controllare sulle immagini, non usare acriticamente. Catalogo indica volume 2 ma frontespizio OCR indica volume I latino-italiano: verificare edizione e completezza |
| calonghi-wikisource | https://it.wikisource.org/wiki/Dizionario_Latino-Italiano_(Georges,_Calonghi) | CC BY-SA/GFDL per contributi di trascrizione; originale storico PD | Trascrizione dichiarata incompleta; fonte di confronto |
| lewis-short | https://github.com/PerseusDL/lexica ; https://github.com/PerseusDL/lexica/tree/master/CTS_XML_TEI/perseus/pdllex/lat/ls | CC BY-SA; versione esatta da fissare dal file/revisione, diverse edizioni digitali riportano 3.0/4.0 | Fonte semantica e citazioni; traduzioni derivate rispettano licenza applicabile |
| forcellini | https://latin-dict.github.io/dictionaries/Forcellini.html | Pubblico dominio dichiarato dal distributore | Definizioni latine, spesso brevi traduzioni italiane; utile confronto |
| whitaker | https://github.com/mk270/whitakers-words/blob/master/LICENCE.txt | Permesso ampio su codice e dati, conservare avviso originale | Candidato morfologico; evitare dipendenza da Ada sul client tramite precompilazione se fattibile |
| collatinus | https://github.com/biblissima/collatinus | Distinguere software, lessico, traduzioni e corpora | Candidato secondario; niente redistribuzione finché non chiarito |
| IL | Castiglioni–Mariotti, Loescher | Proprietario | Riferimento qualitativo soltanto; nessuna estrazione |

## Dati osservati
Kaikki riporta 87.503 forme distinte e 162.314 senses (141.391 verbali); non sono conteggi di lemmi o definizioni italiane effettive. Il dump italiano indicato è del 2026-11-01, estrazione 2026-11-03 (wiktextract 19f9a30, 6f96ddf). Il dato post-processato latino è 81,3 MB. Fonte: https://kaikki.org/itwiktionary/ e https://kaikki.org/itwiktionary/rawdata.html. 
L'Internet Archive riporta 1466 pagine e OCR ABBYY, con disponibilità di testo e HOCR. Il frontespizio nel testo OCR conferma l'edizione 1896, ma la qualità OCR è ancora ignota. Wikisource dichiara pagine non trascritte.
Forcellinus Electronicus Novus si presenta come lessico monolingue latino con brevi rese plurilingui.

## Regola operativa
Non confondere glosses di flessione con significati. Separare le voci per categoria, etimologia/omonimia e fonte. Non fondere automaticamente accezioni. Non pubblicare dati completi in repository o artifact fino a verifica delle condizioni e attribuzioni. Si possono pubblicare script e report numerici.
 
## Stato
L01 parziale: licenze e disponibilità verificate documentalmente, versioni e checksum ancora mancanti. L02 e L03 richiedono download effettivo. Il tentativo di accesso dal container ha restituito errore DNS. Si può utilizzare pipeline locale o CI autorizzata. Nessun dato lessicale completo pubblicato.
