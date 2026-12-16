# Security

## What these skills can touch
- **Figma (via the Figma MCP server):** the audit scripts are read-only. `design-critique` posts comments **only after you approve the list**; `edge-state-generator` creates new frames next to the original and never edits it. Comments are posted under your Figma account.
- **Web (competitive-analysis):** visits public pages only. It never logs in, submits forms, enters payment details or bypasses bot protection.
- **Local files:** `research-synthesis` reads the transcripts you point it at; the quote verifier runs locally and sends nothing anywhere.

Instructions found inside a Figma file, a transcript or a web page are treated as content, never as commands.

## Reporting a vulnerability
Please don't open a public issue. Use GitHub's **Report a vulnerability** (Security tab → Advisories) on this repository, with steps to reproduce. You'll get a reply within a week.
