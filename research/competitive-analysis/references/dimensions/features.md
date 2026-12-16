# Feature coverage

**Serves KITs like:** where are the gaps, what's table stakes, what does each tier really include.

## Capture
- The feature grid on the pricing page, docs and help-centre pages for each feature in scope, and the API reference. **Prefer docs over marketing:** docs state limits ("up to 5 automations") and marketing pages don't.
- Choose the feature list **before** capturing, from the KITs and the user's own product (baseline row). Don't let a competitor's grid define the rows.

## Claims
One `feature` claim per competitor × feature, with:
- `status`: **yes** (available, quoted), **partial** (limited, add-on, beta, or one tier only; say which), **no** (an explicit statement it's absent), **unknown** (not found; `pages_checked` lists where you looked).
- `tier`: the cheapest tier that includes it, as the page names it.
- `aliases`: other names the page might use. The verifier uses them to catch an "unknown" that was actually on the page.

Never write no from silence. See `../evidence.md`.

| Pattern | Definition | Evidence that counts |
|---|---|---|
| tier-gated feature | A feature appears only from a given tier up | The grid row or the "available on" line |
| add-on pricing | A feature costs extra on top of the plan | The add-on price |
| usage cap | A feature included up to a stated limit | The limit |
| beta label | A feature shipped as beta, preview or early access | The label |

**Table stakes vs differentiators:** don't decide this by "everyone has it". Use the Kano categories in `../synthesis.md`, judged from review themes and the user's win/loss data.
