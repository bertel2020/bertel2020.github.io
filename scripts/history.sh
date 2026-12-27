#!/usr/bin/env bash
# Keep the data branch independent of the Pages checkout and its index.
set -euo pipefail
branch=refs/heads/insights-data
state="${RUNNER_TEMP:?}/history-parent"
files=(data/insights-history.json data/releases.json data/snapshot.json)
case "$1" in
  load)
    remote=$(git ls-remote origin "$branch")
    : > "$state"
    if [[ -n "$remote" ]]; then
      git fetch --no-tags origin "$branch"
      git rev-parse FETCH_HEAD > "$state"
      git show FETCH_HEAD:data/insights-history.json > data/insights-history.json
      for file in data/releases.json data/snapshot.json; do
        if git cat-file -e "FETCH_HEAD:$file" 2>/dev/null; then
          git show "FETCH_HEAD:$file" > "$file"
        fi
      done
    fi
    ;;
  save)
    parent=$(cat "$state")
    export GIT_INDEX_FILE="$RUNNER_TEMP/history-index"
    git read-tree --empty
    git add -f -- "${files[@]}"
    tree=$(git write-tree)
    args=(-m "Update public project metrics and releases")
    if [[ -n "$parent" ]]; then
      args+=(-p "$parent")
      [[ "$tree" != "$(git rev-parse "$parent^{tree}")" ]] || exit 0
    fi
    commit=$(git -c user.name=github-actions[bot] -c user.email=41898282+github-actions[bot]@users.noreply.github.com commit-tree "$tree" "${args[@]}")
    git push origin "$commit:$branch"
    ;;
  *) exit 2 ;;
esac
