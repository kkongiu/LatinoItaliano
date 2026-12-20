# B166 — Structured history package

20 December 2026, 03:30 Europe/Rome. Standalone **Latin–English** Lewis & Short, not part of the Italian dictionary and not yet public. The authorized TEI snapshot and the B163 source-only lookup are pinned. The 51,596 source IDs and 69,322 lookup keys are exactly identical to B163; concatenated source text matches 51,596/51,596 entries. There are 101,992 TEI sense markers and 153,578 text blocks. Source labels and paths are preserved, not reinterpreted. No Italian glosses, translations or added source paraphrases.

Build and test (paths point to authorized local inputs; no data bundled in this repository):

```sh
python benchmarks/b166/structured.py build authorized.xml historical-b163.sqlite CC-BY-SA-4.0.txt stage-b166
python benchmarks/b166/check_package.py stage-b166 historical-b163.sqlite
```

Two clean builds produced identical SQLite (78,995,456 bytes, SHA-256 `1ee18ec69a2ccc9fc008a878422a00e96fd058d8c735371250d7b212edba53a4`) and ZIP (27,219,665 bytes, SHA-256 `9ca2595dcaa549bea6e8b2222987d1ac2ae20811bcdaa2225f3efc42157f08b9`). ZIP contains the independently licensed, modified data, manifest/checksums, full CC BY-SA 4.0 terms and source notice; individual HTML detail pages include TEI IDs and a best-effort lemma link, not an asserted exact per-ID external permalink. SQLite foreign-key and quick checks passed. HTTP smoke tested amō, the three independent sum results, absent lemma and invalid ID, then 64 seeded held-out entry pages (59 showed a sense heading). The ZIP delivered by HTTP matched the verified archive byte-for-byte; all constituent hashes passed. This is technical, not editorial, validation.

No browser, offline/iPad, CI or production deployment claimed. The localhost server is not a production hosting solution. Next: a static indexed tablet preview with bounded request sizes, and a hosting-compatible independent download, preserving visible language labels, license, attribution and access to modifications. Keep B130 and B165 untouched until the exact candidate passes. Do not mix in B161 Italian glosses.
