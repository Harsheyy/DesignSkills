# Momentum

**Serves KITs like:** where are they investing, what will they ship next, how fast are they moving.

## Capture
- **Changelog / release notes** (the page, or its RSS feed). Firecrawl may also offer a structured provider for the site (`alexandria_library_search`). Prefer it for typed, dated entries, and save its output as a step's text.
- **Hiring:** Firecrawl `jobs_search` for the company. Save the **full text** of postings that name technologies, regions or segments: a posting asking for "HL7/FHIR" or "EU data residency" is a roadmap signal.
- **Company data:** `people_company_enrich` for headcount, funding and HQ. Cite it as `third_party`.
- **History:** `scripts/wayback.py` on the changelog and on `/careers` to rebuild 6–12 months of cadence when there's no capture from back then.

## Claims
- `changelog`: `date` plus the verbatim entry title. Count entries per month for cadence (a `fact` claim, with `basis`).
- `hiring`: `date` plus the posting title, or a quote naming the signal. Aggregate counts by function as a `fact`, noting the source and date.
- `funding`: `date` plus a quote, `third_party`.
- `interpretation` for the direction ("investing in agents"), with `basis` on the dated entries.

| Pattern | Definition | Evidence that counts |
|---|---|---|
| shipping cadence | Regular release rhythm (weekly, monthly) | The dated entries |
| segment push | Hiring or releases aimed at a new segment or region | Posting titles or the release entry |
| platform bet | Releases concentrate on API, MCP or integrations | The dated entries |
| AI re-platforming | Several releases rebuild core flows around AI or agents | The dated entries |

**Predictions** belong in `analysis.json` (see `../synthesis.md`): a dated, falsifiable call with a `basis`, scored at the next monitor run.
