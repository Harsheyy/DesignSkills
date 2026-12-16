# drift-detector: blind run on the Pantry/Pebble app (scored)

Runner: fresh agent with only the skill folder and the file URL, told not to read `evals/` or git history; read-only. Audit script 1.5.0. Scored against the key committed **before** the file was built ([answer-key.md](../../app-fixture/answer-key.md), commit `36ce8f3`; node map `7618215`). Raw output: [drift-blind-run.json](drift-blind-run.json).

| Key | Expected | Runner | Bucket (expected → runner) | Match |
|---|---|---|---|---|
| D1 | Browse price override #A8A29E | `I1:70;1:50` #A8A29E | decide or rebind → rebind | ✅ |
| D2 | detached ProductCard | `1:82` (from 1:47) | detached → detached | ✅ |
| D3 | Grid gap 10 (tie 8/12) | `1:65` 10, tie | decide → decide | ✅ |
| D4 | Summary fill #F5F5F5 | `1:93` → `color/bg/subtle` Δ1.0 | snap → snap | ✅ |
| D5 | Summary radius 10 | `1:93` → `radius/md` | snap → snap | ✅ |
| D6 | Legal text #78716C | `1:110`, nearest text token Δ53.7 | decide → decide | ✅ |
| D7 | Refund label override #A8A29E | `I1:128;1:30` | decide or rebind → rebind | ✅ |
| D8 | Scrim #000000 50% | `1:119` | decide → decide | ✅ |

- **Recall 8/8, precision 8/8. Buckets 8/8** within the pre-registered allowances. Clean frame `Order placed`: **0 findings, 100**, as registered.
- **Scores:** Browse 85, Checkout 84, Substitute item 88, Order placed 100.
- **Determinism: pass.** An independent second build (separate file, same `build-app.js`) audited by me gave identical node ids, metrics, findings and scores on all four frames.
- **Pre-registered prediction failed:** "Browse scores lowest". Checkout scored lowest (84 vs 85). The off-scale radius counts as four unbound corner values on a frame with only 19 checkable values, which costs more coverage than I estimated. The key is unchanged; the miss is recorded here.

## What the runner found wrong with the skill, and the fixes (audit 1.6.0)
| Issue | Fix |
|---|---|
| "rebind" is value-only: both raw overrides equal `color/disabled/text`, so the rule said "bind the enabled label to the disabled token" | new **reset** bucket, checked first: raw overrides on instances get "reset the override"; findings carry `override: true` |
| Overridden instances only counted, not named | `rawOverrideInstanceIds` |
| A same-hex token in another scope was invisible (Legal text = stroke-only `color/border/default`) | `nearestToken.outOfScopeExactMatch`; SKILL.md says to name it in **decide** |
| Colour distance rounded before the Δ < 1 test | exactness computed unrounded (`nearestToken.exact`) |
| Node links for instance sublayers | link the top-level instance, name the layer |
| Library check ordered before the audit that reveals it | single post-audit step |
| Detached contents, critique block, page totals unspecified | explicit scope rules in SKILL.md |

Not changed: the script reads every variable's value in one pass, which the figma-use skill discourages for very large token sets. That's fine at this scale and is listed as a known limit.
