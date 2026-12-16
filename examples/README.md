# Examples

Multi-step workflows that chain skills together. Each one is a sequence of plain prompts you can paste into Claude Code with the skills installed and the Figma MCP server connected.

| Workflow | Skills | When |
|---|---|---|
| [Pre-handoff review](workflow-pre-handoff-review.md) | design-critique → drift-detector → edge-state-generator | A screen is "done" and about to go to engineering |
| [Design-system health check](workflow-design-system-audit.md) | drift-detector (per page) → design-critique on the worst screens | Quarterly, or before a library release |
| [Research to roadmap](workflow-research-to-roadmap.md) | research-synthesis → competitive-analysis → design-critique | After a round of interviews |

[sample-competitive-analysis.html](sample-competitive-analysis.html) is the leadership report `competitive-analysis` renders from its test fixtures: a fictional market, marked as sample data. Open it in a browser or print it to PDF.
