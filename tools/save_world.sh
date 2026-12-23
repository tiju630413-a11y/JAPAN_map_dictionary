#!/usr/bin/env bash
# outw/ を sources-world ブランチに保存する
set -euo pipefail
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
if git ls-remote --exit-code origin sources-world >/dev/null; then
  git fetch -q origin sources-world
  git worktree add -q wt origin/sources-world
  git -C wt checkout -q -B sources-world
else
  git worktree add -q --detach wt
  git -C wt checkout -q --orphan sources-world
fi
find wt -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
cp -r outw/. wt/
git -C wt add -A
git -C wt commit -q -m "国・国旗の資料 $(date -u +%FT%TZ)" || echo "変更なし"
git -C wt push -q origin sources-world
