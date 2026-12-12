# C31 — Integration boundary for the 5,000-key source-backed dictionary
12 December 2026. Design only; no external data packaged or source approvals modified.

## Components and isolation
The C15–C20 source-backed 5,000-key lookup inventory is reproducible in ephemeral staging. It comprises the 1,000-key original draft and 4,000 source-backed candidate keys. The latter are not new original definitions. Never derive an NC-SA dictionary by copying SA source text. Preserve independent source stores and their native identity identifiers; use in-memory result presentation, not a persisted combined search index.

| Component | Current lane | Required before inclusion |
|---|---|---|
| Original editorial | NC-SA | independently reviewed release candidate, original rights |
| Kaikki Italian | SA | exact approved snapshot, attribution and provenance |
| LatinWordNet | SA | exact approved snapshot, data license, rights and attribution |
| MultiWordNet Italian | BY | exact approved snapshot, linkage and attribution |
| Generated form candidates | pending/SA lane | resolved derivative rights and identity linkage |

The mobile demonstration continues to use only the original draft with release_status DEMONSTRATION_ONLY. The C32 pipeline's source_readiness report is deliberately a readiness diagnostic, not authorization.

## Proposed adapter contract
A future approved component is opened read-only after exact manifest/file/hash checks. Each lookup record carries component ID, stable source identity, original spelling, POS, candidate text, source locator, snapshot hash, review status, attribution and license. Do not equate normalized-key equality to sense identity. Display source groups separately; label synset words as lexical candidates, not independently validated definitions. Never use a cross-lane cache of lexical text. Keep bookmarks in a user-owned preferences database using component plus stable identity; retain original C26 numeric IDs until migrated explicitly. Missing/unavailable component must not disable original-only lookup. No silent source update or network dependency for offline operation.

## Required acceptance tests
- Gate exact bundle and channel through pipeline/license_audit.py; gate editorial release separately through pipeline/release_audit.py. Reject unapproved, modified, omitted or extra component files.
- Keep source-specific license notices available offline; verify actual archive/package contents and independent source extractability.
- Reject same-key homonym fusion and never treat source candidates as reviewed translations.
- Test no-network lookup, missing component fallback, updates with stable bookmarks, device latency and memory, offline attribution and access to all permitted source records.
- Verify legal compatibility of app-store terms and independent components before release. No external publication until these gates pass.

No change to the approved legal policy, no redistribution approval, no package or download generated in C31.

## Superseding editorial policy — 12 December 2026
The isolation design above remains relevant for modern components with incompatible conditions, not for linguistic facts, original editorial work or confirmed public-domain material. A unified lexicon is preferred for legally reusable content, with batch-level reproducibility and required notices. No automatic snapshot clearance; the updated legal-compliance.md governs new development.
