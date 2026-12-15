# drift-detector: determinism and score-movement test

All runs use `figma-audit.js` (v1.1.0 on the original fixture, v1.2.0 on the rebuild; v1.2.0 changed only contrast quantization, not drift logic).

| Run | File | Frame | checkable | bound | instances | detached | raw-override instances | Score |
|---|---|---|---|---|---|---|---|---|
| A | original fixture | `Sign up` 3:3 | 34 | 26 | 4 | 1 | 1 | 77 |
| B | rebuild via `build-fixture.js` | `Sign up` 1:26 | 34 | 26 | 4 | 1 | 1 | 77 |
| C | rebuild, after binding `Form.itemSpacing` → `space/12` (fixes D4) | 1:26 | 34 | 27 | 4 | 1 | 1 | **79** (78.71) |
| D | rebuild | `Sign in` 1:53 (clean) | 10 | 10 | 3 | 0 | 0 | **100** |
| E | original fixture | `Sign in` 3:30 (clean) | 10 | 10 | 3 | 0 | 0 | 100 |

- **Determinism:** A and B are independent builds of the fixture and give identical counts and the same 6 findings (D1–D6), in the same order.
- **Pre-registered prediction** (answer-key.md): 77 → 79 after fixing D4; clean = 100. **Observed: 77 → 79, clean 100. Pass.**
- **Recall 6/6, precision 6/6** on the seeded frame; 0 findings on both clean frames.
- **Near-token suggestions:** D2 `#F5F6F8` → `color/bg/canvas` (Δ1.7, "snap"); D4 `13` → `space/12` (Δ1, "snap"); D3 radius `6` → `radius/sm` (Δ2, "snap"); D1/D5 no close token (Δ85/Δ90, "decide"), which is correct since both are off-palette.

## Experiments that settled implementation choices
| Question | Tried | Observed | Chosen |
|---|---|---|---|
| E2 Detect detached instances? | `node.detachedInfo` vs name-matching frames to component names | `detachedInfo` returned `{type:'local', componentId:'1:19'}` on the detached frame and nothing on regular frames | `detachedInfo` (exact, gives the source) |
| Walk instance sublayers? | `root.findAll()` vs a manual `children` recursion | `findAll` in the MCP runtime skipped instance sublayers: button labels went missing, and a 2.54:1 CTA was missed | manual recursion |
| Inherited vs overridden values | count everything vs `instance.overrides` scoping | Without scoping, every instance would re-report component internals | scope to overridden fields |
| E4 Code Connect | `get_code_connect_map` on fixture components | `{}`; both of the user's plans are Starter/Pro, and Code Connect needs Org/Enterprise | optional metric, excluded from score when absent |
