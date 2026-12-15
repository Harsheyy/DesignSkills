# design-critique v1: blind run 1 (CONTAMINATED, superseded by run 2)

Runner: fresh agent, given only the skill folder + two frame URLs; told not to read `evals/`.
Fixture file, frames `3:3` (seeded) and `3:30` (clean). Comments posted: 11.

| Key | Found | Node | Notes |
|---|---|---|---|
| C1 | ✅ | 3:8 | merged with C8 |
| C2 | ✅ | 3:21 | S4 |
| C3 | ✅ | 3:5 | |
| C4 | ✅ | 3:16 | |
| C5 | ✅ | 3:12 | |
| C6 | ✅ | 3:20 | also noted it sits under the wrong field (valid) |
| C7 | ✅ | 3:23 | |
| C8 | ✅ | 3:8 | merged into C1 comment |
| C9 | ✅ | 3:29 | merged with C10 |
| C10 | ✅ | 3:29 | |

Extras: 3:9 promo (acceptable extra), 3:27 third primary button (acceptable extra). False positives: 0. Clean frame: 0 pinned, 0 S≥3.

**Recall 10/10, precision 10/10, but contaminated:** `references/comment-format.md` examples were written from this fixture (Continue / Delete / Close), which leaks C2, C3, C7. The runner flagged it. Examples were replaced with an unrelated domain and the eval re-run on a fresh rebuild (run 2).

Instruction issues the runner reported (all fixed in v1.1 of the skill): advisory-target severity conflict, merge vs fingerprint rule, no clean-frame summary, no base severity for 1.4.1, examples leaking the answer.
