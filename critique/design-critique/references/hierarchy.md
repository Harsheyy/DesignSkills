# Visual hierarchy rules

A screen has one job. Hierarchy should make the reading order match the order of importance.

1. **One dominant heading.** The first text block in reading order above the first form field / main control is the heading candidate. If anything below it in that region is larger or heavier (`critique.hierarchy.louderBelow`), that's an inversion, severity 2 (3 if it hides the screen's purpose).
2. **One primary action per view.** Count buttons styled with the brand/primary fill. More than one at full weight is a finding (H8). If one of them is destructive, it's H5 at severity 3.
3. **Destructive is never primary-styled.** It should be visually secondary (outline, text, or the destructive variant) and separated from the main action.
4. **Grouping by proximity.** Label-to-field gap < field-to-field gap < section gap. Use the audit's spacing values; a non-scale gap (e.g. 13) is drift, not a critique finding, unless it breaks grouping.
5. **Contrast as hierarchy.** Low-contrast text is de-emphasis. If the de-emphasised text is the value proposition, or the primary CTA looks disabled, report it under H1/H8 merged with the 1.4.3 finding.
6. **Fine print.** Legal or consent copy under 12px, or consent bundled with an unrelated action, gets reported (H3).
