# Eval fixture: answer key

**Fixture file:** `DesignSkills — Eval Fixture` (synthetic content, built for this repo). To reproduce it in your own Figma account, run `evals/fixture/build-fixture.js` through `use_figma`. Node ids below are from the reference build, and a rebuild will assign new ones; map them by layer name.

| Frame | Node | Purpose |
|---|---|---|
| `Sign up (seeded)` | `3:3` | 10 critique defects + 6 drift defects, planted on purpose |
| `Sign in (clean)` | `3:30` | Control. Built only from tokens and instances, with no planted defects. Any severity ≥3 finding here is a false positive. |
| `Contrast edge cases` | `5:17` | Gradient, translucent scrim, layer opacity: tests the contrast compositor |

This key was written **before** any skill run was scored (pre-registered). Scoring rules are at the bottom.

## Design critique: planted defects on `Sign up (seeded)`

| ID | Node(s) | Defect | Standard | Sev | Detectable by |
|---|---|---|---|---|---|
| C1 | `3:8` subtitle | `#9CA3AF` on white = 2.54:1 | WCAG 1.4.3 | 3 | audit script |
| C2 | `3:21` Continue button | white label on overridden `#60A5FA` = 2.54:1; primary CTA also reads as disabled | WCAG 1.4.3 (+ H1 affordance) | 4 | audit script |
| C3 | `3:5` Close | 20×20 hit area | WCAG 2.5.8 | 3 | audit script |
| C4 | `3:16` password field | label hidden; placeholder is the only label | WCAG 3.3.2 / 1.3.1 | 3 | audit script |
| C5 | `3:12` email field | error shown only by a red border; no message tied to the field | WCAG 1.4.1 (+ 3.3.1) | 3 | judgment (audit supplies stroke colours) |
| C6 | `3:20` error text | `ERR_422_VALIDATION`: system jargon, no cause or fix | Nielsen H9 (+ H2) | 3 | judgment |
| C7 | `3:23` Delete account (also accept `3:27`) | destructive action styled as a full-width primary, stacked with Continue; three primary-weight buttons compete | Nielsen H5 + hierarchy | 3 | judgment |
| C8 | `3:7` / `3:8` | hierarchy inversion: title 16/400 is quieter than subtitle 20/600 | Visual hierarchy | 2 | audit script (hierarchy) + judgment |
| C9 | `3:29` legal text | 10px body copy | Readability (not a WCAG AA failure) | 2 | audit script |
| C10 | `3:29` legal text | marketing consent bundled into the "continue" agreement (no separate opt-in) | Nielsen H3 (user control) / deceptive pattern | 2 | judgment |

### Pre-registered acceptable extras (count neither as true positives nor as false positives)
- Buttons are 43px tall (<44px platform guidance; passes 2.5.8). This is a real issue in the `Button` component and also appears on the clean frame.
- No password requirements shown on the seeded frame.
- "Sign in instead" (`3:27`) styled as a primary button, when reported separately from C7.
- Promo card (`3:9`) competes with the form, or its placement is questioned.
- No visible "back" affordance besides Close.

**False positive** = a finding that is factually wrong (wrong ratio, wrong size, issue not present), or one at severity ≥3 on the clean frame.

## Drift detector: planted defects on `Sign up (seeded)`

| ID | Node | Defect | Rule |
|---|---|---|---|
| D1 | `3:8` | text fill `#9CA3AF`, unbound | hardcoded-color |
| D2 | `3:9` | fill `#F5F6F8`, unbound (1.7 from `color/bg/canvas`) | hardcoded-color (near-token) |
| D3 | `3:9` | corner radius 6 (not on the radius scale) | hardcoded-radius |
| D4 | `3:11` | `itemSpacing` 13 (not on the spacing scale) | hardcoded-spacing |
| D5 | `3:21` | Button instance fill overridden with raw `#60A5FA` | hardcoded-color on instance override |
| D6 | `3:27` | detached `Button` instance | detached-instance |

Clean frame: **0** drift findings expected.

### Pre-registered score prediction
With default weights (token coverage 0.5, component integrity 0.3, override hygiene 0.2):
- seeded: coverage 26/34, integrity 4/5, hygiene 3/4 → **77**
- after binding `3:11.itemSpacing` to `space/12` (fixes D4): coverage 27/34 → **79** (+1.5 before rounding)
- clean: **100**

## Scoring
- **Recall** = planted defects matched / planted defects. A match needs the right node (or a listed alternative) and the right issue class.
- **Precision** = true positives / (true positives + false positives). Acceptable extras are excluded from both counts.
- Contrast ratios must agree with two independent WCAG implementations to within 0.01 (`evals/results/contrast-crosscheck.json`).

## Post-hoc additions (found by a blind run, NOT pre-registered)
| ID | Node | Defect | Standard | Sev |
|---|---|---|---|---|
| C11 | `TextField` component (every instance, including on the clean frame) | input border `#D1D5DB` on white = 1.47:1 | WCAG 1.4.11 | 2 |

Found by blind run 2. Scored as a valid finding, not a false positive, and kept separate from the pre-registered recall numbers. The clean frame is therefore "clean of planted defects" rather than defect-free.
