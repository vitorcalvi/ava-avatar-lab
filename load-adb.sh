#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Paths are resolved relative to this repository. Use ANDROID_SERIAL for a selected device.
f=${1:?GLB path required}; pose=${2:-Neutral}; capture=${3:?output PNG required}
p=io.github.vitorcalvi.avaavatarlab
python3 tools/check_glb.py "$f"
sha=$(sha256sum "$f" | cut -d' ' -f1)
# Reject shell metacharacters in the pose argument.
[[ "$pose" =~ ^[A-Za-z0-9_]+$ ]] || exit 2
adb shell run-as "$p" mkdir -p files/models
tmp="files/models/$sha.$$.tmp"
adb exec-in run-as "$p" sh -c "'cat > $tmp'" < "$f"
got=$(adb shell run-as "$p" sha256sum "$tmp" | tr -d '\r' | cut -d' ' -f1)
[[ "$got" == "$sha" ]]
adb shell run-as "$p" mv "$tmp" "files/models/$sha.glb"
adb shell run-as "$p" rm -f files/frame.png
adb shell am start -W -n "$p/.LabActivity" --ez offscreen true --es sha "$sha" --es pose "$pose"
for i in $(seq 1 30); do
 if adb shell run-as "$p" test -s files/frame.png; then
  adb exec-out run-as "$p" cat files/frame.png > "$capture.tmp"
  [[ "$(od -An -tx1 -N8 "$capture.tmp" | tr -d ' \n')" == 89504e470d0a1a0a ]]
  mv "$capture.tmp" "$capture"; echo "asset=$sha pose=$pose capture=$capture"; sha256sum "$capture"; exit 0
 fi
 sleep 1
done
echo "Capture failed; inspect adb logcat -s AvaAvatarLab" >&2; exit 1
