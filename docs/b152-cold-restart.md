# B152 — B130 after closing and reopening the browser

Test target is a local mirror of the unchanged public B130, not B147 staging. These files matched the public endpoint byte for byte on 18 December:
```
f191e0c7ed7a8a2ecd494e1713a0ecacce645b3c5ad97bab82516a980d282ffa  main.dart.js
03c423e21250f8fb6614a42a2c5440b3a22ade9f0c021a1bab4ce53276bd1e72  offline-sw.js
681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d  assets/assets/learning-demo.sqlite
```
The database is 259,477,504 bytes. No dictionary files, software dependencies or definitions are added by this checkpoint.

## Reproduce

1. Place an unchanged mirror with the worker's entire asset list under `site/LatinoItaliano/` in a scratch directory; confirm the three digests. Serve it only locally. Use Node 22+, Python 3 and Playwright with its selected browser runtime installed.
2. Run `node path/to/b152_cold_restart_smoke.cjs chromium`, then repeat using `webkit`. Allow a free local port 8784. With an external Chromium build set `CHROMIUM` to its executable. Each launch uses a new temporary profile; only the second launch of the same experiment reuses it.
3. The application smoke route exercises SQLite search, preferences, and statistics. The runner waits for the service worker to control the page and the database URL to be present in Cache Storage. It closes the browser context (persistent process), terminates the origin server, confirms that HTTP no longer responds, and checks that a clean profile cannot load the URL. It then starts a new process with the warmed profile and checks the same smoke stages plus restoration of the marker stored on first launch (`expectSaved=1`).

This measures offline reopen after initial installation/cache preparation. It does not show that an uncached website can run offline, and does not establish tablet memory, iPad Safari behavior, native cold install, network silence of all features, app-update resilience, visual UI correctness or release readiness.

## Observed result

Chromium 151.0.7922.34 and WebKit 26.5 on Linux both passed the two-launch smoke check and the unseeded negative control. The scripted interactive keyboard probe was not reliable and is not included in the pass. B130 remains public; no release, staging promotion or hardware sign-off.
