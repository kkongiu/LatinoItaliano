# B153 outcome and B154 service-worker cache diagnostic

2026-12-18. B153 diagnostic run 50258393608 (job 155010631851) used
83a05abf4a4fdfc133a21cda62947aa17e5774e2. Reports-only artifact 17210376522,
SHA-256 `f565a43c3180ec09d6e398b7c484226964469bba68ddcb83960d8de5982a6118`
verified. Exact staging DB: 259,756,032 B, SHA-256
`a281fe19345b00adc1fef46681cc509c90a2e8555c6daa01047a210227dac192`.
The provenance, integration test and staging-only guard passed.

* Chromium 145.0.7632.6 passed full process close/reopen with origin stopped.
  Fresh profile failed as expected; warm profile retained the preference and
  passed exact cached-size, POS integration, lookup and statistics markers.
* WebKit 26.0 reached the online smoke and was controlled. The page found
  the correct cache name but zero entries, including the missing DB. It
  stopped before a cold reopen, so this is not yet a demonstrated WebKit
  offline failure; the page-side cache observation may differ from the
  service worker's. No evidence yet of a quota or hardware issue.

B154 appends a *test-only* read-only message probe to the generated worker
on localhost. Same database build/digest guards, application and worker
install/fetch logic; no deployment. It compares document and active worker
cache views, requires the full named cache count and exact DB size in the
worker before and after the origin stops, and proceeds to attempt a cold
reopen even if the online probe fails. The actual semantic smoke, full
browser exit, saved preference, positive integration marker, and negative
fresh profile are retained. The test passes only if those checks and both
worker probes pass. Both engines finish independently; only small reports
are saved. No test on physical iPad or Safari is implied.
