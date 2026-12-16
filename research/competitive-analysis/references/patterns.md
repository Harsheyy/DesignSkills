# Pattern vocabulary: pricing & onboarding

Other dimensions keep their vocabularies in `dimensions/<name>.md`; the verifier reads every table headed "Pattern".

Annotate with the **exact pattern name** from the first column (the verifier checks it). If nothing fits, write `other: <plain description>`; don't force a label. Every annotation quotes the page text that shows the pattern.

## Pricing

| Pattern | Definition | Evidence that counts |
|---|---|---|
| anchored pricing | The most expensive tier (or a crossed-out "regular" price) is shown first or prominently so the others look cheap | The high price and its position, or the struck-through price |
| decoy tier | A tier priced close to a better one, mainly to make that one look like the obvious pick | Two adjacent prices plus the feature gap |
| most popular badge | One tier is labelled "Most popular", "Recommended", "Best value" | The badge text |
| annual-default toggle | The monthly/annual switch is set to annual when the page loads | The toggle state and its label ("Billed yearly") |
| monthly-equivalent of annual price | An annual plan is shown as a per-month figure | "/mo" price with "billed annually" |
| annual discount callout | The saving from paying yearly is stated | "Save 20%", "2 months free" |
| per-seat pricing | Price scales with users | "per user", "per seat", "per member" |
| flat pricing | One price regardless of users | "unlimited users" with a single price |
| usage-based meter | Price scales with use (credits, API calls, storage) | The unit and its price |
| free tier ceiling | A free plan with a stated limit that triggers the upgrade | The limit ("up to 250 issues") |
| feature-gated comparison table | A grid of features with checkmarks per tier | A row that differs by tier |
| contact sales top tier | The top tier has no price, only "Contact sales"/"Talk to us" | The CTA text |
| no-card trial | A trial that doesn't ask for a card | "No credit card required" |
| credit-card-upfront trial | A trial that asks for a card first | The card requirement text |
| money-back guarantee | A refund promise | The guarantee text |
| countdown/urgency | A deadline or scarcity claim | The timer or "ends soon" text |
| startup or education discount | A discount for a segment | The offer text |
| sales-only purchase | A tier shows a price but can only be bought through sales | The price and the "Contact sales" CTA on the same tier |
| seat types | Different prices for different kinds of user (editor, developer, viewer) | The seat names and their prices |
| free collaborators | Viewers or commenters are free on paid plans, or the free tier allows unlimited members | The allowance text |
| AI credits bundled + top-up | AI use is included up to a limit with paid top-ups, priced separately from seats | The credit allowance or the add-on text |

## Onboarding

| Pattern | Definition | Evidence that counts |
|---|---|---|
| social sign-in first | Google/Apple/SSO buttons above the email field | Button order |
| email-first | Email is asked before anything else, password later or never | The first field |
| magic link | Sign-in by an emailed link, no password | "We'll email you a link" |
| progressive profiling | Questions spread across steps, each skippable or short | A step with 1–2 questions |
| personalization quiz | "What will you use X for?" questions that tailor setup | The question and options |
| value-before-signup | The product can be used before creating an account | A working screen with no account |
| empty-state seeding | The new account starts with sample data or templates | The sample content |
| checklist/progress meter | A setup checklist or % complete | The checklist text |
| product tour overlay | Tooltips or coach marks walk through the UI | The tooltip copy |
| invite-teammates gate | A step asks for teammates' emails before continuing | The step's copy and whether "Skip" exists |
| paywall-after-value | The upgrade prompt appears after the user has done something useful | The prompt and what triggered it |

## Friction counts (per step)
- **fields**: inputs the user must fill to continue (optional fields counted separately)
- **decisions**: choices the user must make (plan, role, team size…)
- **clicks_to_next**: clicks from arriving on the step to reaching the next one
