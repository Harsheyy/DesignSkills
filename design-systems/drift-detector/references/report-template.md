# Design system health: {{frame name}}

**Score: {{score}} / 100 ({{grade}})** · audited {{date}} · figma-audit {{auditVersion}} · tokens from {{local|library name}} · weights {{w_cov}}/{{w_int}}/{{w_hyg}}{{/w_code}}

| Metric | Value | Raw counts | Weight |
|---|---|---|---|
| Token coverage | {{%}} | {{bound}} / {{checkable}} values bound | 0.5 |
| Component integrity | {{%}} | {{detached}} detached of {{instances+detached}} | 0.3 |
| Override hygiene | {{%}} | {{rawInstances}} of {{instances}} instances with raw overrides | 0.2 |
| Code parity | {{% or "not configured"}} | {{mismatched}} / {{mapped}} | 0.2 |

## Fix list

### Rebind (value already matches a token)
| Layer | Field | Value | Token |
|---|---|---|---|

### Snap (within tolerance of a token)
| Layer | Field | Value | Nearest token | Δ |
|---|---|---|---|---|

### Decide (no close token: new token or wrong token?)
| Layer | Field | Value | Nearest token | Δ |
|---|---|---|---|---|

### Detached instances
| Layer | Detached from (component name + id/key) |
|---|---|

### Code mismatches
| Component | Figma-only props | Code-only props | Notes |
|---|---|---|---|

## Not checked
Typography binding, gradients/images, components inside instances that aren't overridden (component-level debt).
