# B169 — Reverse lookup, disjoint checks (2026-12-20)

B130 live SQLite (pinned), read-only reverse replay already checked against a 198-query browser oracle in prior work. B168 exact public vocabulary/JS, run in a Node DOM fixture; this is not a new native browser or iPad test. The browser's first-60 display was compared with the instrumented full result ordering for each B168 probe. This is a comparison of two products containing different data, not a causal ranking comparison. The paired beta comparison changes only ranking with identical data.

Expected Latin keys were manually frozen before outputs; the targets are ordinary equivalents, not an exhaustive editorial gold standard. Exclude overlapping B148 and benchmark cases before reporting the new group: dimenticare, nascere, spesso, temere. Four known regressions are treated separately. Fixed variant promotes whole-word occurrences over embedded substrings only within the existing weakest reverse tier. It neither adds nor removes candidates and leaves forward lookup untouched. No adjustment after the holdout outputs.

| New probes (12) | Top 1 | Top 5 | Top 60 | Target absent from data | Target present but not returned |
|---|---:|---:|---:|---:|---:|
| B130 replay | 2 | 7 | 12 | 0 | 0 |
| B168 | 6 | 11 | 11 | 0 | 1 |
| B168 candidate | 6 | 11 | 11 | 0 | 1 |

The candidate did not improve the new sample. The improvement for spesso (6th to 5th) is on an overlap, not new evidence. No deployment. Nuvola is a retrieval gap, not missing headwords: nubes has nube, nebula has nebbia. Mestiere is similarly not returned for the reference set despite ars, opus and officium being present; editorial handling must not conflate distinct senses. Vedere is already first in B168 for this target set. Next: test narrowly reviewed Italian query aliases or sense-specific gloss separators, using nuvola/mestiere for development only and separate new controls; no redesign or release based on a single case.

Reproduction: materialize live B130 SQLite, beta vocabolario-originale.json as beta.json and app.js as beta.js. Copy reverse_replay.py from benchmarks/editorial-audit, and copy app/test/{b148_holdout,benchmark_queries}.json at 71c98a36ea1c9cd625649be8d7c923c31ff3d2f9 as prior-holdout.json and prior-queries.json respectively. Run node run-beta.cjs beta.js beta.json fixture.json >results-beta.json then python compare.py .; both replays were repeatable on the pinned assets. Numeric ranks/counts only, no source data or draft glosses committed.
