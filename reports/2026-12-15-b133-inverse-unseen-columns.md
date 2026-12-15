# B133: first unseen full columns, Italian to Latin

15 December 2026. Frozen extractor 8cd404b084c1b284b82a19699f64b9f7407f6616; no tuning after viewing predictions. BookReader scan positions n121 and n651 in Calonghi–Rivoire 1895, left columns only (printed column numbers 219 and 1279). The third requested scan, n381, was truncated in transfer and not scored. All three are outside ±2 positions of development and B133 sample pages. One reviewer marked full columns from the facsimiles before opening the corresponding OCR, including numbered homonyms. BookReader-to-DjVu mapping and exact scan dimensions were checked. Alignment uses vertical line centers only; every annotated start had precisely one OCR line in the frozen tolerance. The end of each column is not an entry boundary: outgoing spans are not scored. Neither scans nor OCR text are included in this commit.

| Metric | Baseline | Inverse candidate |
|---|---:|---:|
| Starts found | 2/13 | 7/13 |
| Internal full spans | 1/11 | 5/11 |
| Extra starts in the two scored columns | 0 | 0 |

The inverse candidate found 7/9 starts on n651 but missed both numbered homonyms and returned no candidates on n121. On n121 only two heading-like rows qualified in the calibration band (three required), despite four printed starts across the column. This is abstention, not evidence that the column contains no entries. Zero false splits in two columns does not establish a general false-positive rate. It does not confirm the prior 17/20 exact-span result on B133.

Entry-point Python CLI ran on checksum-pinned B132 OCR twice with byte-identical result; nine unit tests passed (including geometry ambiguity and internal false splits). Source rights, editorial review, L06, Pages and main unchanged. Next: test recovery of numbered headings and sparse-column calibration on separate development pages, then obtain a new untouched panel with both directions and column/page continuations. Keep these coordinates frozen and do not retroactively tune the scored candidate.
