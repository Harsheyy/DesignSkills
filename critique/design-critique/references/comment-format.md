# Comment format

Default tone: **direct senior designer.** What, why, fix. No hedging, no praise sandwich, no "consider maybe". Under 60 words before the fingerprint.

```
S<sev> · <rule>[ + <secondary rule>]
<What's wrong, with the measured number.>
Fix: <concrete change, naming the token/component.>
dc:<rule-id>:<nodeId>
```

`rule-id` values: `1.4.3`, `1.4.1`, `1.4.11`, `2.5.8`, `3.3.2`, `H1`…`H10`, `hier`, `text-size`.

**Merging:** when several findings land on the same node, post one comment. The header lists all rules, highest severity first. The fingerprint uses the **highest-severity rule** (ties: the script-measured one). Severity = the highest of the merged findings.

**The fingerprint line makes re-runs idempotent.** Never omit it, never change its format, one per comment.

## Examples (from an unrelated checkout screen, for illustration only)

```
S4 · WCAG 1.4.3 Contrast + H1
"Pay £42.00" label is #FFFFFF on #F59E0B = 2.15:1 (needs 4.5:1). The only action on the page reads as disabled.
Fix: switch the fill to color/action/primary (#B45309, 5.0:1) or use dark text.
dc:1.4.3:88:120
```

```
S3 · H5 Error prevention
"Remove saved card" sits inline with "Use this card", same style, 8px apart. A mis-tap deletes payment details.
Fix: move removal into a card overflow menu with a confirm step.
dc:H5:88:131
```

```
S2 · Hierarchy
Order total (14/400) is quieter than the shipping note above it (16/600). The number people check most is the hardest to find.
Fix: total to the heading/sm style; shipping note to body/sm, text/secondary.
dc:hier:88:140
```

## Summary comment (anchored to the frame, always exactly one)

Issues found:
```
design-critique · <date>
<n> findings in <k> comments (findings merged per node): S4 ×a, S3 ×b, S2 ×c (counts are **comments**, by each comment's severity). Pinned <k> (cap <cap>).
Not pinned: <items beyond the cap, and all severity-1 advisories>.
Couldn't verify from a static frame: <list>.
dc:summary:<frameId>
```

No pinnable issues (clean frame):
```
design-critique · <date>
No issues at severity ≥2. Checked: contrast (n text layers), targets, labels, text size, hierarchy, tokens.
Advisories: <list or "none">.
Couldn't verify from a static frame: <list>.
dc:summary:<frameId>
```

On re-run, if a `dc:summary:<frameId>` thread is open, reply to it with the new summary instead of posting another.
