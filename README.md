# 🎨 DesignSkills: Claude Skills for Product Designers

> Design judgment, written down as rules a model can follow and checks a script can measure.

Five Claude skills for the parts of design work that are repetitive, easy to skip, or easy to fake: critique, design-system hygiene, edge states, research synthesis and competitive analysis. They work on real Figma files through the Figma MCP server and measure what can be measured (contrast, target sizes, token bindings) instead of eyeballing it.

---

## 🚀 What Is This?

Each skill is a folder Claude Code loads when your request matches it:

- **🎯 Specialized:** one job each, with a written procedure, not a generic "be a designer" prompt.
- **📏 Measured:** a shared Figma audit script computes WCAG contrast, target sizes and variable bindings from the node tree, so findings quote numbers, not impressions.
- **📍 Traceable:** every finding points at something real: a layer, a verbatim quote, a dated screenshot.
- **🙋 Asks first:** nothing is posted to or changed in your files until you approve it.

---

## ⚡ Quick Start

### Option 1: Install with the script (recommended)

```bash
git clone https://github.com/Harsheyy/DesignSkills
cd DesignSkills
scripts/install.sh                          # all skills → ~/.claude/skills
scripts/install.sh --division critique      # or one division
scripts/install.sh --skill drift-detector   # or one skill
scripts/install.sh --dest .claude/skills    # or into a project
```

Add `--link` to symlink instead of copy, so a `git pull` updates your installed skills.

### Option 2: Copy a folder by hand

```bash
cp -r DesignSkills/critique/design-critique ~/.claude/skills/
```

### Then connect Figma and ask

The Figma skills need the [Figma MCP server](https://help.figma.com/hc/en-us/articles/32132100833559). Then:

> "Critique this frame: `<figma link>`"
> "Run a drift audit on `<figma link>`"
> "Generate the edge states for this screen"

---

## 🎨 The Roster

### 🔍 Critique Division

| Skill | Specialty | When to Use |
|---|---|---|
| 🧐 [Design Critique](critique/design-critique/SKILL.md) | WCAG 2.2 AA, Nielsen's 10 heuristics and visual hierarchy, with measured contrast and target sizes; pins severity-ranked comments on the exact layers | A screen needs review before handoff, an accessibility check, or "what's wrong with this design?" |

### 🧱 Design Systems Division

| Skill | Specialty | When to Use |
|---|---|---|
| 📐 [Drift Detector](design-systems/drift-detector/SKILL.md) | Detached instances, unbound colours/spacing/radii, raw instance overrides, Code Connect mismatches; a reproducible health score and a reset / rebind / snap / decide fix list | Design-system audits, token-coverage checks, "are we using our components?" |
| 🧩 [Edge-State Generator](design-systems/edge-state-generator/SKILL.md) | Builds empty, loading, error, offline, permission-denied and long-content frames from your own components, never fakes a missing one, then checks each for unbound values, clipped or colliding text and contrast | A happy-path screen is done and the other states aren't |

### 🧪 Research Division

| Skill | Specialty | When to Use |
|---|---|---|
| 🗂️ [Research Synthesis](research/research-synthesis/SKILL.md) | Interview transcripts → FigJam affinity map; every quote verified verbatim against its transcript, findings vs. signals counted by script, and the finished board read back and checked against the synthesis | After a round of user interviews |
| 🔭 [Competitive Analysis](research/competitive-analysis/SKILL.md) | Decision-grade competitive analysis scoped to your questions, with your product as the baseline row: ten dimensions (pricing to sentiment and momentum) captured live and from the Internet Archive, every claim quoted and script-checked (a "no" needs a quote, review themes need two-coder agreement and honest intervals), then scorecards, strategy canvas, opportunities that cite both the complaint and each rival's gap, dated predictions, a backtested change monitor, and a generated, self-verifying HTML report for leadership ([sample](examples/sample-competitive-analysis.html)) | Competitive analysis, feature and pricing comparison, positioning, what users say about a competitor, monitoring competitors |

---

## 🔧 How It Works

Design Critique, Drift Detector and Edge-State Generator share one read-only Plugin API script, `figma-audit.js`, which walks the node tree, not a screenshot:

- **Contrast:** composites each text layer over every layer painted beneath it (parents *and* sibling panels), including translucency, gradients (worst case) and overlays, quantizes to 8-bit, and applies WCAG's relative-luminance formula and large-text thresholds. Disabled controls are exempt; text dimmed behind a modal scrim isn't graded.
- **Targets, labels, text size, hierarchy:** from bounding boxes, layer visibility and font metrics. Nav bars and button labels are never mistaken for the page heading.
- **Drift:** from `boundVariables`, `detachedInfo` and `instance.overrides`. Values inherited from a component count against the component, not every screen that uses it.
- **Big files:** output is capped at 60 KB with exact counts, and every list cut is reported.

The model does what a script can't (heuristics, copy, severity), and every judgment must point at a layer. Comments carry a fingerprint, so a re-run posts only new issues and resolves the threads you fixed.

### Known limits
- Static frames only: focus order, screen-reader names, reflow and motion are reported as "not assessable".
- Text over **photos** can't be measured from layers; the skill checks the screenshot and labels any ratio as an estimate.
- Interactive layers are found by name (`button`, `close`, `link`…) or prototype reactions; unnamed hit areas can be missed.
- Backgrounds are sampled at the text's centre; vector shapes behind text aren't treated as backgrounds.
- Code Connect needs a Figma Organization/Enterprise plan; without it the code-parity metric is left out of the score, not scored as 0.
- Typography binding isn't scored yet.
- **Edge states:** text overrides inside instances can't fix a component that clips; the skill reports the component instead. Loading is skipped when there's no skeleton component.
- **Research synthesis:** the checker can't recognise a lone first name left in a quote, so a person still reads the redactions. Connector checks run only when the board read-back includes connectors.
- **Competitive analysis:** logged-out public pages, the user's own accounts, and review exports the user makes. G2, Trustpilot and Reddit forbid scraping, so their reviews come from the user. Without a browser or scrape actions, only the state a page opens in (e.g. annual billing) is captured. Evidence that only shows in a screenshot is marked as not script-checked. Pages rendered by JavaScript are often empty in the Internet Archive, and small vendors may have few snapshots. The verifier checks that quotes exist and that numbers are honest, not that the analyst's judgment is right: interpretations are labelled as such.

---

## 📚 Examples

Workflows that chain skills together, in [`examples/`](examples/README.md):

- [Pre-handoff review](examples/workflow-pre-handoff-review.md): critique → drift → edge states
- [Design-system health check](examples/workflow-design-system-audit.md): score every page, fix patterns not instances
- [Research to roadmap](examples/workflow-research-to-roadmap.md): interviews → competitive analysis → critique

---

## 🗂️ Repository Layout

```
critique/            design-critique/
design-systems/      drift-detector/  edge-state-generator/
research/            research-synthesis/  competitive-analysis/
examples/            multi-skill workflows
scripts/             install.sh, lint-skills.sh, check-divisions.sh
divisions.json       the division list (CI checks it against the folders)
```

Each skill folder is `SKILL.md` + optional `references/` and `scripts/`.

---

## 🤝 Contributing

New skills and fixes are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). Found a security issue? See [SECURITY.md](SECURITY.md).

## 📄 License

MIT. See [LICENSE](LICENSE).
