#!/usr/bin/env bash
# owner 14 Dec: save this run's committed state to main without dropping another run's state.
# Usage (after git commit):  bash tools/push_state.sh [tries] || true
# - JSON state files (paths in .gitattributes) are merged key by key by tools/json_merge.py, so a record another run
#   saved at the same moment is kept; other files keep the old rule (-X theirs: this run's clashing hunk wins)
# - a rejected push (another run saved first, or "cannot lock ref ... but expected ...") is pulled again and retried
# - when every try failed: "::error::state not saved: <files>", STATE_NOT_SAVED in $GITHUB_ENV (the job's last step
#   then fails the run) and exit 1
tries=${1:-5}
top=$(git rev-parse --show-toplevel) || exit 1
drv="${RUNNER_TEMP:-/tmp}/json_merge.py"      # a copy: the rebase rewrites the working tree under the driver
cp "$top/tools/json_merge.py" "$drv" 2>/dev/null || drv="$top/tools/json_merge.py"
git config merge.jsonmerge.name "bot state JSON merge"
git config merge.jsonmerge.driver "python3 \"$drv\" %O %A %B"
up=$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null); up=${up:-origin/main}
br=${up#origin/}
ahead() { git rev-list --count "$up..HEAD" 2>/dev/null || echo 1; }
[ "$(ahead)" = "0" ] && exit 0      # nothing committed
for i in $(seq 1 "$tries"); do
  if git pull -q --rebase -X theirs --autostash origin "$br" && git push -q origin "HEAD:$br"; then exit 0; fi
  git rebase --abort 2>/dev/null || true
  echo "state save try $i of $tries failed - trying again"
  sleep $((i * 3))
done
base=$(git merge-base "$up" HEAD 2>/dev/null)
files=$(git diff --name-only "${base:-$up}" HEAD 2>/dev/null | head -20 | tr '\n' ' ')
echo "::error::state not saved: ${files:-unknown files}"
[ -n "$GITHUB_ENV" ] && echo "STATE_NOT_SAVED=${files:-unknown files}" >> "$GITHUB_ENV"
exit 1
