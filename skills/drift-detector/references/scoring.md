# Why this formula

- **Counts, not judgments.** Every input is something the Plugin API reports (`boundVariables`, `detachedInfo`, `overrides`). Two runs on an unchanged file give identical output; the eval checks this.
- **Token coverage weighs most (0.5)** because it is the broadest signal: every colour, gap and radius is an opportunity to drift.
- **Component integrity (0.3):** detaching is the most expensive drift to undo. The layer stops receiving library updates.
- **Override hygiene (0.2):** raw overrides on instances (e.g. a button with a hand-picked fill) are a common source of "almost on-system" screens.
- **Code parity (0.2, optional):** only scored when Code Connect exists, so teams without it aren't penalised for tooling they can't have.
- **Instance scoping:** inherited values are the component's responsibility. Counting them against every screen would multiply one library bug by every usage.

The weights are a product decision. Change them per team; record the weights in the report so scores stay comparable over time.

## Worked example (eval fixture, `Sign up`)
coverage 26/34 = 0.7647, integrity 4/5 = 0.8, hygiene 3/4 = 0.75
score = 100 × (0.5·0.7647 + 0.3·0.8 + 0.2·0.75) / 1.0 = 77.2 → **77**
Bind the form's `itemSpacing` 13 → `space/12`: coverage 27/34 → 78.7 → **79**.
