#!/usr/bin/env bash
# divisions.json must list exactly the top-level directories that contain skills.
source "$(dirname "$0")/lib.sh"
NON_DIVISION_DIRS="scripts examples .github .git"
fail=0
for d in $(divisions); do
  [ -d "$REPO_ROOT/$d" ] || { echo "✗ divisions.json lists '$d' but the directory is missing"; fail=1; continue; }
  ls "$REPO_ROOT/$d"/*/SKILL.md >/dev/null 2>&1 || { echo "✗ division '$d' has no skills"; fail=1; }
done
for p in "$REPO_ROOT"/*/; do
  d="$(basename "$p")"; case " $NON_DIVISION_DIRS " in *" $d "*) continue ;; esac
  divisions | grep -qx "$d" || { echo "✗ directory '$d' is not in divisions.json (add it, or to NON_DIVISION_DIRS)"; fail=1; }
done
[ "$fail" = 0 ] && echo "✓ divisions.json matches $(divisions | wc -l | tr -d ' ') division directories"
exit $fail
