---
name: edge-state-generator
description: From a happy-path Figma screen, generates the states designers usually skip (empty, loading/skeleton, error, offline, permission-denied, long-content/overflow) as real frames built only from the file's design-system components and variables, next to the original. Use when someone asks for edge cases, empty states, error states, loading states, "what about when there's no data", or a state matrix for a Figma frame. Needs the Figma MCP server.
---

# Edge-State Generator  ·  status: DRAFT (not yet eval-verified)

> v1 drafts the procedure. It hasn't been scored against the fixture yet. See "Verification plan" before relying on it.

## Inputs
- Figma URL of the happy-path frame.
- Optional: which states (default all six), product copy voice notes.

## Procedure
1. **Session + inventory.** `create_session`. Read the frame (`get_metadata`, `get_screenshot`). Run `search_design_system` for the components each state needs: `empty state`, `skeleton`, `spinner`, `banner`/`alert`, `toast`, `illustration`/`icon`, `button`. Record component keys. **If a needed component doesn't exist, stop and tell the user which ones are missing.** Do not draw bespoke rectangles in their place.
2. **Classify regions.** Mark each child of the frame as *chrome* (nav, headers: stays), *content* (lists, cards, data: changes per state) or *actions* (CTAs: may disable).
3. **Generate each state** as a duplicate of the frame (`frame.clone()`), placed to the right in a row, named `<frame> / <state>`:
   | State | Content region becomes | Actions |
   |---|---|---|
   | Empty | Empty-state component: what's missing, why, one primary action to fill it | Primary = the fill action |
   | Loading | Skeleton instances matching content layout (same count/sizes as happy path), no spinner-only screens | Disabled |
   | Error | Inline error/banner component: what failed, in plain language, plus Retry | Retry primary |
   | Offline | Banner "You're offline" + cached content kept visible where it exists | Actions needing network disabled, with reason |
   | Permission denied | Explanation of which permission, why it's needed, how to grant it (Settings deep link) | "Open Settings" primary |
   | Long content | Same layout with 3× item count, 2.5× string lengths (names, titles), max-length numbers; check truncation/wrapping | unchanged |
   Copy rules: say what happened and what to do next. No codes, no blame, no "Oops".
4. **Bind everything.** New fills, gaps and radii use variables; new elements are instances. No `detachInstance()`.
5. **Self-check with drift-detector.** Run `../drift-detector/scripts/figma-audit.js` on every generated frame. Pass = `detached: 0` and no new `hardcoded-*` findings beyond those already present in the source frame. Fix and re-run until it passes.
6. **Self-check with design-critique (audit only).** No new contrast or target failures introduced.
7. Screenshot the row, report frame ids, the components used, and any missing components.

## Verification plan (to promote from DRAFT)
- Fixture: add a list screen ("Orders") to the eval fixture plus `EmptyState`, `Skeleton`, `Banner` components.
- Pass criteria: 6/6 states generated; 0 detached; 0 new unbound values (drift audit diff); 0 new contrast/target failures; long-content state shows no clipped text (screenshot review by a second designer).
