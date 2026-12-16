#!/usr/bin/env bash
# Install DesignSkills into Claude Code.
#   scripts/install.sh                      # all skills -> ~/.claude/skills
#   scripts/install.sh --division critique  # one division
#   scripts/install.sh --skill drift-detector
#   scripts/install.sh --dest .claude/skills --link   # project-local, symlinked (edits in the repo apply live)
source "$(dirname "$0")/lib.sh"
DEST="$HOME/.claude/skills"; DIVISION=""; SKILL=""; LINK=0
while [ $# -gt 0 ]; do
  case "$1" in
    --dest) DEST="$2"; shift 2 ;;
    --division) DIVISION="$2"; shift 2 ;;
    --skill) SKILL="$2"; shift 2 ;;
    --link) LINK=1; shift ;;
    -h|--help) sed -n 2,6p "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done
mkdir -p "$DEST"; n=0
for dir in $(skill_dirs); do
  name="$(basename "$dir")"; div="$(basename "$(dirname "$dir")")"
  [ -n "$DIVISION" ] && [ "$div" != "$DIVISION" ] && continue
  [ -n "$SKILL" ] && [ "$name" != "$SKILL" ] && continue
  target="$DEST/$name"
  if [ -e "$target" ] || [ -L "$target" ]; then rm -rf "$target"; fi
  if [ "$LINK" = 1 ]; then ln -s "$dir" "$target"; else cp -R "$dir" "$target"; fi
  echo "installed $div/$name -> $target"; n=$((n+1))
done
[ "$n" -gt 0 ] || { echo "nothing matched" >&2; exit 1; }
echo "$n skill(s) installed. The Figma skills need the Figma MCP server connected."
