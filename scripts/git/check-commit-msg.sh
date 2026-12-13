#!/usr/bin/env bash
# Check a commit message (or a PR title) against this repo's rules:
#   1. Conventional Commits: type(scope)!: subject
#   2. No AI co-author or "generated with" lines. The person who commits is the author.
# Usage: check-commit-msg.sh FILE        (FILE may be - for stdin)
#        check-commit-msg.sh --title -   (only the header rule)
set -euo pipefail

title_only=0
[[ "${1:-}" == "--title" ]] && { title_only=1; shift; }
msg="$(cat "${1:?usage: check-commit-msg.sh [--title] FILE}")"
# Git leaves comments, and with `commit -v` the diff below a scissors line, in the message file.
msg="$(printf '%s\n' "$msg" | sed -e '/^# -\{8,\} >8/,$d' -e '/^#/d')"
header="$(printf '%s\n' "$msg" | sed -n '/[^[:space:]]/{p;q;}')"

fail() { printf '✗ %s\n  %s\n' "$1" "$header" >&2; [[ -n "${2:-}" ]] && printf '  %s\n' "$2" >&2; exit 1; }

# Messages git writes itself.
[[ "$header" =~ ^(Merge\ |Revert\ \"|fixup!\ |squash!\ |amend!\ ) ]] && skip_header=1 || skip_header=0

types='feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert'
if (( ! skip_header )); then
  printf '%s' "$header" | grep -Eq "^($types)(\([a-z0-9._/-]+\))?!?: [^ ].*" \
    || fail "Not a Conventional Commit." "Use: type(scope): subject   with type one of ${types//|/, }"
  (( ${#header} <= 100 )) || fail "The first line is longer than 100 characters."
fi

(( title_only )) && exit 0

ai='claude|anthropic|copilot|openai|chatgpt|codex|gemini|cursor|aider|devin|windsurf'
if printf '%s\n' "$msg" | grep -Eiq "^[[:space:]]*co-authored-by:.*($ai)"; then
  fail "AI co-author lines are not allowed." "Remove the Co-Authored-By line."
fi
if printf '%s\n' "$msg" | grep -Eiq "generated (with|by).*($ai)"; then
  fail "\"Generated with\" lines are not allowed."
fi
