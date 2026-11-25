#!/usr/bin/env bash
# Bring course fixes from `main` into the branch you're working on (e.g. my-course).
#
#   scripts/sync-course.sh
#
# Safe by default: refuses to run on main or with uncommitted changes.
set -euo pipefail

branch="$(git branch --show-current)"
if [[ "$branch" == "main" ]]; then
    echo "You're on main. Switch to your course branch first:  git switch my-course" >&2
    exit 1
fi
if [[ -n "$(git status --porcelain)" ]]; then
    echo "You have uncommitted changes. Save them first:" >&2
    echo "    git add -A && git commit -m 'wip: <lesson>'" >&2
    exit 1
fi

echo "Merging main into $branch ..."
if ! git merge --no-edit main; then
    echo >&2
    echo "Conflict: a course fix touched a file you also edited." >&2
    echo "Open the files git lists, keep YOUR implementation, apply the fix, then:" >&2
    echo "    git add <files> && git commit --no-edit" >&2
    exit 1
fi

echo "Merged. Checking the course itself still works (solutions should all pass):"
SHOPBOT_IMPL=solutions uv run pytest -q
