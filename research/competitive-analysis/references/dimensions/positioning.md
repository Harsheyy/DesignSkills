# Positioning & messaging

**Serves KITs like:** who do they think they're for, what category are they claiming, where is their story heading.

## Capture
- Homepage, pricing page hero, 1–3 key landing or solution pages, and any `/vs/` or `/compare/` pages (they name who they fear). Firecrawl `firecrawl_scrape`, `formats: ["markdown", "screenshot", "html"]`, `maxAge: 0`.
- **History:** `scripts/wayback.py list <url> --from <12 months ago> --monthly`, then `fetch` each snapshot into its own dated capture. A hero that changed three times in a year is a finding by itself.
- `sitemap.xml`: list new `/solutions/`, `/industries/`, `/vs/` paths. New pages often appear before the launch announcement.

## Claims
- `headline`: the H1 and subhead, verbatim. Also the target persona and the category claim as stated ("the AI workspace", "the EHR for…").
- `proof_point`: logo walls, customer counts, stats, awards, verbatim.
- `pattern` from the table below.
- `absence`: what they never say (terms searched, pages searched), e.g. a regulated-industry buyer's words that never appear.
- `interpretation` for the story arc across snapshots, with `basis` pointing at the dated headline claims.

| Pattern | Definition | Evidence that counts |
|---|---|---|
| outcome-led headline | The hero promises a result, not a feature list | The headline |
| feature-led headline | The hero names what the product does or has | The headline |
| category creation | Claims a new category name ("the first X for Y") | The category phrase |
| category borrowing | Positions as a better version of a known category | "The modern X", "X, but…" |
| persona call-out | Names the buyer or role in the hero or first screen | The role named |
| logo wall | Customer logos as social proof | The caption or a logo-alt list |
| proof stat | A number as proof ("10,000 teams", "saves 5 hours") | The stat, verbatim |
| vs-page | A page comparing itself to a named competitor | The page title and URL |
| replace-the-stack | Claims to replace several named tools | The list of replaced tools |
| AI-first framing | AI or agents lead the hero or tier names | The phrase |
| compliance-led | Security or compliance in the hero (HIPAA, SOC 2) | The phrase |

Monitor mode reports a hero change as **MESSAGING**. Backtested on Notion's 2025 homepage: 4 of 4 real hero changes caught, with no false hero changes.
