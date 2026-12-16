# Synthesis: from claims to decisions

Everything here goes in `analysis.json`, next to the `competitors/` folder. Its schema is in `scripts/verify_analysis.py`. That script checks that every cell points at a verified claim (`"<competitor>/<claim id>"`), so no chart contains a number nobody captured.

Build only what the KITs need. Depth sets the default:

| | quick | standard | full |
|---|---|---|---|
| Dimensions | pricing, onboarding | + positioning, features, trust, sentiment | all ten, plus Wayback history and monitor mode |
| Synthesis | comparison tables, patterns | + scorecard, table stakes vs differentiators, opportunities | + positioning map, strategy canvas with ERRC, Kano, predictions |

## KIT answers (always)
One answer per KIT, each citing claims. This becomes the first page of the report. A KIT you can't answer is answered "unknown, because…", with the gap listed under methods and gaps.

## Weighted scorecard
- **The user** sets the criteria and weights (they sum to 1). Each criterion names the KIT it serves.
- Score 0–5 per competitor per criterion. Every score cites the claims behind it, and its rubric (what 0, 3 and 5 mean) is written down before scoring.
- Include the baseline row. A scorecard without the user's product is a market map, not a decision aid.

## Positioning map
- **The user** picks the two axes, ideally axes buyers actually choose on (from review pull themes or win/loss notes), not the ones that flatter the user's product.
- Every point is `judgment: true` and cites the claims that justify its placement. Draw it with the judgment label visible.

## Strategy canvas and ERRC
- Factors across the bottom (from the scorecard criteria plus the features buyers mention), a 0–5 level per competitor per factor, one line per competitor including the baseline. Flat, overlapping lines show where everyone over-serves the same things.
- ERRC grid for the user's product: what to **E**liminate, **R**educe, **R**aise and **C**reate relative to the market, each item tied to a canvas factor or an opportunity.

## Table stakes vs differentiators (Kano)
Don't decide this by "everyone has it": competitors can all over-serve the same thing.

| Kano category | Signal in the evidence |
|---|---|
| must-be | Its absence drives complaints and switching; its presence draws no praise (push themes, churn reasons) |
| performance | More is praised and less is criticised (both directions appear in reviews) |
| attractive | Praised when present, rarely missed when absent (pull themes, delight quotes) |
| indifferent | Present in grids, absent from reviews and win/loss |
| reverse | Some customers actively dislike it (e.g. ai_pushback) |

Each category cites the review themes and feature claims behind it.

## Opportunities
The most valuable output, and the hardest to fake. An opportunity is:
1. a **recurring complaint**: a `theme` claim (κ ≥ 0.6) from reviews or the user's internal data, **and**
2. **checked evidence for every rival** that it's unaddressed: a `feature` with status no or unknown, or an `absence` claim showing their messaging never mentions it.

The verifier rejects an opportunity missing either side, including one where any non-baseline competitor lacks absence evidence. If the user has win/loss data, check each opportunity against it and report matches and mismatches. An opportunity no lost deal mentions is weaker.

## Predictions
3–5 dated, falsifiable calls ("Acme moves SSO to its Business tier by 2027-06-30"), each citing its basis. Monitor mode re-captures, and the analyst scores each prediction hit or miss with `outcome_claims` once its date passes. The hit rate over time is how the analysis earns (or loses) trust.

## Report structure
`scripts/render_report.py` builds the report from `analysis.json` (see SKILL.md step 5). Its order follows the Pyramid Principle: the answer first, then the support.
The report has two layers (progressive disclosure): a briefing for the decision owner, then the evidence for whoever checks it.
1. **Briefing (one screen, one printed page):** the recommendation, the decision requested, Situation/Complication/Question, what to watch next, and each KIT's answer with its confidence word and evidence flags.
2. **Competitor cards:** tier, captured_at, headline, prices, trust posture, the three most-raised review themes, latest release, and anything not captured (collapsed).
3. **Opportunities:** complaint quotes beside each rival's absence evidence.
4. **Matrices:** feature matrix grouped by dimension, with Kano categories under it; pricing; scorecard; canvas and ERRC; positioning map; headline timeline.
5. **Review themes as a summary-of-findings table:** one row per theme, sorted by the largest share; a column per competitor with share, k of n and the interval; a dot plot per row on one shared scale; coder agreement and each sample's size and date range once, in the note under the table.
6. **How this was made:** capture dates and tools, the confidence scale, how claims were checked, what couldn't be captured and why, and the labelled interpretations.

Write each section title as its takeaway, and check it against its own chart: a cold reader caught a title saying a corner of the map was open while our own product sat in it.

Label every interpretation as judgment, and every anecdotal theme as anecdotal.
