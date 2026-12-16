#!/usr/bin/env bash
# Shared helpers. Divisions come from divisions.json so there is one list to maintain.
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
divisions() { python3 -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["divisions"]))' "$REPO_ROOT/divisions.json"; }
skill_dirs() { local d; for d in $(divisions); do for s in "$REPO_ROOT/$d"/*/; do [ -f "$s/SKILL.md" ] && echo "${s%/}"; done; done; }
