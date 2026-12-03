#!/bin/sh
set -eu
printf 'app\tprocesses\tresident_megabytes\n'
ps -axo rss=,comm= | awk '
  match($0, /\/[^\/]*\.app\//) {
    app = substr($0, RSTART + 1, RLENGTH - 6)
    rss[app] += $1; n[app]++
  }
  END { for (a in rss) printf "%s\t%d\t%.0f\n", a, n[a], rss[a] / 1024 }' | sort -t "$(printf '\t')" -k3 -nr
