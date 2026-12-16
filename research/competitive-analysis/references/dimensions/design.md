# Design language

**Serves KITs like:** do we look like a peer, a budget option or a premium option; whose conventions are buyers used to.

## Capture
- Firecrawl `firecrawl_scrape` with `formats: ["branding", "screenshot"]` on the homepage and one product page. Or the `claude_ai_Firecrawl:design` skill for a fuller extraction.
- Screenshots of 2–3 product screens from the core-task capture.

## Claims
- `design` claims: typefaces, primary colours, density, corner radius, illustration style. Quote the branding output where it names values (it's saved as the step's text). Otherwise use `evidence_type: "screenshot"` with a description of what and where.
- Keep this descriptive. "Feels premium" is an `interpretation`, with `basis`.

| Pattern | Definition | Evidence that counts |
|---|---|---|
| dense data UI | Many rows and controls per screen, small type | Screenshot plus row height or font size |
| airy marketing UI | Large type, lots of whitespace, few elements per screen | Screenshot |
| illustration-led brand | Custom illustration carries the brand | Screenshot location |
| product-screenshot hero | The hero shows the real product UI | Screenshot |
| clinical/trust palette | Blues, whites, muted accents, certification badges near the top | Branding colours plus badge location |
