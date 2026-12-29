#!/usr/bin/env bash
# Keep the data branch independent of the Pages checkout and its index.
set -euo pipefail
branch=refs/heads/insights-data
state="${RUNNER_TEMP:?}/history-parent"
files=(data/insights-history.json data/releases.json data/snapshot.json)
if [[ -f data/zeitarchiv-news.json ]]; then
  files+=(data/zeitarchiv-news.json)
fi
case "$1" in
  load)
    remote=$(git ls-remote origin "$branch")
    : > "$state"
    if [[ -n "$remote" ]]; then
      git fetch --no-tags origin "$branch"
      git rev-parse FETCH_HEAD > "$state"
      git show FETCH_HEAD:data/insights-history.json > data/insights-history.json
      if git cat-file -e FETCH_HEAD:data/zeitarchiv-news.json 2>/dev/null; then
        git show FETCH_HEAD:data/zeitarchiv-news.json > data/zeitarchiv-news.json
      fi
      if git cat-file -e FETCH_HEAD:data/snapshot.json 2>/dev/null; then
        git show FETCH_HEAD:data/snapshot.json > data/snapshot.json
      fi
      if git cat-file -e FETCH_HEAD:data/releases.json 2>/dev/null; then
        # Keep the local archive as a fallback and prefer newer branch metadata.
        git show FETCH_HEAD:data/releases.json | python3 -c '
import json, pathlib, sys
archive = pathlib.Path("data/releases.json")
releases = json.loads(archive.read_text()) if archive.exists() else {}
releases.update(json.load(sys.stdin))
archive.write_text(json.dumps(releases, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
'
      fi
      if git cat-file -e FETCH_HEAD:assets/thumbnails 2>/dev/null; then
        git archive FETCH_HEAD assets/images assets/thumbnails | tar -xf -
      fi
    fi
    ;;
  save)
    parent=$(cat "$state")
    export GIT_INDEX_FILE="$RUNNER_TEMP/history-index"
    git read-tree --empty
    git add -f -- "${files[@]}"
    git add -f -- assets/thumbnails assets/images/housekeeper-*-*.png assets/images/zeitarchiv-*-*.png
    tree=$(git write-tree)
    args=(-m "Update public project metrics, releases and screenshots")
    if [[ -n "$parent" ]]; then
      args+=(-p "$parent")
      [[ "$tree" != "$(git rev-parse "$parent^{tree}")" ]] || exit 0
    fi
    commit=$(git -c user.name=github-actions[bot] -c user.email=41898282+github-actions[bot]@users.noreply.github.com commit-tree "$tree" "${args[@]}")
    git push origin "$commit:$branch"
    ;;
  *) exit 2 ;;
esac
