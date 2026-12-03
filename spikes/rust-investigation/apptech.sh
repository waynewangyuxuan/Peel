#!/bin/sh
set -eu
printf 'app\tshell\tbundle_megabytes\tmain_binary_megabytes\n'
for app in "$@"; do
  [ -d "$app" ] || continue
  fw="$app/Contents/Frameworks"
  if [ -d "$fw/Electron Framework.framework" ] || [ -f "$app/Contents/Resources/app.asar" ]; then shell=Electron
  elif ls "$fw" 2>/dev/null | grep -qi 'chromium embedded'; then shell=CEF
  elif ls "$app/Contents/MacOS" | xargs -I{} sh -c 'strings -a "$1/Contents/MacOS/{}" 2>/dev/null | grep -qm1 -i tauri && echo y' _ "$app" | grep -q y; then shell=Tauri
  else shell=native-or-other
  fi
  size=$(du -sm "$app" | cut -f1)
  exe=$(defaults read "$app/Contents/Info" CFBundleExecutable)
  bin=$(du -sm "$app/Contents/MacOS/$exe" | cut -f1)
  printf '%s\t%s\t%s\t%s\n' "$(basename "$app" .app)" "$shell" "$size" "$bin"
done
