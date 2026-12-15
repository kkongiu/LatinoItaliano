# B133 extractor follow-up — Layout and Italian-to-Latin segmentation

15 December 2026. Used six non-panel page positions per edition (18 total, disjoint from the frozen panel and its two-page neighborhood). OCR-only development diagnostics, not adjudicated dev precision. Two changes were assessed separately against the existing scorer: geometry-based running-header isolation with conservative fallback, then a direction-specific Italian head candidate (capitalized head, comma, consistent column inset). No new OCR, training, or source texts published. The fixed-layout baseline reproduced the complete previous scores exactly. Feature code was hashed before the comparisons; the previous aggregate and earlier case notes were already known, so this is not prospective independent confirmation.

| Frozen scan panel | Exact starts | Exact exclusive ends | Both exact, no intervening proposal |
| --- | ---: | ---: | ---: |
| Baseline | 14/60 | 15/60 | 8/60 |
| Header-only | 14/60 | 15/60 | 8/60 |
| Header + Italian heading heuristic | 32/60 | 32/60 | 25/60 |

The entire exact-span gain comes from the Italian-to-Latin book: 0/20 to 17/20 (18 starts and 17 ends); both Latin-to-Italian editions remain 8/40 combined. Column-window exact 1/12 to 5/12, page-window exact 0/12 to 4/12. Header-only labels agreed on 17/18 development and 30/30 frozen pages, but agreement is neither a ground-truth header score nor evidence of better segmentation. The complete per-slot comparison preserves misses. No exhaustive false-positive/false-negative census across all lines; the existing internal-split count applies only to a subset. Fifteen local unit tests passed and the real CLI read the pinned OCR ZIP without text in public outputs.

Retain the inverse branch as a candidate, not an import rule. Next: scan-first on completely new pages, including short entries, same-line headings, homonyms and cross-page cases; measure spurious splits across full columns. Latin-to-Italian still needs a separate cue investigation. No L06 certification, changes to database, main or public PWA.
