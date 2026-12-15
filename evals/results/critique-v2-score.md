# design-critique: blind run 2 (scored result)

Runner: fresh agent (no memory of run 1), given only the skill folder + two frame URLs, told not to read `evals/`. Fixture rebuilt from `build-fixture.js` into a **new file** the runner had never seen; comment examples in the skill replaced with an unrelated checkout domain before this run. Node ids below are the rebuild's.

## Seeded frame `Sign up` (1:26): 10 comments pinned + summary

| Key | Found | Rebuild node | Posted as |
|---|---|---|---|
| C1 contrast subtitle | ✅ | 1:31 | S3 · 1.4.3 + hierarchy |
| C2 CTA contrast / looks disabled | ✅ | 1:44 | S4 · 1.4.3 + H1 |
| C3 target 20×20 | ✅ | 1:28 | S3 · 2.5.8 |
| C4 no visible label | ✅ | 1:39 | S3 · 3.3.2 + H6 (+1.4.11) |
| C5 colour-only error | ✅ | 1:35 | S3 · 1.4.1 |
| C6 jargon error | ✅ | 1:43 | S3 · H9 + H2 (also: under the wrong field) |
| C7 destructive as primary | ✅ | 1:46 | S3 · H5 + H8 |
| C8 hierarchy inversion | ✅ | 1:31 | merged into C1 comment |
| C9 10px text | ✅ | 1:52 | S2 · text-size + H3 |
| C10 bundled consent | ✅ | 1:52 | merged with C9 |

- **Recall: 10/10.**
- Acceptable extras (pre-registered): `Sign in instead` third primary + detached (1:50); promo competes (1:32); 43px buttons (summary only, S1).
- **Valid but not in the key:** TextField border `#D1D5DB` on white = **1.47:1**, failing WCAG 1.4.11. Verified: `wcag-contrast` gives 1.47. This is a real defect of the fixture's `TextField` component that the key author missed. It's added to the key below as **post-hoc** (not pre-registered).
- **False positives: 0** (no finding was factually wrong). **Precision: 10/10.**

## Clean frame `Sign in` (1:53): 3 comments pinned (S2) + summary
- S2 · 1.4.11 on Email field border (1.47:1): **true** (the component-level defect above)
- S2 · 1.4.11 on Password field border (1.47:1): **true**, but a duplicate of the same component issue
- S2 · H4 "Reset it by email" not styled as a link: **true** (plain body text, no reaction)
- **Severity ≥3 findings: 0 → false positives by the pre-registered definition: 0.**

## What run 2 changed in the skill (v1.2 → v1.3)
| Runner-reported issue | Fix |
|---|---|
| 1.4.11 ratio not provided by script | `figma-audit.js` 1.3.0 adds `critique.fieldBordersUnder3` (measured, quantized) |
| Component-level issue pinned once per instance | Rule: one finding, pinned on first instance, fingerprint `dc:<rule>:component:<id>` |
| Fingerprint nodeId ambiguous for sublayers | Rule: fingerprint uses the anchor id |
| Severity-1 judgment pinning undefined | Rule: severity 1 is never pinned |
| Summary count with merges | Template: "<n> findings in <k> comments" |
| No figma-use / session guidance | Step 1 now loads figma-use and passes sessionId |
| Detached instances in critique | Rule: drift-detector's job; mention only as visible H4 inconsistency |

## Post-hoc key addition
| ID | Node | Defect | Standard | Sev |
|---|---|---|---|---|
| C11 (post-hoc) | `TextField` component (all instances) | input border 1.47:1 | WCAG 1.4.11 | 2 |
