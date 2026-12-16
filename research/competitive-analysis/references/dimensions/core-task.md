# Core-task UX

**Serves KITs like:** is their product actually easier for the job customers hire it for.

Onboarding is covered by `../patterns.md`. This dimension covers the **main job**, e.g. "create a patient note and sign it", or "build a report and share it".

## Capture
- Only with an account the user owns and provides, after checking the site's terms. Never with made-up identities, never with payment details.
- Claude in Chrome: one screenshot and one page-text dump per step, the exact action taken, and the URL. Use the same task script for every competitor and for the baseline product.
- Write the task script before capturing: its start state, the finish condition, and the test data used.

## Claims
- `friction` per step (fields, decisions, clicks_to_next), as for onboarding.
- `fact` claims for the task's measurable totals: steps to finish, total fields, total decisions, and whether any step needed help docs.
- `pattern` with screenshot evidence where text can't show it.

| Pattern | Definition | Evidence that counts |
|---|---|---|
| template-first | The task starts from a template picker | The picker copy |
| blank-canvas start | The task starts empty | Screenshot of the empty state |
| inline AI assist | AI offered inside the task flow | The prompt or button copy |
| modal wizard | The task runs in a multi-step modal | Step headings |
| keyboard-first | The flow is built around commands or shortcuts | The hint copy ("Press / for commands") |
| hard paywall mid-task | The task can't be finished without upgrading | The upgrade copy |

Time to finish is measured live and varies by run. Report the median of 3 runs, or skip it: steps and decisions are steadier.
