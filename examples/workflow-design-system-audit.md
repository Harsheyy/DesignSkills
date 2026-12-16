# Workflow: design-system health check

**Goal:** a score per page you can track over time, and a short list of what to fix first.

## 1. Score each page
> Run a drift audit on each top-level frame on the `<page>` page of `<file link>`. One report per frame, plus one aggregate line for the page.

Record the scores and the weights used (the report includes them), so next quarter's numbers are comparable.

## 2. Find the pattern, not the instance
Sort the findings by component. If one component accounts for most raw overrides, the component is missing a variant: fix it there, not on every screen.

## 3. Check the worst screens for real damage
> Critique `<lowest-scoring frame>`.

Drift is often harmless; drift that breaks contrast or target size isn't. The critique shows which is which.

## 4. Re-score after fixes
> Re-run the drift audit on the same frames.

Same file, same score: the audit is deterministic, so any movement is your fixes.
