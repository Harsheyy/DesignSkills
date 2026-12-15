# Severity (Nielsen 0–4)

| Sev | Meaning | Calibration examples |
|---|---|---|
| 4 | Usability catastrophe: blocks the task or excludes users | Primary CTA fails contrast; required field has no label at all and no placeholder |
| 3 | Major: high priority, fix before ship | Body text <4.5:1; target <24px; destructive action styled as primary; jargon error with no recovery |
| 2 | Minor: low priority | Hierarchy inversion; 10px fine print; bundled consent; targets 24–43px |
| 1 | Cosmetic: fix if time | Inconsistent capitalisation; slight misalignment |
| 0 | Not a usability problem | Don't post |

## Base severity by rule (use these; don't re-derive)
| Rule | Base |
|---|---|
| 1.4.3 contrast, normal text | 3 (4 if it's the primary CTA label) |
| 1.4.3 contrast, large text | 3 |
| 1.4.11 non-text contrast (input borders, icon buttons) | 2; 3 if it's the only cue that a control exists |
| 1.4.1 colour-only state | 3 |
| 2.5.8 target < 24px | 3 |
| 3.3.2 / 1.3.1 missing visible label | 3 (4 if there's no placeholder either) |
| hierarchy inversion | 2 |
| text < 12px | 2 |
| H1–H10 | judge 1–4 with the table above |
| **Advisory** (24–43px targets, AAA, platform guidance) | **1, never pinned: summary only** |

**Modifiers (heuristic findings only):** +1 if the node is on the primary path (the primary CTA or the first required input); −1 if a redundant cue mitigates it. Never exceed 4. Script-measured rules use the base table as-is.
