# Customer sentiment

**Serves KITs like:** what customers hate about the leader, why they switch, what they'd pay for. Opportunities start here.

## Capture
1. **Sources the user is allowed to use** (see the table in `../evidence.md`). Apple's public feed: `scripts/reviews.py apple <app_id> <capture_dir>`. G2, Capterra, Reddit, Trustpilot: the user exports or copies, then `reviews.py import <file> <capture_dir> --source g2`. The user's own win/loss notes, churn reasons, and sales and support transcripts: `import ... --source winloss`, on a step with `"kind": "internal"`.
2. Add `reviews.md` as a step with `"kind": "reviews"` (or `"internal"`) and its sha256.
3. **Sample.** A random sample gives prevalence. A sample stratified by star band (e.g. 40 per band) gives enough complaints to code but not prevalence: report counts.
4. **Codebook** from a pilot of ~30 reviews you then leave out of the sample (`../codebook-template.md`). Include JTBD switching forces: push (what's wrong now), pull (what attracted them), anxiety (what made switching scary), habit (why they stay).
5. **Two independent coding passes**: separate agents, or people, who never see each other's output. Use a different model family for the second pass. Each writes `{review_id: [codes]}`.
6. `scripts/agreement.py coding_A.json coding_B.json --codebook codebook.md`: κ per theme. Drop or recode anything below 0.6.

## Claims
`theme` claims: `theme`, `k` (k_both), `n`, `kappa`, `date_range`, `sources`, `codebook`, `sampling`, 1+ verbatim `quotes` (each `{step, evidence}`), `source_type: "review"` (or `"internal"`), reliability typically `C2` or `C3`. Write the `claim` as counts, or as a percentage **with** its 95% interval, exactly as `agreement.py` prints it. The verifier recomputes both.

| Pattern | Definition | Evidence that counts |
|---|---|---|
| switching push | Reviewers leave because of a specific failure | The review quote naming it |
| switching pull | Reviewers came for a specific capability | The review quote |
| habit lock-in | Reviewers stay despite problems because of invested data or time | The quote |
| switching anxiety | Reviewers fear migration, data loss or retraining | The quote |

Monitor mode reports a theme as shifted only when the old and new 95% intervals don't overlap. Smaller moves are noise.
