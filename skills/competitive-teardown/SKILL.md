---
name: competitive-teardown
description: Captures competitors' onboarding and pricing flows step by step with dated screenshots, annotates the UX and pricing patterns each step uses, and (optionally on a weekly schedule) reports what changed since the last capture. Use when someone asks for a competitive teardown, competitor onboarding or pricing analysis, pattern library from competitors, or to monitor competitor flows over time.
---

# Competitive Teardown  ·  status: DRAFT (not yet eval-verified)

## Before running: the user decides
- **Which competitors and which flows.** Never pick them yourself.
- **Whether automated capture is acceptable** for each site: check its Terms of Service and robots.txt and tell the user what they say. Don't create accounts with fake identities, bypass paywalls or CAPTCHAs, or scrape behind logins without the user's own test account.
- **Whether to schedule** a weekly re-run (cloud schedule via the `schedule` skill) or run on demand.

## Procedure
1. **Capture.** Public pages (pricing, marketing): Firecrawl `firecrawl_scrape` with `formats: ["screenshot","markdown"]`, `screenshotOptions.fullPage: true`. Multi-step flows (signup, onboarding): Claude in Chrome, one screenshot per step, recording the URL, the step number and the action taken. Store under `teardowns/<competitor>/<YYYY-MM-DD>/<step>-<slug>.png` + `capture.json`.
2. **Annotate.** For each step: the pattern used (from `references/patterns.md`: e.g. progressive profiling, social proof, anchored pricing, decoy tier, annual-default toggle, credit-card-upfront trial), the evidence (the exact on-page text or element), and the friction count (fields, decisions, clicks).
3. **Board (optional).** Place screenshots in a Figma/FigJam row per competitor with annotation stickies under each step.
4. **Diff (monitor mode).** Compare with the previous dated capture: text diff on the markdown (prices, plan names, features), step count, and a perceptual image diff per step. Report only changes, each with before/after evidence.

## Open experiment (not yet run)
Firecrawl vs Chrome automation for flows behind a signup: run both on one user-approved competitor; compare steps captured, failures and time.

## Verification plan
- Pass: every annotation cites on-page evidence; re-running on an unchanged site yields an empty diff; a planted change (local test page) is detected.
