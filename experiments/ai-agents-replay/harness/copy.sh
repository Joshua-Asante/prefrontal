#!/bin/bash
# copy.sh <new folder>: the start commit's exact files, as one commit with no history.
set -euo pipefail
SRC="$HOME/ai-agents-trial/src.git"
START=825bab00779e5c571b61baee665e06b1f222e1fd
export GIT_AUTHOR_NAME=dev GIT_AUTHOR_EMAIL=dev@example.invalid GIT_COMMITTER_NAME=dev \
  GIT_COMMITTER_EMAIL=dev@example.invalid GIT_AUTHOR_DATE='2026-03-07T12:00:00Z' \
  GIT_COMMITTER_DATE='2026-03-07T12:00:00Z'
commit="$(git -C "$SRC" commit-tree "$START^{tree}" -m 'Import project')"
git init -q -b main "$1"
cd "$1"
git config core.autocrlf false
git config core.fileMode false
git config user.name dev
git config user.email dev@example.invalid
git -C "$SRC" update-ref refs/heads/import "$commit"
git fetch -q "$SRC" refs/heads/import
git reset -q --hard "$commit"
rm -f .git/FETCH_HEAD .git/ORIG_HEAD
echo "$commit"
