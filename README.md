# DesignSkills

Claude skills that turn design judgment into rules a machine can follow, and that are **measured** against a seeded test file instead of just demoed.

| Skill | What it does | Status |
|---|---|---|
| [`design-critique`](skills/design-critique/SKILL.md) | Reviews a Figma frame against WCAG 2.2 AA, Nielsen's 10 heuristics and visual hierarchy, then pins severity-ranked comments on the exact layers in Figma. Re-runs don't duplicate comments; they resolve the ones you fixed. | ✅ verified (see Evals) |
| [`drift-detector`](skills/drift-detector/SKILL.md) | Finds detached instances, unbound colours/spacing/radii and raw instance overrides (plus Code Connect mismatches when available), and outputs a reproducible design-system health score with a fix list. | ✅ verified |
| [`edge-state-generator`](skills/edge-state-generator/SKILL.md) | Generates empty, loading, error, offline, permission-denied and long-content versions of a screen using only your design system's components, and self-checks with the drift audit. | 🧪 draft |
| [`research-synthesis`](skills/research-synthesis/SKILL.md) | Interview transcripts → FigJam affinity map. Every quote is verified verbatim against the transcript by a script before it reaches the board. | 🧪 draft (quote verifier tested) |
| [`competitive-teardown`](skills/competitive-teardown/SKILL.md) | Step-by-step captures of competitor onboarding/pricing, pattern annotations, and a weekly diff monitor. | 🧪 draft |

## Install

Copy a skill folder into `~/.claude/skills/` (or your project's `.claude/skills/`):

```bash
git clone https://github.com/Harsheyy/DesignSkills
cp -r DesignSkills/skills/design-critique ~/.claude/skills/
```

The Figma skills need the [Figma MCP server](https://help.figma.com/hc/en-us/articles/32132100833559) connected. Then: *"Critique this frame: <figma link>"* or *"Run a drift audit on <figma link>"*.

## How it works

Both verified skills share one read-only Plugin API script, [`figma-audit.js`](skills/drift-detector/scripts/figma-audit.js). It walks the node tree, not a screenshot:

- **Contrast**: composites each text layer's colour over its ancestors' fills (translucency, layer opacity, gradient worst case), quantizes to 8-bit, and applies the WCAG relative-luminance formula and large-text thresholds.
- **Targets, labels, text size, hierarchy order**: measured from bounding boxes, layer visibility and font metrics.
- **Drift**: `boundVariables`, `detachedInfo` and `instance.overrides`. Values inherited from a component count against the component, not every screen that uses it.

The model does what a script can't (heuristics, copy and severity), and every judgment must point at a node id. Comments carry a fingerprint (`dc:<rule>:<node>`), so a re-run posts only new issues and replies "Fixed" to, and resolves, threads whose issue is gone.

## Evals

A synthetic Figma fixture with a **pre-registered answer key** ([`evals/fixture/answer-key.md`](evals/fixture/answer-key.md)): a `Sign up` screen with 10 planted critique defects and 6 planted drift defects, a clean `Sign in` control, and contrast edge cases. [`build-fixture.js`](evals/fixture/build-fixture.js) rebuilds it in any Figma file.

Critique runs were **blind**: a fresh agent got only the skill folder and two frame URLs, not the key.

| Check | Result |
|---|---|
| Critique: recall / precision on seeded frame (blind run 2, clean) | **10/10 recall, 10/10 precision** on planted defects ([scoring](evals/results/critique-v2-score.md)). Also found one real 1.4.11 defect the key had missed. |
| Critique: false positives on clean control | 0 findings at severity ≥3. 3 severity-2 comments, all true (they include the missed 1.4.11 defect) |
| Critique: re-run idempotency (fix one issue, re-run) | 0 duplicate posts; fixed thread replied + resolved ([log](evals/results/critique-idempotency.md)) |
| Contrast ratios vs two independent WCAG libraries (`wcag-contrast`, `get-contrast`) | 11/11 agree to 0.01 ([data](evals/results/contrast-crosscheck.json)) |
| Drift: recall / precision | 6/6, 6/6; 0 findings on clean frame |
| Drift: determinism | two independent fixture builds → identical counts and score (77) |
| Drift: pre-registered score movement | predicted 77 → 79 after fixing one planted defect; observed 77 → 79 ([log](evals/results/drift-determinism.md)) |
| Drift: blind skill run | **6/6 recall, 6/6 precision**, scores 77 and 100 as pre-registered; 5/6 in the right fix bucket (the radius tie that missed it led to the tie → decide rule) ([scoring](evals/results/drift-blind-score.md)) |
| **Second fixture: fictional app on a fictional design system** ("Pantry" on "Pebble", built by [`build-app.js`](evals/app-fixture/build-app.js), key committed before the build) | Critique blind: **10/10 recall, 10/10 precision**, all 4 false-positive traps avoided, clean frame clean ([scoring](evals/results/app/critique-blind-score.md)). Drift blind: **8/8**, 8/8 buckets, clean = 100, two independent builds identical; one pre-registered score-order prediction failed and is recorded ([scoring](evals/results/app/drift-blind-score.md)) |

Offline tests: `node evals/test-audit.mjs` (no dependencies) checks that the two script copies are identical, re-checks measurements against a mock Figma API, and confirms a 680-finding frame stays under the 60 KB output limit with every cut reported.

Blind run 1 scored 10/10 but was **contaminated**: the comment examples in the skill had been written from the fixture. The runner flagged it, the examples were replaced, and run 2 used a freshly built copy ([details](evals/results/critique-v1-score.md)).

## Known limits
- Static frames only: focus order, screen-reader names, reflow and motion are reported as "not assessable".
- Text over **image** fills can't be measured from the node tree; the skill checks the screenshot and says so.
- Interactive layers are detected by name/component name (`button`, `close`, `link`…) or prototype reactions. Unnamed hit areas can be missed.
- Code Connect requires a Figma Organization/Enterprise plan; without it, the code-parity metric is omitted rather than scored as 0.
- Typography binding isn't scored in v1.
- Backgrounds are found by paint order at the text's centre point, so a layer under only part of a long text line can be missed. Vector shapes (blobs, illustrations) behind text are not treated as backgrounds.
- The token inventory reads every local variable in one pass; very large token sets (thousands of variables) may be slow.
- Disabled state is read from layer names and component properties (`State=Disabled`, `disabled=true`). A control that only *looks* disabled is measured normally.

## License
MIT
