# Contributing

Thanks for helping. A good design skill turns a designer's judgment into rules a model can follow, and hands anything measurable to a script so the model never guesses a number.

## Layout
```
<division>/<skill-name>/
  SKILL.md          # frontmatter (name, description) + the procedure
  references/       # rules, tables, templates the procedure points to
  scripts/          # deterministic helpers (Figma Plugin API JS, Python)
```
Divisions are listed in [`divisions.json`](divisions.json). To add one: create the directory, add an entry, run `scripts/check-divisions.sh`.

## Writing a skill
- **`name`** must equal the folder name. **`description`** says what it does *and* when to use it ("Use when someone asks …"), in under 1024 characters. It's what makes the skill trigger.
- **Measure, don't eyeball.** If a value can be computed (contrast, sizes, bindings), compute it in `scripts/` and tell the model to quote it.
- **Every finding points at something real:** a node id, a quote with its source, a screenshot.
- **Ask before writing to shared files.** Skills that post comments or edit a Figma file show the plan and wait for approval unless the user said not to.
- **Say what it can't check.** A "couldn't verify" line beats a confident guess.

## Shared audit script
`figma-audit.js` is used by `design-critique`, `drift-detector` and `edge-state-generator`. Edit one copy, copy it over the others, and bump `AUDIT_VERSION`. The lint fails if the copies differ.

## Before opening a PR
```bash
scripts/lint-skills.sh
scripts/check-divisions.sh
scripts/install.sh --dest /tmp/skills-test   # smoke-test the install
```
Try the skill on a Figma file you can share. Please don't link private or client files in issues or PRs.
