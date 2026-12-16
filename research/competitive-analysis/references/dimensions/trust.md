# Trust & compliance

**Serves KITs like:** which tier does a regulated buyer need; who charges an SSO tax; who can sign a BAA.
In healthcare and medical-device markets this often decides the deal before features do.

## Capture
- Security page, trust centre (often a separate domain), compliance/HIPAA pages, the subprocessor list, and the pricing grid rows for SSO, SCIM, audit log and data residency.
- Gated documents (a SOC 2 report behind an NDA form): record that they exist and where, as `not_captured` with the reason. Don't submit the form.

## Claims
- `feature` claims with `tier` for: SSO (SAML), SCIM, audit log, data residency, BAA, custom data retention, encryption-key management.
- `trust` claims for certifications as stated ("SOC 2 Type II", "ISO 27001", "HITRUST"), verbatim. A logo is screenshot evidence, which is weaker. Say Type I or Type II only if the page does.
- `absence` for terms a regulated buyer searches for but the page never uses (HIPAA, BAA, PHI, 21 CFR Part 11, ISO 13485, IEC 62304), with pages_checked.

| Pattern | Definition | Evidence that counts |
|---|---|---|
| SSO tax | SSO only on the top or enterprise tier | The grid row or "available on Enterprise" text |
| SSO included | SSO on a self-serve paid tier | The grid row |
| BAA on request | A BAA is offered, usually on one tier | The BAA sentence with its tier |
| trust centre | A dedicated trust portal with documents on request | The URL and its page title |
| compliance badge wall | Certification logos near the top of the page | Screenshot location or alt text |
| AI data-use pledge | A statement that customer data won't train models | The sentence |

Regulatory status (FDA clearance, CE marking) is a claim about the product's legal standing. Quote the vendor, then corroborate against the regulator's public database (e.g. FDA 510(k)) and cite that as `third_party`.
