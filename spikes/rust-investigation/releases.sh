#!/bin/sh
set -eu
printf 'repo\ttag\tasset\tmegabytes\n'
for repo in "$@"; do
  gh api "repos/$repo/releases/latest" --jq '
    .tag_name as $tag
    | .assets[]
    | select(.name | test("\\.(dmg|zip|tar\\.gz|AppImage|exe)$"))
    | select(.name | test("arm64|aarch64|universal|darwin|mac|\\.dmg$"; "i"))
    | [$tag, .name, (.size / 1048576 * 10 | round / 10)] | @tsv' \
    | sed "s|^|$repo	|"
done
