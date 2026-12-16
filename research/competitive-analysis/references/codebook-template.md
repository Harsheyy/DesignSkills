# Codebook template (customer reviews)

A starting point, not a fixed list. It was drafted from a 30-review pilot of a productivity app's App Store reviews and used for the agreement test in `evidence.md` (all 13 themes reached κ ≥ 0.66 across model families). Rewrite the rows for your market from your own pilot: keep the shape (code, apply when, don't apply when) and the JTBD forces (`switching`, `habit_lockin`).

Multi-label: apply EVERY theme that the review clearly states; none is fine.
Code what the text says, not what you infer. A theme applies only if a reader could point to the words.

| code | apply when the review... | don't apply when |
|---|---|---|
| crash_load | says the app crashes, won't open/launch/load, or gets stuck signing in | it's only slow (use performance) |
| performance | says it's slow, laggy, flickers, reloads, or uses too many resources | it crashes or won't open |
| feature_broken | says a specific feature/action misbehaves (editing, moving blocks, sidebar, sync, search, fonts) without crashing | only general "buggy" with nothing named -> still apply feature_broken if "buggy"/"bugs" is the complaint |
| mobile_gap | says the phone/tablet app is worse than desktop/web, or a device/OS isn't supported | it names a platform only incidentally |
| unwanted_change | complains that an update/redesign changed something that used to work or that they liked, or about update frequency | the update merely crashed it (crash_load) with no complaint about the change itself |
| ai_pushback | objects to AI features, AI prominence, or AI being forced | — |
| ai_positive | praises AI features or using it with AI tools | — |
| pricing_billing | mentions price, plans, upsell, paywalls, billing or charges | — |
| organize_value | praises it for organising life/work, keeping everything in one place, planning | generic "great app" with no reason (use none) |
| flexibility | praises customisation, flexibility, potential, building anything | — |
| habit_lockin | says they stay despite problems because of time/data invested, or that switching is hard | — |
| switching | mentions moving to/from another product, or advises others to look elsewhere | — |
| support | mentions customer support, help, tickets or getting no response | — |
