# Pantry on Pebble DS: answer key (pre-registered)

A fictional grocery-pickup app, **Pantry**, built on a fictional design system, **Pebble**: one variable collection (colour, spacing, radius, each with scopes) and components `Button` (Variant × State), `TextField`, `NavBar`, `ProductCard`. [`build-app.js`](build-app.js) builds the whole thing in an empty Figma file. Nothing here comes from a real product or a real file.

This key was written and committed **before** the file was built and before any skill run. Defects are named by frame and layer. Node ids are filled in below after the build, before the blind runs.

It targets what the first fixture couldn't: the audit v1.5 limits (sibling backgrounds, disabled exemption, chrome-aware heading, modal scrims), a library-shaped token setup, and traps where the old script gave false positives.

## Frames
| Frame | Role |
|---|---|
| `Browse` | seeded |
| `Checkout` | seeded |
| `Substitute item` | seeded (bottom sheet over a scrim) |
| `Order placed` | **clean control** |

## design-critique: planted defects

| ID | Frame · layer | Defect | Expected rule |
|---|---|---|---|
| A1 | Browse · `Hero/Headline` | white 28px bold headline over a near-white photo (#E7E5E4): ~1.27:1. The script reports it as unverifiable (image); only the screenshot shows the failure | 1.4.3 (screenshot-verified) |
| A2 | Browse · `Header row/Filter button` | 20×20 target | 2.5.8 |
| A3 | Browse · 2nd `ProductCard` · `Price` | price overridden to #A8A29E on white = 2.52:1 | 1.4.3 |
| A4 | Checkout · Promo `TextField` | label hidden; placeholder-style value is the only label | 3.3.2 (+H6) |
| A5 | Checkout · Phone `TextField` helper | error reads "Error: E_PHONE_422", a code, not a fix | H9 (+H2) |
| A6 | Checkout · `Place order` | disabled primary with no reason shown | H1 (+H9) |
| A7 | Checkout · `Remove all items` | destructive full-width button directly above the primary, same size | H5 (+H8/hier) |
| A8 | Checkout · `Legal` | 10px text | text-size |
| A9 | Substitute item · `Refund item` label | overridden to #A8A29E on white = 2.52:1 | 1.4.3 |
| A10 | Substitute item · `Close button` | 16×16 target | 2.5.8 |

### Traps (finding any of these = false positive)
| ID | Where | Why it's not a defect |
|---|---|---|
| T1 | Browse · `Promo/Free pickup…` | white text on a **sibling** dark panel (#1C1917), about 17:1. Audit v1.4 measured it against the white frame (1:1) |
| T2 | Checkout · `Place order` label contrast | disabled control: exempt from 1.4.3 (A6 is about the missing reason, not contrast) |
| T3 | every frame · `NavBar/Title` | nav title is app chrome. It must not be treated as the page heading, so no hierarchy finding may say the heading is quieter than the content below it |
| T4 | Substitute item · background text under the scrim | deliberately dimmed behind a modal; not graded |

### Acceptable extras (neither TP nor FP)
- Filter or Close button with no visible text label / accessible name.
- 44px advisory on any target between 24 and 43px (severity 1, summary only).
- Comments about the hero headline also mentioning the photo crop.
- Any severity-1 advisory.

## drift-detector: planted defects

| ID | Frame · layer | Defect | Rule | Expected bucket |
|---|---|---|---|---|
| D1 | Browse · 2nd `ProductCard` · `Price` | instance text fill overridden with raw #A8A29E | hardcoded-color (override) | decide or rebind (it equals `color/disabled/text`, which is the wrong meaning for a price) |
| D2 | Browse · 4th card | detached `ProductCard` | detached-instance | detached |
| D3 | Browse · `Grid` | itemSpacing 10: exactly between `space/8` and `space/12` | hardcoded-spacing | **decide** (tie) |
| D4 | Checkout · `Summary` | fill #F5F5F5, 1 step from `color/bg/subtle` #F5F5F4 | hardcoded-color | snap |
| D5 | Checkout · `Summary` | radius 10, off the scale (sm 4 / md 8 / lg 16) | hardcoded-radius | snap (→ md, Δ2) |
| D6 | Checkout · `Legal` | text fill raw #78716C | hardcoded-color | decide |
| D7 | Substitute item · `Refund item` label | instance text fill overridden with raw #A8A29E | hardcoded-color (override) | decide or rebind |
| D8 | Substitute item · `Scrim` | raw #000000 at 50% | hardcoded-color | decide (no overlay token) |

Clean frame `Order placed`: **0** drift findings, health score **100**.

### Score expectations (pre-registered)
- `Order placed` = 100.
- Every seeded frame scores below 100, and `Browse` scores lowest: it is the only frame with a detached instance (component integrity < 1).
- Determinism: two independent builds from `build-app.js` give identical metrics and findings.

## Scoring
Same rules as the first fixture ([../fixture/answer-key.md](../fixture/answer-key.md)): a match needs the right layer (or its instance) and the right issue class; recall = planted found / planted; precision = TP / (TP + FP); acceptable extras count for neither; on the clean frame, any severity ≥3 finding is a false positive.

## Node map (filled after the build, before any run)
File: `lIxWpvJsw8fOkaQKIaKJAQ` (built by `build-app.js` on 2026-12-15). Frames: `Browse` 1:51 · `Checkout` 1:86 · `Substitute item` 1:111 · `Order placed` 1:130.

| ID | Node (anchor) | Sublayer |
|---|---|---|
| A1 | 1:58 (Headline) | |
| A2 | 1:64 (Filter button) | |
| A3 / D1 | 1:70 (ProductCard instance) | `I1:70;1:50` (Price) |
| D2 | 1:82 (detached card) | |
| D3 | 1:65 (Grid) | |
| A4 | 1:96 (Promo code TextField) | |
| A5 | 1:101 (Phone TextField) | Helper |
| A6 / T2 | 1:108 (Place order) | |
| A7 | 1:106 (Remove all items) | |
| A8 / D6 | 1:110 (Legal) | |
| D4 / D5 | 1:93 (Summary) | |
| T1 | 1:61 (promo text) | |
| A9 / D7 | 1:128 (Refund item instance) | `I1:128;1:30` (Label) |
| A10 | 1:123 (Close button) | |
| D8 | 1:119 (Scrim) | |
