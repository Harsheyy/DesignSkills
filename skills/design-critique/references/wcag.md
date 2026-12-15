# WCAG 2.2 AA criteria this skill checks

Normative source: W3C, Web Content Accessibility Guidelines (WCAG) 2.2, Recommendation, 12 Dec 2024. The thresholds below are quoted from the success criteria.

| SC | Name | How it's checked | Threshold |
|---|---|---|---|
| 1.4.3 | Contrast (Minimum) | **Script.** Relative luminance; fg composited over ancestor fills (opacity, translucent layers) and quantized to 8-bit | 4.5:1 normal text; 3:1 large text (≥24px, or ≥18.66px and bold ≥700) |
| 1.4.11 | Non-text Contrast | **Script** for input borders (`fieldBordersUnder3`); judgment for icon-only buttons and focus rings | 3:1 |
| 1.4.1 | Use of Color | Judgment: state (error, selected, required) conveyed only by colour. Script gives `fields[].strokeColors` | Must have a non-colour cue (text, icon, pattern) |
| 2.5.8 | Target Size (Minimum) | **Script.** Bounding box of interactive layers (name/component matches button, close, link, etc., or has prototype reactions) | ≥24×24 CSS px (spacing exception: judge from screenshot) |
| 3.3.2 | Labels or Instructions | **Script** flags fields with no visible label text; judgment confirms | Visible label for each input |
| 1.3.1 | Info and Relationships | Judgment: placeholder-as-label, error text not associated with its field | n/a |
| 3.3.1 | Error Identification | Judgment: error identified in text | n/a |

**Advisory (not AA failures):** targets 24–43px (Apple HIG 44pt / Material 48dp; WCAG 2.5.5 AAA) are severity 1 and go in the summary only, never pinned. Text <12px is a readability finding at severity 2 (not a WCAG failure; say so).

**Not assessable from static frames. Say so, don't guess:** 2.4.3 Focus Order, 2.4.7 Focus Visible (unless a focus state is drawn), 4.1.2 Name/Role/Value, 1.4.10 Reflow, 1.4.12 Text Spacing, 2.3 motion criteria.

**Images:** when a text node sits over an image fill, the script returns `contrastUnverifiable`. Inspect the screenshot at the text's position and state "visually checked; worst region ≈ X" or "can't verify".
