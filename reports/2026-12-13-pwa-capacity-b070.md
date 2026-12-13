# B078 capacity preflight: B070-A web loader, synthetic scale

2026-12-13, Europe/Rome. Audit only. No app, source dataset, Pages configuration or publishing branch changed.

## What was measured

The published B070-A web bundle was mirrored byte-for-byte before testing. The same localhost app entry point, service worker, Flutter code, and SQLite WASM import were exercised in Chromium 151.0.7922.34 and WebKit 26.5 on Linux x86_64 (Playwright 1.62.1). Two fresh browser launches were run per engine and database. For each, the application's existing smoke route completed its lookup, statistics and preference checks, the dictionary was found in the service-worker cache, the HTTP server was shut down and verified unreachable, and a fresh page in the same browser context passed offline. This is a new page after shutdown, not a fully terminated browser or physical-tablet test.

The baseline SQLite file is 24,788,992 bytes, with 4,503 keys, 5,998 senses and 106,265 analyses. The local stress fixture keeps the same schema and originals, adding identifiable synthetic rows only: 50,000 keys, 150,000 senses and 1,000,000 analyses, 203,120,640 bytes. Both SQLite integrity checks passed; the generated fixture also passed foreign key checks. It is not a forecast of the final dataset's size. No B074.3 records were used. No database or browser assets are included in this branch.

| Engine and input | Online smoke, seconds | Offline smoke, seconds | Peak sampled browser-tree PSS, MiB |
|---|---:|---:|---:|
| Chromium baseline | 0.75–0.86 | 0.53–0.61 | 609–629 |
| Chromium fixture | 1.42–1.91 | 1.10–1.35 | 1,467–1,535 |
| WebKit baseline | 1.10–1.53 | 0.92–1.30 | 1,034–1,057 |
| WebKit fixture | 5.96–7.13 | 2.12–2.49 | 1,942–1,949 |

Smoke timings are navigation to application success, not isolated query latency. Each PSS value is the maximum sampled at about 200 ms intervals over both phases; it includes browser, renderers, and related processes, can miss short spikes, and is not JavaScript heap size or equivalent to iPad RAM limits. Browser launches are fresh, OS cache and host load are not controlled. This is diagnostic, not a performance percentile.

## Implication

The current full-file in-memory import survived the desktop test but incurred an extra ~0.8–0.9 GiB of sampled PSS per paired fixture run. Do not use a successful offline smoke as evidence of affordable-tablet readiness. Before B078 integrates a large dataset, prototype a storage layout that does not import the full corpus into a single in-memory buffer, quantify how much comes from download/cache versus SQLite import, and verify on a physical supported iPad and budget Android device. Keep the lexical and rights gates separate.

## Reproduce

From a disposable writable directory, with Python 3.11+, curl, Node, Playwright 1.62.1 and browser dependencies installed:

    python3 /path/to/benchmarks/pwa-capacity/mirror.py
    cp site/LatinoItaliano/assets/assets/learning-demo.sqlite baseline.sqlite
    python3 /path/to/benchmarks/pwa-capacity/make_fixture.py baseline.sqlite synthetic.sqlite
    node /path/to/benchmarks/pwa-capacity/pwa_capacity.cjs chromium
    node /path/to/benchmarks/pwa-capacity/pwa_capacity.cjs webkit

Make Playwright resolvable to the Node process (for example via NODE_PATH to the local node_modules). Use CHROMIUM to point to a compatible Chrome executable if not using Playwright's download. The mirror rejects changed bundle, worker, or baseline DB hashes. The browser test replaces only the file in the disposable mirror. Run engines sequentially because the harness uses a fixed local port. Run twice for the same sample design; do not use laptop/tablet projections from these ranges.

Expected SHA-256 for the fixture with SQLite 3.53.1: 2b59b02da9535fa98ac98fa6ca995b3787c858577af68b1e06262bdab65141a2. Byte layout can differ across SQLite versions; relational counts and constraints are the key checks. Browser output for both repetitions is in [measurements.jsonl](../benchmarks/pwa-capacity/measurements.jsonl).
