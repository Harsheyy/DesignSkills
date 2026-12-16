#!/usr/bin/env bash
# Validate every skill: SKILL.md frontmatter (name matches folder, description present and specific),
# no dangling relative links, and the shared figma-audit.js copies byte-identical.
source "$(dirname "$0")/lib.sh"
fail=0; err() { echo "✗ $*"; fail=1; }
for dir in $(skill_dirs); do
  name="$(basename "$dir")"; f="$dir/SKILL.md"
  [ "$(head -1 "$f")" = "---" ] || { err "$f: must start with --- frontmatter"; continue; }
  fm="$(awk 'NR>1 && /^---$/ {exit} NR>1 {print}' "$f")"
  fname="$(printf '%s\n' "$fm" | sed -n 's/^name: *//p')"
  desc="$(printf '%s\n' "$fm" | sed -n 's/^description: *//p')"
  [ "$fname" = "$name" ] || err "$f: name '$fname' must equal folder name '$name'"
  [ -n "$desc" ] || err "$f: description missing"
  [ "${#desc}" -ge 80 ] || err "$f: description too short to trigger reliably (${#desc} chars)"
  [ "${#desc}" -le 1024 ] || err "$f: description over 1024 chars"
  printf '%s' "$desc" | grep -qi "use when" || err "$f: description should say when to use it (\"Use when …\")"
  # relative markdown links inside the skill must resolve
  for rel in $( (grep -oE '\]\((references|scripts)/[^)#]+' "$f" || true) | sed 's/^](//'); do
    [ -e "$dir/$rel" ] || err "$f: broken link $rel"
  done
  echo "✓ $name"
done
# The audit script is shared by two skills; installs copy folders independently, so both copies must match.
copies=( $(find "$REPO_ROOT" -path '*/scripts/figma-audit.js' -not -path '*/node_modules/*' | sort) )
if [ "${#copies[@]}" -gt 1 ]; then
  for c in "${copies[@]:1}"; do cmp -s "${copies[0]}" "$c" || err "figma-audit.js copies differ: ${copies[0]#$REPO_ROOT/} vs ${c#$REPO_ROOT/}"; done
  [ "$fail" = 0 ] && echo "✓ figma-audit.js: ${#copies[@]} identical copies"
fi
exit $fail
