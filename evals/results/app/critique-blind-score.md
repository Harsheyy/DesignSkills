# design-critique: blind run on the Pantry/Pebble app (scored)

Runner: fresh agent with only the skill folder and the file URL, told not to read `evals/` or git history. Posting was pre-approved for this fictional file. Audit script 1.5.0. Scored against the key committed before the build ([answer-key.md](../../app-fixture/answer-key.md)). Raw output: [critique-blind-run.json](critique-blind-run.json).

| Key | Expected | Posted | Match |
|---|---|---|---|
| A1 | hero headline over a near-white photo | `1:58` S3 · 1.4.3, screenshot-verified (≈1.3:1 estimate) | ✅ |
| A2 | Filter button 20×20 | `1:64` S3 · 2.5.8 + H2 | ✅ |
| A3 | card price 2.52:1 | `1:70` S3 · 1.4.3 + H1 | ✅ |
| A4 | promo field without a visible label | `1:96` S3 · 3.3.2 + H6 | ✅ |
| A5 | "Error: E_PHONE_422" | `1:101` S3 · H9 + H2 | ✅ |
| A6 | disabled Place order, no reason | `1:108` S3 · H1 | ✅ |
| A7 | destructive full-width above primary | `1:106` S3 · H5 + H8 | ✅ |
| A8 | 10px legal text | `1:110` S2 · text-size + H3 | ✅ |
| A9 | Refund label 2.52:1 | `1:128` S3 · 1.4.3 + H1 | ✅ |
| A10 | Close button 16×16 | `1:123` S3 · 2.5.8 | ✅ |

- **Recall 10/10. Precision 10/10** (10 pinned comments, all true; 0 false positives).
- **Traps:**
  - T1 (sibling dark panel): not flagged ✅
  - T2 (disabled contrast): reported as exempt, not posted ✅
  - T3 (nav title as heading): no hierarchy finding ✅
  - T4 (text under the scrim): not graded ✅

  Audit 1.4 would have produced T1 and T2 as contrast failures and a nav-title hierarchy inversion. 1.5 removed all three.
- **Clean frame `Order placed`:** summary only, 0 findings at severity ≥2 ✅
- **Acceptable extras:** 43px button-height advisories (severity 1, summary only) on three frames.

## Gaps the runner reported, and fixes (audit 1.6.1 + docs)
| Gap | Fix |
|---|---|
| Back button inside the NavBar instance never size-checked | script checks controls inside *non-interactive* instances (test added) |
| No rule for posting a visually estimated ratio (text over images) | allowed as "visually estimated ≈x:1", never two decimals; borderline cases go to "couldn't verify" |
| No severity for a disabled primary with no reason | H1 base 2 +1 primary path = S3, documented |
| Summary counts: findings or comments? | comments, documented |
| Contrast fixes need token values the script doesn't return; runner named a style that doesn't exist | read tokens with one call; never name a style or token that isn't in the file |
| Empty icon buttons and clipped content have no check | added as eye-checks with severities |

Not changed: severity of a contrast failure on a decision-critical secondary action stays at the base table (3). Modifiers apply to heuristic findings only, which keeps script-measured severities reproducible.
