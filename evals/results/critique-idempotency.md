# design-critique: re-run idempotency test

File: eval fixture, frame `3:3`, with the 11 comments from blind run 1 open.

1. Fixed C3 on canvas: `Close` 20×20 → 44×44.
2. Re-ran the script-measured checks. Fingerprints now: `dc:1.4.3:3:8`, `dc:3.3.2:3:16`, `dc:1.4.3:3:21`.
3. Diffed against open `dc:` fingerprints on the frame:
   - new and not already open: **0 → 0 comments posted** (no duplicates)
   - open but no longer found: **`dc:2.5.8:3:5`** → replied `Fixed as of 2026-12-15 (design-critique re-run): Close is now 44×44.` via `figma.comments.reply({uuid, message})`, then resolved via `set_comment_resolved_state`.
4. Reverted `Close` to 20×20 so the fixture matches the answer key again.

Result: **pass.** No duplicate posts; the fixed issue's thread was answered and resolved. Finding: `figma.comments.reply` takes `{ uuid, message }` (discovered by schema probing; now documented in SKILL.md).

## Comment API facts established by experiment (E1)
- `figma.comments.create({ message, anchor: { type: 'NODE', nodeId } })` posts a real comment as the signed-in user, pinned with `node_offset`. No REST token needed.
- Anchoring to an instance sublayer (`I…;…`) fails ("node was not found"). Anchor to the instance.
- `create({ message })` without an anchor posts an unpinned canvas comment. Don't do this.
- Dev Mode annotations (`node.annotations = [{ labelMarkdown, categoryId }]`) also pin, including on instance sublayers: the documented fallback.
