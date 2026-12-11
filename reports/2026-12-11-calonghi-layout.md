# Calonghi — layout ABBYY, 11 dicembre 2026

Run https://github.com/kkongiu/LatinoItaliano/actions/runs/48876484516 ; commit aaf4a0af0ef84d34738aba1e1b38e34010cd2090. Fixture e file reale: PASS.

Fonte: https://archive.org/download/dizionariolatino02geor/dizionariolatino02geor_abbyy.gz
SHA256 16fd4927040e55938370877f495a7a2fd98a37810370ffc97dd3ff8189a7b5d7
Byte compressi: 150569243.

- 1470 elementi page (distinguere da pagine fisiche o conteggio del catalogo).
- 8721 block, 60044 par, 204741 line.
- 8503647 charParams con coordinate l/t/r/b (tutti i charParams).
- 1357803 wordStart, 13992 segmenti bold, 247988 italic.
- 1179 pagine con 6 blocchi di tipo Text. I blocchi non equivalgono necessariamente alle colonne.

Decisione: usare XML ABBYY con geometria e tipografia, non solo il TXT OCR. Ricostruire colonne e righe, conservare riferimenti a pagina e bounding box; combinare posizione, stile, punteggiatura e lemmi LS per candidati di inizio voce. Non assumere che ogni grassetto sia lemma o ogni lemma sia grassetto. Validare su pagine campionate e trascritte manualmente prima di importazione massiva. Nessuna accuratezza OCR misurata.
