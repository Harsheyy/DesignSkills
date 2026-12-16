# Evidence rules

Every finding in the report is a **claim** in some competitor's `capture.json`, and every claim is checked by `scripts/verify_evidence.py`. The full schema is in that script's docstring. This page explains the choices behind it.

## Claim kinds

| kind | what it records | evidence it needs |
|---|---|---|
| `plan` | a price as shown | quote containing the price, naming the plan or unique on the page |
| `pattern` | a UX/pricing/messaging pattern from a vocabulary table | quote (or screenshot, for visual-only patterns) |
| `headline`, `proof_point` | messaging: hero, tagline, logo wall, stats | quote (headline may use a screenshot) |
| `feature` | `status` yes / partial / no / unknown, with `tier` | quote that **names the feature**; unknown needs `pages_checked` |
| `absence` | "they never say X" | `terms` + `pages_checked`; the verifier confirms the terms really are absent |
| `trust`, `integration`, `fact`, `design` | anything else quotable | quote |
| `changelog`, `hiring`, `funding` | dated events | quote + `date` |
| `theme` | a pattern in customer reviews | counts, κ, sample metadata, verbatim review quotes |
| `interpretation` | your judgment | `basis`: the claim ids it rests on. Always labelled as judgment in the report |

## "No" is a claim, not a gap

Not finding a feature proves nothing: it may be on a page you didn't capture, under another name, or behind a login. So:

- **no** needs an explicit statement that names the feature: `"SSO available on Enterprise only"` (no below Enterprise), `"Single sign-on is not available on any plan"`.
- Otherwise the status is **unknown**, with `pages_checked`. The verifier fails an unknown if the feature or one of its `aliases` appears on a checked page. Give realistic aliases (SSO: SAML, single sign-on).
- For "nobody's messaging addresses X", use an `absence` claim: the terms you searched for and the pages you searched. The verifier re-runs the search.

## Source type and reliability

Keep a competitor's word about itself apart from a customer's word about it. Each step has a `source_type` (pages default to `first_party`, review steps to `review`), and each claim must match its step's.

| source_type | examples | what it's good for |
|---|---|---|
| `first_party` | pricing, docs, security page, changelog, the archived versions of these | what they **offer and say**: strong on prices and stated policy, weak on quality |
| `third_party` | analyst notes, press, partner directories, job boards | outside corroboration, momentum |
| `review` | app store reviews, user-exported G2/Capterra/Reddit | what customers **experience**. Quotes are verbatim, but each reviewer is one voice |
| `internal` | the user's win/loss notes, churn reasons, sales and support transcripts | why deals are actually won and lost: the strongest evidence for opportunities |

Grade every claim with an **Admiralty code**: source reliability (A–F) followed by information credibility (1–6).

| | Source reliability | | Information credibility |
|---|---|---|---|
| A | Completely reliable (the vendor's own current price page) | 1 | Confirmed by other independent sources |
| B | Usually reliable (vendor docs, security page) | 2 | Probably true (consistent with other claims) |
| C | Fairly reliable (individual customer reviews) | 3 | Possibly true (plausible, unconfirmed) |
| D | Not usually reliable (anonymous forum posts) | 4 | Doubtful |
| E | Unreliable | 5 | Improbable |
| F | Reliability can't be judged | 6 | Truth can't be judged |

A vendor's price on its own page is usually `A1`. A marketing claim about speed or quality is `B3` until reviews or tests corroborate it. A single review is `C3`, and a theme across 30 reviews with κ ≥ 0.6 is `C2`.

## Review themes: when a number means something

Themes are coded, not eyeballed:

1. **Codebook.** Draft one from a pilot of ~30 reviews (see `codebook-template.md`). Each theme gets "apply when" and "don't apply when" rules.
2. **Two independent coding passes** on the same sample. Neither coder sees the other's output. Use a **different model family or a person** for the second pass. Measured on 120 Notion App Store reviews: two passes by the same model agreed at mean κ 0.88, while a cross-model pass agreed at 0.84, and one theme fell from 1.00 to 0.76. Same-model agreement flatters the codebook.
3. `scripts/agreement.py` computes Cohen's κ per theme. A theme below **0.6** is dropped or recoded after its rule is sharpened. Report `k_both`, the reviews both coders tagged: it's the conservative count.
4. **Percentages need an interval.** The verifier computes the 95% Wilson interval from `k` and `n`. At n = 20 a 50% theme is ±20 points; it takes n ≈ 100 to reach ±10. If the interval is wider than ±10 points, the claim is `anecdotal: true` and gives counts ("3 of 14"), not a percentage.
5. **Stratified samples** (e.g. 40 reviews per star band, used to get enough complaints to code) don't give prevalence. Report counts, or reweight to the population and set `weighted: true`.
6. Record `n`, `date_range`, `sources`, `codebook`, `sampling`. A theme is only as current as its newest review.

## Where reviews may come from

Checked 2026-12-16. Re-check if a site's policy may have changed.

| Source | Automated collection? | How |
|---|---|---|
| Apple App Store | Yes: official public review feed | `scripts/reviews.py apple <app_id> <dir>` (up to 500 most recent) |
| G2 | **No**: terms forbid extracting content "whether or not publicly accessible"; product pages return 403; AI crawlers disallowed | the user exports or copies reviews, then `reviews.py import` |
| Capterra | Unconfirmed: the terms page refused automated access | ask the user to export |
| Trustpilot | **No**: robots `Disallow: /`; terms forbid scraping | user export |
| Reddit | **No** scraping: robots `Disallow: /` | user export, or the Reddit Data API under its own terms if the user has access |
| TrustRadius | **No**: robots.txt itself returns 403 | user export |
| The user's own data | Yes | `reviews.py import ... --source winloss` with `kind: "internal"` on the step |

If a site blocks access, stop there and record the reason in `not_captured`. Don't use stealth proxies, rotate identities, or solve challenges.
