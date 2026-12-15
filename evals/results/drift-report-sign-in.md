# Design system health: Sign in

**Score: 100 / 100 (healthy)** · audited 2026-12-15 · figma-audit 1.2.0 · tokens from local variables (collection "Tokens", 16 variables; no library variables bound)

Frame: [Sign in (3:30)](https://www.figma.com/design/PFiUH0WsQFCFWZsLKFqkDw?node-id=3-30) · weights: default (0.5 / 0.3 / 0.2; code parity excluded)

| Metric | Value | Raw counts | Weight |
|---|---|---|---|
| Token coverage | 100% | 10 / 10 values bound | 0.5 |
| Component integrity | 100% | 0 detached of 3 | 0.3 |
| Override hygiene | 100% | 0 of 3 instances with raw overrides | 0.2 |
| Code parity | not configured | – / – | 0.2 (excluded) |

score = round(100 × (0.5·1 + 0.3·1 + 0.2·1) / 1.0) = **100**

## Fix list

### Rebind (value already matches a token)
| Layer | Field | Value | Token |
|---|---|---|---|
| none | | | |

### Snap (within tolerance of a token)
| Layer | Field | Value | Nearest token | Δ |
|---|---|---|---|---|
| none | | | | |

### Decide (no close token: new token or wrong token?)
| Layer | Field | Value | Nearest token | Δ |
|---|---|---|---|---|
| none | | | | |

### Detached instances
| Layer | Detached from |
|---|---|
| none | |

### Code mismatches
| Component | Figma-only props | Code-only props | Notes |
|---|---|---|---|
| – | – | – | Code Connect: not configured (get_code_connect_map returned {} for Button 1:19 and TextField 1:21). No repo supplied. |

## Not checked
Typography binding, gradients/images, components inside instances that aren't overridden (component-level debt).
