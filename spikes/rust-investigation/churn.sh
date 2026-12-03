#!/bin/sh
set -eu
repo=${1:?owner/name}
since=${2:?ISO date}
shift 2
printf 'path\tcommits_since_%s\n' "$since"
for path in "$@"; do
  query="repos/$repo/commits?since=${since}T00:00:00Z&per_page=1"
  [ "$path" = . ] || query="$query&path=$path"
  last=$(gh api -i "$query" | tr -d '\r' | sed -n 's/^[Ll]ink:.*[?&]page=\([0-9]*\)>; rel="last".*/\1/p')
  if [ -z "$last" ]; then
    last=$(gh api "$query" --jq length)
  fi
  printf '%s\t%s\n' "$path" "$last"
done
