# Design system health: Sign up

**Score: 77 / 100 (drifting)** · audited 2026-12-15 · figma-audit 1.2.0 · tokens from local variables (collection "Tokens", 16 variables; no library variables bound, so no search_design_system lookup)

Frame: [Sign up (3:3)](https://www.figma.com/design/PFiUH0WsQFCFWZsLKFqkDw?node-id=3-3) · weights: default (0.5 / 0.3 / 0.2; code parity excluded)

| Metric | Value | Raw counts | Weight |
|---|---|---|---|
| Token coverage | 76.5% | 26 / 34 values bound | 0.5 |
| Component integrity | 80.0% | 1 detached of 5 | 0.3 |
| Override hygiene | 75.0% | 1 of 4 instances with raw overrides | 0.2 |
| Code parity | not configured | – / – | 0.2 (excluded) |

score = round(100 × (0.5·0.7647 + 0.3·0.8 + 0.2·0.75) / 1.0) = round(77.24) = **77**

## Fix list

### Rebind (value already matches a token)
| Layer | Field | Value | Token |
|---|---|---|---|
| none | | | |

### Snap (within tolerance of a token)
| Layer | Field | Value | Nearest token | Δ |
|---|---|---|---|---|
| [Sign up / Form (3:11)](https://www.figma.com/design/PFiUH0WsQFCFWZsLKFqkDw?node-id=3-11) | itemSpacing | 13 | space/12 (12) | 1 |
| [Sign up / Promo (3:9)](https://www.figma.com/design/PFiUH0WsQFCFWZsLKFqkDw?node-id=3-9) | fills | #F5F6F8 | color/bg/canvas (#F6F7F9) | 1.7 |
| [Sign up / Promo (3:9)](https://www.figma.com/design/PFiUH0WsQFCFWZsLKFqkDw?node-id=3-9) | topLeftRadius (all 4 corners are 6, reported once) | 6 | radius/sm (4) | 2 |

Note: radius 6 is exactly between radius/sm (4) and radius/md (8); the script names radius/sm only because it comes first. Pick one deliberately.

### Decide (no close token: new token or wrong token?)
| Layer | Field | Value | Nearest token | Δ |
|---|---|---|---|---|
| [Sign up / Button (3:21)](https://www.figma.com/design/PFiUH0WsQFCFWZsLKFqkDw?node-id=3-21) (instance, raw fill override) | fills | #60A5FA | color/brand/primary (#2563EB) | 89.8 |
| [Sign up / Join 2 million shoppers saving every week (3:8)](https://www.figma.com/design/PFiUH0WsQFCFWZsLKFqkDw?node-id=3-8) | fills (text) | #9CA3AF | color/border/default (#D1D5DB) | 85.1 |

Note: the nearest token for 3:8 is a stroke-scoped token; the text-scoped candidates are color/text/secondary (#4B5563) and color/text/primary (#111827). The 3:21 override also fails contrast with its white label (2.54:1).

### Detached instances
| Layer | Detached from |
|---|---|
| [Sign up / Button (3:27)](https://www.figma.com/design/PFiUH0WsQFCFWZsLKFqkDw?node-id=3-27) | Button (local component 1:19) |

### Code mismatches
| Component | Figma-only props | Code-only props | Notes |
|---|---|---|---|
| – | – | – | Code Connect: not configured (get_code_connect_map returned {} for Button 1:19 and TextField 1:21). No repo supplied. |

## Not checked
Typography binding, gradients/images, components inside instances that aren't overridden (component-level debt).
