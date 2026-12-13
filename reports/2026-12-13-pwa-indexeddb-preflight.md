# PWA storage preflight: immutable IndexedDB chunks

13 December 2026, Europe/Rome. Isolated storage harness; no app, Pages,
editorial data, license gates, or deployment changes.

The [B083 offline browser workflow](https://github.com/kkongiu/LatinoItaliano/actions/runs/49084277403)
passed on its own branch. This prototype addresses a separate risk: storing a
large package without loading it as a single in-memory buffer, using IndexedDB
when OPFS is unavailable. It is not a SQLite VFS; no SQL queries use this backend.

Each block is at most 2 MiB. The installer checks length and SHA-256 against a
trusted manifest, stores blocks under an isolated random generation, and switches
the active pointer only after completing all writes. An ordinary failed transfer
removes its own blocks without touching the old generation. Reads are bounded to
one block of output and check the stored SHA-256 before copying; crossing a block
boundary reads no more than two blocks. The API does not authenticate manifests
or resolve which of two concurrent successful releases should win. Unused and
crash-abandoned generations are not garbage-collected in this experiment.

## Observed

Desktop Linux with Playwright, Chromium and WebKit: both passed 10 functional
checks covering fresh absence, corrupt transfer, reading across blocks, bounds,
failed replacement with no orphaned blocks, restart of a persistent browser
profile and stored corruption. The restart test reloads the small test shell
from localhost; it demonstrates IndexedDB persistence, not offline shell
boot or Safari on a physical iPad.

A second mode additionally committed a 282 MiB synthetic archive (295,698,432
bytes, 141 blocks of 2 MiB) and read back the final block's identifier in both
engines. Commit/checksum time was about 1.15 s Chromium and 1.35 s WebKit in the
single local run, excluding manifest generation, network fetch and runtime
startup; no browser RAM, disk peak, quota or tablet claims. Synthetic blocks
were created in the browser, not bundled, and were never copied to GitHub.

## Reproduce

From repository root, with Node and two Playwright engines installed:

    node benchmarks/pwa-indexeddb/test.cjs
    LATINO_IDB_STRESS_MIB=282 node benchmarks/pwa-indexeddb/test.cjs

The script binds localhost only, uses disposable browser profiles, and deletes
them afterwards. Optional CHROMIUM and PLAYWRIGHT_BROWSERS_PATH select executables.

## Next decision

Prove bounded SQLite access: compare a worker VFS compatible with both engines
against a range-addressable lookup index for exact/inflected forms, holding query
results constant. Do not select a backend until full closed-browser offline
reopen, interrupted process writes, concurrent upgrade precedence, quota,
reclamation and real iPad/Android tests pass. Do not distribute any
pending-license lexicon.
