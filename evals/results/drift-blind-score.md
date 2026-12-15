# drift-detector: blind run (scored result)

Runner: fresh agent, given only the skill folder and the two frame URLs (original fixture `3:3` / `3:30`), told not to read `evals/`. Raw output: [drift-blind-run.json](drift-blind-run.json). Reports: [sign-up](drift-report-sign-up.md), [sign-in](drift-report-sign-in.md). Scored against the pre-registered key in [answer-key.md](../fixture/answer-key.md).

## Seeded frame `Sign up` (3:3)

| Key | Expected | Runner found | Match |
|---|---|---|---|
| D1 | `3:8` text fill `#9CA3AF` | hardcoded-color `3:8` `#9CA3AF` | ✅ |
| D2 | `3:9` fill `#F5F6F8` (near `color/bg/canvas`) | hardcoded-color `3:9` `#F5F6F8`, bucket snap | ✅ |
| D3 | `3:9` radius 6 | hardcoded-radius `3:9` 6 | ✅ |
| D4 | `3:11` itemSpacing 13 | hardcoded-spacing `3:11` 13, bucket snap | ✅ |
| D5 | `3:21` instance fill override `#60A5FA` | hardcoded-color `3:21` `#60A5FA`, bucket decide | ✅ |
| D6 | `3:27` detached Button | detached-instance `3:27` (local `1:19`) | ✅ |

- **Recall 6/6. Precision 6/6** (no extra findings).
- **Score: 77**, matching the pre-registered prediction (26/34, 4/5, 3/4).

## Clean frame `Sign in` (3:30)
- **0 findings, score 100.** Matches the key.

## Buckets
5/6 are in the bucket the current rules give. The exception is D3 (radius 6, exactly between `radius/sm` 4 and `radius/md` 8). The runner put it in snap, but flagged that the tie was broken arbitrarily. That report led to the v1.3.0 rule: a tie goes to **decide**, and the script now sets `nearestToken.tie`. This was verified in the v1.3.0 regression on the same frame.

## Instruction issues the runner reported, and their fixes
| # | Issue | Fix (version) |
|---|---|---|
| 1 | Radius tie snapped arbitrarily | `tie` flag, ties → decide (1.3.0) |
| 2 | Colour matching ignored variable scopes | scope-aware `nearestColor` (1.3.0) |
| 3 | Per-value dedupe hid the other unbound corners | `fields` array per finding (1.3.0) |
| 4 | Only the first unbound paint was counted | all paints counted (1.3.0) |
| 5 | Bucket thresholds mixed units | units stated in SKILL.md |
| 6 | No way to tell whether a library is in use; main-component ids missing | `boundVariableSources`, `mainComponents` (1.3.0) |
| 7 | Report filename / no weights line | default filename documented; weights line in template |
| 8 | figma-use load path | SKILL.md names both routes |
| 9 | Detached finding had no field/value | documented in the template |

No Figma comments posted and no file changes during the run (read-only, as instructed).
