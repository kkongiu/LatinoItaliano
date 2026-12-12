# L10/N01–N03a — Prima baseline grammaticale e micro MLP
12 dicembre 2026, 07:52 CET. Risultati di sviluppo, non test cieco di accettazione.

Protocollo: [benchmark di traduzione scolastica](../docs/translation-benchmark.md).
Baseline CI verificata: https://github.com/kkongiu/LatinoItaliano/actions/runs/48943700528 .
MLP CI: https://github.com/kkongiu/LatinoItaliano/actions/runs/48943844749 .
Nessun dato grezzo o peso addestrato redistribuito. Licenze dei corpus r2.17 lette dai file LICENSE.txt: Perseus CC BY-NC-SA 2.5; PROIEL CC BY-NC-SA 4.0; CIRCSE CC BY-SA 4.0. Non assumere autorizzazione a distribuzione commerciale di modelli addestrati; revisione necessaria.

## Baseline
Split ufficiali per ciascun treebank, esclusi duplicati esatti di frasi normalizzate fra train/dev/test (55 frasi PROIEL test, 54 dev). Perseus non ha dev ufficiale in r2.17, non inventato; per esperimenti successivi separare opere nel train. I set ufficiali sono stati consultati, quindi non sono più test ciechi. Token CoNLL-U con ID intero, esclusi PUNCT/SYM/UPOS mancante. Joint = UPOS + stringa completa FEATS; non equivalenza con correttezza semantica o lemma. I dati non sono tutti latino classico scolastico; non fare media come stima della resa su versioni liceali.

| Treebank | Token test | Frequenza joint | Suffissi joint | Suffissi UPOS | Suffissi top3 joint |
|---|---:|---:|---:|---:|---:|
| Perseus | 9120 | 4061 (44.53%) | 5541 (60.76%) | 7052 (77.32%) | 6811 (74.68%) |
| PROIEL | 13926 | 10416 (74.80%) | 11086 (79.61%) | 12742 (91.50%) | 12888 (92.55%) |
| CIRCSE | 11130 | 5270 (47.35%) | 6119 (54.98%) | 9145 (82.17%) | 7702 (69.20%) |
Totale 34176 token di test. Non confronto con lookup morfologico precedente dell'87%: metrica diversa. Manifest URL e SHA256, conteggi per categoria e feature disponibili nell'artefatto CI, rigenerabili con benchmark_ud_latin.py.

## Micro MLP
CIRCSE, configurazione unica preregistrata nel codice: 1024 bucket hash, 64 unità ReLU, softmax joint, 8 epoche, Adam, seed 61212, CPU thread 1. Modello word-only e contesto ±2 token, stesso numero di parametri (170315), 170315 byte teorici per pesi INT8, non quantizzati. Valutazione comprende etichette gold assenti nel train (688/11130 test). Nessuna rete esportata o integrata.

| Modello | Dev joint (1276) | Test joint (11130) | Test top3 joint |
|---|---:|---:|---:|
| Regole frequenza/suffisso | 753 (59.01%) | 6119 (54.98%) | 7702 (69.20%) |
| MLP parola | 734 (57.52%) | 5962 (53.57%) | 7928 (71.23%) |
| MLP contesto | 629 (49.29%) | 5139 (46.17%) | 7134 (64.10%) |

Training 1.67s e 1.63s nel runner, non benchmark tablet. Top-3 parola migliora di 226 token, ma top-1 peggiora di 157; contesto peggiora entrambi. Non integrare questo MLP. Collisioni delle feature, dati scarsi, differenze di dominio, iperparametri e label non osservate sono ipotesi, non cause accertate. Nessuna prova che il contesto in generale sia inutile.

## Ripresa
N02b: baseline contestuale non neurale, ranking vincolato a candidati morfologici e valutazione condizionata/non condizionata. N03b: micro CNN a caratteri o GRU e rappresentazioni distinte per posizione; confronto con e senza contesto, più seed, sviluppo esclusivamente su split di sviluppo; congelare holdout per opera/autore mai usato. Quantizzare e testare su hardware reale solo se c'è vantaggio. L10 bilingue: acquisire 20 brani con locator e traduzioni legittime, annotazioni italiane revisionate; non ancora eseguito. L06 lessico italiano non sbloccato.
