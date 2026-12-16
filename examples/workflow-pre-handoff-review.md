# Workflow: pre-handoff review

**Goal:** a screen that's accessible, on-system and has every state engineering will ask about, before handoff.

## 1. Critique
> Critique this frame: `<figma frame link>`

You get a ranked list (S4 → S2) with measured contrast, target sizes and heuristic findings, each pinned to a layer. **Approve** which comments to post. Fix the S4/S3 items.

## 2. Re-run the critique
> Run the critique again on the same frame.

Fixed issues get a "Fixed" reply and are resolved; nothing is posted twice.

## 3. Drift check
> Run a drift audit on `<same link>` and save the report as `handoff-drift.md`.

Work the fix list top-down: **reset** raw overrides, **rebind** exact matches, **snap** near-matches, and take the **decide** items to the design-system owner.

## 4. Edge states
> Generate the edge states for this screen.

Empty, loading, error, offline, permission-denied and long-content frames appear next to the original, built from your components, and drift-checked.

## 5. Final pass
> Critique the new edge-state frames.

Error and empty states are where unlabeled fields and vague messages hide.

**Handoff package:** the original + state frames, the resolved comment threads, and `handoff-drift.md` with a score.
