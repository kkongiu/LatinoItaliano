# Estensione lessicale: C32 non allarga B130; due nuove schede in prova locale

Ramo editoriale letto a `ea6a61a538ec5d3040f0f2fe0f69c81d67bd61ec`. Script C32 e manifest lotti corrispondono alle copie locali Git blob `9ed4350ddad8bf644e585435f9c1fc7cdf5c15f7` e `e0cb4f60d1f059eed37803dd1cb5321601e90fec`. C32 ricostruito (SHA-256 `16bbb2f017dcc13e809ad67ee5e4ff0bbc5515721fdfebbeda45991b6beac0b5`), B130 pubblico fissato come in audit B146. Nessuna scrittura sugli input.

| Misura | Esito |
|---|---:|
| Chiavi C32 | 1.000 |
| Identità originali C32 | 1.025 |
| Chiavi assenti in B130 | 0 |
| Gruppi condivisi in cui C32 ha più righe di B130 | 0 |
| Chiavi flesse C32 assenti dalla tabella form B130 | 0 |

Il risultato vale sia per chiavi memorizzate sia dopo normalizzazione più ampia (dittonghi, diacritici, i/j, u/v). La cardinalità non dimostra equivalenza semantica degli omonimi: possono esserci accezioni migliori, ma l'insieme dei lemmi cercabili non cresce. Le schede C32 sono bozze con 0 sensi validati, non un export approvato.

**Micro-lotto separabile:** due nuove schede sperimentali originali basate soltanto su fatti ricavati dal [passo 11.28.97 e 11.28.99 di Plinio](https://morcus.net/work/pliny_the_elder/naturalis_historia/11.28), senza trascrivere l'edizione digitale o dizionari terzi. `lucavus` è ricostruito dal plurale del testo (variante lucanus: stesso caso lessicale, non contata). `Cantharolethrus` è un toponimo attestato, non un nome comune. Entrambi assenti anche come chiave nella tabella form B130. Provenienza per scheda, glosse italiane nuove e stato draft nel micro-lotto. La prova applica la patch a una copia locale non pubblicabile del B130 (SHA-256 risultante `90d88895f63034277bc76adb14f23a9597d4bbbd4e830b9a0794e70b9194bbd9`). Due query dirette e due inverse passano in SQLite con integrità e chiavi esterne valide; non è un test UI/offline/hardware, né validazione linguistica indipendente. Non sono stati distribuiti DB, OCR o asset. Non pubblicare questo campione come se fosse la nuova beta.

Riproduzione dal checkout C32 e copia B130: `python pipeline/build_c27_c32.py --db C32.sqlite` quindi `python benchmarks/new-lemmas/compare_and_stage.py B130.sqlite C32.sqlite PILOT-LOCAL.sqlite`. Il percorso di output deve essere nuovo.
