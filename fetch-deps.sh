#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
dir="${FILAMENT_DEPS:-$PWD/deps}"
mkdir -p "$dir"
for spec in 'filament-android 15162e41cdad8447c0cf900f803e5aa9dd190e020527d4cc6bcbd3610273e212' 'gltfio-android 70473adee7166ebd55037b72c1c4776ab6143e6b1806f8a1f130a536171b0b3d'; do
 read -r artifact sha <<< "$spec"
 url="https://repo.maven.apache.org/maven2/com/google/android/filament/$artifact/1.71.0/$artifact-1.71.0.aar"
 curl --fail --location --retry 2 "$url" -o "$dir/$artifact.aar.tmp"
 echo "$sha  $dir/$artifact.aar.tmp" | sha256sum -c -
 mv "$dir/$artifact.aar.tmp" "$dir/$artifact.aar"
done
