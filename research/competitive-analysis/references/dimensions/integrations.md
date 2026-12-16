# Integrations & platform

**Serves KITs like:** how locked-in are their customers; can we plug into the same ecosystem.

## Capture
- The integration directory (it's often paginated: capture every page, or record the stated total), API docs, the webhooks page, an MCP server page if any, and the developer changelog.
- OpenAPI/Swagger specs if public: count endpoints by area. That's a sharper signal than marketing logos.

## Claims
- `integration`: the stated count, verbatim ("Connect to 150+ tools"), **and** the named integrations that matter to the KITs (e.g. Epic, Cerner, Athena, Stripe, Salesforce), each quoted.
- `feature` claims for API, webhooks, MCP, SDKs, and the marketplace, with `tier`.
- Counts are as of the capture date. Monitor mode reports additions.

| Pattern | Definition | Evidence that counts |
|---|---|---|
| marketplace | Third parties publish integrations in a directory | The directory title |
| native integrations only | All integrations built by the vendor | The "built by" labels |
| API on paid tiers only | API or webhooks gated by plan | The grid row |
| MCP server | The product exposes an MCP server for AI agents | The docs line |
| iPaaS reliance | Integrations mostly through Zapier, Make or similar | The integration page copy |
