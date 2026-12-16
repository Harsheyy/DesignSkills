---
name: drift-detector
description: Audits a Figma frame, page or file for design-system drift (detached instances, hardcoded colours, spacing and radii not bound to variables, raw overrides on component instances, and, when Code Connect is set up, components that don't match code) and produces a reproducible design-system health score with a fix list. Use when someone asks for a design system audit, health score, token coverage, "are we using our components", "find detached instances", "hardcoded hex values" or design/code drift on a Figma URL. Needs the Figma MCP server.
---

# Drift Detector

Measure how far a Figma frame has drifted from its design system, and say exactly which layer to fix and which token to fix it with. The score is a formula over counts the Plugin API reports, not an opinion. Running it twice on an unchanged file gives the same number.

## Inputs
- A Figma URL with a `node-id` (frame or section). For a whole page, run once per top-level frame and aggregate (step 4).
- Optional: code repo path, to cross-check Code Connect mappings against component source.
- Optional: custom weights (default below).

## Procedure

### 1. Session + design-system inventory
1. `create_session` with the fileKey.
2. The audit script reads **local** variables for nearest-token suggestions. Whether the file also uses a **library** is only known after the audit (see *Library or local?* below); handle it there.

### 2. Run the audit script
Read `scripts/figma-audit.js`, replace `__TARGET_ID__` with the node id, and send it whole as `use_figma` `code` (read-only). Use `drift.metrics` and `drift.findings`:

| rule | what it means | how it's detected |
|---|---|---|
| `detached-instance` | Frame that used to be a component instance | `node.detachedInfo` (Plugin API) gives the source component id/key |
| `hardcoded-color` | Solid fill/stroke not bound to a variable or style | `paint.boundVariables.color` and `fillStyleId`/`strokeStyleId` empty |
| `hardcoded-spacing` | Auto-layout gap/padding > 0 not bound | `node.boundVariables[field]` missing |
| `hardcoded-radius` | Corner radius > 0 not bound | same |

**Instance scoping (important):** inside an instance, only **overridden** fields count against this frame (`instance.overrides`). Unbound values inherited from the main component are the component's debt. Report them separately only if the user audits the library itself.

**Large frames:** the return is capped at ~60 KB. If there's a `truncation` block, `metrics` and `findingCounts` are complete, so **the score is exact**, but the fix list is partial. For a full fix list, re-run on each id in `truncation.childFrames` and merge. Never present a truncated fix list as complete; state how many findings were omitted.

Each finding carries `nearestToken` (scope-compatible tokens only), `fields` (every unbound field on that layer with that value) and `onScale`. Sort fixes into buckets:
- **reset**: the finding is a raw **override on an instance** (`override: true`; ids like `I12:3;4:5`). Fix = reset the override so the component's own token applies, never bind the override to a lookalike token. If the override is intentional, say which component variant or token is missing. Checked first: an override that happens to equal a token (e.g. a disabled-text grey on an enabled label) is still a reset.
- **rebind**: `nearestToken.exact` (colour Δ < 1, unrounded) or number exactly on the scale → same value, just unbound.
- **snap**: colour Δ ≤ 6, or number within 2 of **exactly one** nearest token → almost certainly the intent.
  If `nearestToken.outOfScopeExactMatch` is set, the same colour exists as a token whose scopes forbid this use (e.g. a stroke-only border colour used on text). Put it in **decide** and name that token: either the token's scope is too narrow or the layer is using the wrong role.
- **decide**: everything else, *including ties* (e.g. radius 6 between `radius/sm` 4 and `radius/md` 8; the script sets `nearestToken.tie: true`). Flag for a human.

**Library or local?** `drift.metrics.boundVariableSources` lists the collections bound values come from. If any is `remote: true`, the file uses a library: run `search_design_system` for the tokens the findings need so suggestions name library tokens.

### 3. Code Connect (optional)
`get_code_connect_map` on each id in the audit's `drift.mainComponents` (distinct main components behind instances in the frame).
- `{}` for all → Code Connect isn't set up (it needs an Organization/Enterprise plan). Report "Code Connect: not configured" and leave it out of the score. Don't penalise.
- With mappings and a repo path: for each mapped component, compare Figma component properties (`componentPropertyDefinitions` on the component set) with the code component's props (read the source at `codeConnectSrc`). Report props present on one side only, and variant values that don't exist in code. These are `code-mismatch` findings.

### 4. Score
```
tokenCoverage       = bound / checkable                       (paints + spacing + radii)
componentIntegrity  = 1 − detached / (instances + detached)
overrideHygiene     = 1 − instancesWithRawOverrides / instances
codeParity          = 1 − mismatchedComponents / mappedComponents   (only if Code Connect configured)

score = round(100 × Σ wᵢ·metricᵢ / Σ wᵢ)
default weights: tokenCoverage 0.5, componentIntegrity 0.3, overrideHygiene 0.2, codeParity 0.2 (when present)
```
For a page: sum the raw counts across frames first, then compute (don't average per-frame scores). Metrics with a zero denominator are 1.0 and are listed as "n/a (nothing to check)".

Grades: 90–100 healthy · 75–89 drifting · 50–74 at risk · <50 off-system.

### 5. Report
Write the report as Markdown (template: `references/report-template.md`). Put it where the user asks; default `./drift-report-<frame-name>-<YYYY-MM-DD>.md`. Always record the weights used. It includes the score, the metric table with raw counts, the fix list grouped reset / rebind / snap / decide, each finding with a node link `https://www.figma.com/design/<fileKey>?node-id=<id with : → ->` (for an instance sublayer `I12:3;4:5`, link the top-level instance `12-3` and name the layer), the Code Connect status, and the audit script version.

Optionally, and only after the user approves the exact text, pin one Figma comment on the frame with the score and the top 3 fixes, using the `dc:`-style fingerprint `dd:summary:<frameId>` so re-runs update it instead of stacking.

## Boundaries
- **Scope rules.** Contents of a detached instance count as frame-owned (the detach itself is the integrity penalty; say so if its contents add findings). The script's `critique` block is not part of a drift report: mention it only when it changes a fix (e.g. a raw override that also fails contrast confirms **reset**). For a page or several frames, report each frame and add one aggregate line (sum the raw counts, then score). Name overridden instances from `drift.metrics.rawOverrideInstanceIds`.
- Read-only. Never rebind or reattach anything unless the user asks. If they do, do it in a separate step and re-run the audit to show the score change.
- Typography (unbound font size/family) is **not** scored in v1: many systems use text styles inconsistently, and it would swamp the signal. Mention unstyled text counts only if the file defines text styles.
- Gradients and image fills aren't checked for binding.

## Files
- `scripts/figma-audit.js`: deterministic audit (shared byte-for-byte with `design-critique`).
- `references/report-template.md`: report layout.
- `references/scoring.md`: rationale for the formula and weights, with worked example.
