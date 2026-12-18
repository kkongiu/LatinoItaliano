# B151 — Whole gloss reranking did not pass

Workflow [50184661508](https://github.com/kkongiu/LatinoItaliano/actions/runs/50184661508), job 154766161909, completed on `6b229c8932e2f1a54a8b95fc5d8acce202c65664`. Verified report ZIP 17175898591, SHA-256 `77cd9d64e38f68fb41baadf9c70eeb5daa67b658cb6c31bd2d402dbd103c225e`. Recomputed the frozen holdout counts from the individual rows.

| Sample | Queries | Top 1 | Top 5 | Changed lists |
| --- | ---: | --- | --- | ---: |
| New holdout | 16 | 6 → 7 | 9 → 9 | 3 |

The full report contains 360 rows: 338 legacy, six development, 16 holdout. Zero top-five losses. The holdout changes were misurare (2→1), sciogliere (25→8) and spingere (7→8), measuring the best rank of the prelisted headwords. The development cases ponte and vedere improved but do not count toward the gate. The experiment misses both the required +2 net top-one hits and the minimum of four changed holdout lists. Its CI success means that the replay ran, not that the ranking qualifies for review. Do not promote or retune on these cases. No conversion of candidate evidence to validated entries.
