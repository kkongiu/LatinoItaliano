# B153 — Cold restart of the real B147 staging build

Independent test branch rooted at B147 `e24237cd4f5f06f322189fcef8695ea69afa7383`. B152 validated the method on a local mirror of public B130, not B147. This job builds the unmodified B147 application with the same pinned upstream evidence and reconstructed database (B143 filtering, B144 morphology and B147 parts of speech). The integrity gate, 41,928 restored classifications and identical SHA-256/size of the staging and bundled SQLite files must pass before browser testing. No ranking changes, app changes, release, site publication or source distribution.

For each of Chromium and WebKit, serve the staging package on a dedicated loopback port and run the actual repository smoke route. Require the integration marker for morphology and quarantined search, not just successful shell rendering. Wait until the offline worker is controlling and the cached database has the packaged byte count. Close the entire persistent browser instance, physically stop the server, require an HTTP failure and a failed browser navigation from an empty profile, then open a fresh process with the warmed profile. Require matching smoke markers including lookup and B146 integration plus successful recovery of the saved preference. Do not equate this with the previous test that only reopened a page inside a living browser.

The build runs only on this isolated branch. The artifact includes only run markers and asset digests/size, no vocabulary asset, exported entry text, UI screenshots or rendered bundle. This is a desktop browser smoke check, not keyboard/touch UI coverage, native initial airplane-mode installation, memory qualification, hardware iPad, licensing clearance or release permission.

### First CI run and diagnostic retry (18 December 2026)

Run 50233622115 completed database reconstruction, staging checks and site assembly.
The Chromium smoke reached the cache check, but the exact SQLite URL did not
resolve through CacheStorage (actual NaN, expected 259,756,032 bytes). This is
not proof of corruption, quota exhaustion, or a failed offline reopen: Chromium
did not reach the reopen and WebKit was not run.

This retry inspects the specific generated cache, logs cache names, entry counts,
database size and storage estimates, and runs both engines even if one fails.
The exact database entry and size must match before and after the offline
restart. The application, database, integration markers, and fresh-profile
negative control are unchanged. No deployment.
