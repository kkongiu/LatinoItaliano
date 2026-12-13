# B078 storage preflight: streamed local database

13 December 2026, Europe/Rome. Isolated benchmark only. No dependency added to the application, no source material distributed and no Pages change.

The [previous Flutter preflight](2026-12-13-pwa-capacity-b070.md) showed approximately 0.8–0.9 GiB additional sampled browser-tree PSS when the current full-memory loader used a synthetic database. This experiment probes a different design: SQLite WASM opens the database from the browser's origin-private filesystem (OPFS), in a dedicated worker and without loading a full ArrayBuffer. SQLite's [OPFS persistence documentation](https://sqlite.org/wasm/doc/trunk/persistence.md) describes the worker-only SAH pool VFS, its stream import and single-origin concurrency constraints. The prototype uses pinned SQLite WASM 3.55.0-build1, a 4 MiB SQLite page cache setting, and a shell-only service-worker cache; it never caches the SQLite response there. It writes a local ready marker after validation and refuses an offline open with no verified database. The marker is not cryptographic integrity; this harness is not production installation logic.

## What passed

Chromium 151 on x86_64 Linux streamed the same 24.79 MB baseline and 203.12 MB synthetic database (50,000 keys, 150,000 senses, 1,000,000 analyses). All exact, inflected-form and synthetic prefix results tested matched independent native SQLite queries. The largest chunk observed was at most 2 MiB. The shell cache contained no database. In a separate run, the entire browser profile was closed and reopened from the same directory with the HTTP server physically stopped. Both datasets reopened with zero DB fetches and passed the same queries. An unopened variant refused to report ready while offline.

In three standard diagnostic launches the isolated fixture shell measured about 609–611 MiB browser-tree PSS at the highest sample; the earlier full Flutter PWA measured about 1,467–1,535 MiB with the same fixture. These harnesses differ (especially Flutter/UI/cache and SQLite bindings), so this is not an isolated OPFS saving estimate. The separately launched persistence tests did not sample PSS. Timing fields measure stages of the test harness and are not latency guarantees or iPad memory estimates.

## What did not pass

Playwright WebKit 26.5 on this Linux host did not expose `navigator.storage`/OPFS on a secure localhost origin in either the page or a worker. A persistent-profile retry still returned `OPFS unavailable` before import; there is no WebKit OPFS timing or RAM result. This local build is not Safari on a physical iPad. Do not select OPFS as the sole web backend yet: prototype a bounded fallback based on an indexed immutable chunk store usable by both engines, while keeping Playwright and physical iPad tests distinct. Validate partial transfers, persisted integrity, multi-tab behavior, upgrades and quota before integrating. The lexical and rights gates are unchanged.

## Reproduce

Use the pinned baseline and same locally generated synthetic fixture from the previous audit. Run from a new path:

    python3 benchmarks/pwa-opfs/setup.py /path/to/baseline.sqlite /path/to/synthetic.sqlite /tmp/latino-opfs-test
    cd /tmp/latino-opfs-test
    node /path/to/benchmarks/pwa-opfs/run_opfs.cjs chromium
    node /path/to/benchmarks/pwa-opfs/run_opfs.cjs chromium --persistent
    node /path/to/benchmarks/pwa-opfs/run_opfs.cjs webkit --persistent

Dependencies: Python 3.11+ and Node with Playwright 1.62.1 resolvable; optional CHROMIUM executable path. The temporary server is localhost-only, port 8767. The setup verifies the official npm tarball and extracts an allowlist into local vendor files, untracked; no vendor package, browser file or dictionary is in Git. For a meaningful WebKit run, use a browser build exposing OPFS in a dedicated worker. See [measurements.jsonl](../benchmarks/pwa-opfs/measurements.jsonl) for successful Chromium runs.
