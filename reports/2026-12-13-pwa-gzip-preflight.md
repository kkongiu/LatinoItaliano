# LatinoItaliano: independently compressed storage blocks (2026-12-13)
 
Isolated benchmark extending the IndexedDB preflight on parent 728b81a. No changes to the PWA, Pages, Flutter, public assets or licenses. No packed database, external data, or editorial candidate was committed. Do not equate compression with copy protection, and do not bundle material whose distribution is not cleared.
 
The packer accepts a local SQLite fixture and stores concatenated lossless Gzip members (raw fallback for incompressible blocks), with original byte ranges and SHA-256, and hashes for physical 2 MiB transport chunks. The reader installs compressed bytes in the previous IndexedDB harness and decompresses on demand using native DecompressionStream. It validates expanded length and digest and has a 4 MiB decompressed LRU in this serial prototype. The output cap applies to our copied bytes, not internal browser decompression buffers. A ReadableStream feeding a Uint8Array is deliberate: this WebKit environment threw NotReadableError with Blob.stream() on opening the compressed result.
 
Reproduce in this directory with Node/Playwright 1.62.1 Chromium and WebKit installed, and Python 3:
 
```sh
python3 pack.py /local/fixture.sqlite /tmp/packed512 --block-kib 512
node test.cjs /local/fixture.sqlite /tmp/packed512 chromium
node test.cjs /local/fixture.sqlite /tmp/packed512 webkit
```
 
Use the pinned demo B070-A and extended synthetic fixture from the capacity audit. For a raw comparison, repack the same fixture with `--raw`. The two fixture hashes (see JSONL) bind the observations; neither is the 295 MB B083 dataset. Each test installs via loopback, closes the database connection, switches the browser context offline and reads deterministic 4 KiB ranges (including a cross-block range and file tail). It compares results to host reads of the original SQLite file, and checks that there are zero archive re-fetches, that invalid offsets fail, and that retained decoded bytes stay within 4 MiB. No SQL query runs in this benchmark, no browser relaunch or fresh shell start is verified here, Linux desktop only. The reported p95 covers individual serial reads including IndexedDB and checksums, not full search latency; only one sample per cell, not a production SLA.
 
For the 203.12 MB representative synthetic fixture, 512 KiB blocks reduced packed bytes including manifest to 39.28 MB (~80.7% smaller). The 24.79 MB live-demo fixture at 512 KiB reduced to 6.32 MB (~74.5% smaller). These are archive bytes, not measured browser quota usage; compression gains may be lower on real expanded lexical content. Uncompressed was faster per random page; compressed had substantially lower first install time on loopback. Compare storage level benchmarks before selecting a codec or block size: test SQLite read amplification, cold versus warm real queries and restart after shell fully closed. Start with 128 and 512 KiB candidates; confirm on physical iPad/Android and use same source/different storage to avoid confusing application warm-up with decode cost. No changes to the editorial gate.
 
## Large synthetic fixture: observed 4 KiB read p95, milliseconds
 
| Logical block | Packed + manifest (decimal MB) | Chromium | WebKit |
|---|---:|---:|---:|
| Raw 512 KiB | 203.18 | 7.0 | 11 |
| Gzip 128 KiB | 39.81 | 16.7 | 12 |
| Gzip 512 KiB | 39.28 | 22.6 | 13 |
| Gzip 2 MiB | 39.15 | 45.2 | 23 |
 
14 cells total, 938 verified offline reads, 67 reads per cell. For the 512 KiB compressed comparison the Chromium loopback install measured ~0.41 s vs 1.68 s raw; WebKit ~0.46 s vs 2.33 s. Avoid interpreting loopback results as a real network or device benchmark.
