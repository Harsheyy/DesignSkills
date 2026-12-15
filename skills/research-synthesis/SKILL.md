---
name: research-synthesis
description: Turns user-interview transcripts into a FigJam affinity map where every insight is traceable to verbatim quotes, verified by exact string match so nothing is invented. Use when someone shares interview transcripts, research notes with quotes, or asks to synthesize interviews, build an affinity map or diagram, or find themes from user research in FigJam. Needs the Figma MCP server.
---

# Research Synthesis  ·  status: DRAFT (not yet eval-verified)

## Inputs
- Transcripts as text files with speaker labels and, ideally, timestamps (`[00:12:31] P3: ...`).
- Research questions (what the study set out to learn).
- Target FigJam board URL, or permission to create one.

## Procedure (Atomic Research model: quote → observation → insight)
1. **Extract quotes.** For each transcript, pull candidate quotes as *exact substrings* with `{participant, timestamp, file, quote}`. Never paraphrase inside a quote; use `[…]` only at the ends.
2. **Verify before anything else.** Run `scripts/verify_quotes.py transcripts/ quotes.json`. It fails if any quote is not an exact (whitespace-normalised) substring of its stated file, or if the participant/timestamp don't match the line it came from. **Any failure stops the run.** Fix the quote; don't drop the check.
3. **Observations.** Group quotes bottom-up (no pre-set categories) into observations, 1 sentence each, ≥2 quotes from ≥2 participants. Single-participant observations are kept but labelled `n=1`.
4. **Insights.** Cluster observations into insights that answer a research question. Each insight lists the observations it rests on and its participant count. If an insight can't cite ≥3 participants, label it "signal, not finding".
5. **Board.** In FigJam via `use_figma` (load `figma-use-figjam`): one section per insight; inside it, observation stickies; under each, quote stickies with `P3 · 00:12:31` attribution. Connect quote → observation → insight. Colour by participant segment if provided.
6. **Report** counts: quotes extracted/verified, observations, insights, and orphan quotes (not used).

## Verification plan
- Synthetic transcripts (no real participants) in `evals/` with 3 planted themes and 2 decoy quotes that are near-misses of real lines.
- Pass: 100% of board quotes are exact substrings (script); the 3 planted themes are recovered; decoys rejected; a second researcher blind-rates insight-to-quote support.
