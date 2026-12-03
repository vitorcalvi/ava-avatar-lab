#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${ANDROID_HOME:?Set Android SDK path}"
FILAMENT_DEPS=${FILAMENT_DEPS:-$PWD/deps}
LAB_KEYSTORE=${LAB_KEYSTORE:-$PWD/.local/debug.keystore}
mkdir -p "$(dirname "$LAB_KEYSTORE")"
if [[ ! -f "$LAB_KEYSTORE" ]]; then keytool -genkeypair -keystore "$LAB_KEYSTORE" -storepass android -keypass android -alias ava-vulkan -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=Local Avatar Lab Debug"; fi
abi="${1:-x86_64}"; case "$abi" in x86_64|arm64-v8a) ;; *) exit 2;; esac
out="$PWD/build-$abi"; rm -rf -- "$out/classes" "$out/dex" "$out/lib"; mkdir -p "$out"/{classes,dex,lib/"$abi"}
(cd "$FILAMENT_DEPS"; echo "15162e41cdad8447c0cf900f803e5aa9dd190e020527d4cc6bcbd3610273e212  filament-android.aar" | sha256sum -c; echo "70473adee7166ebd55037b72c1c4776ab6143e6b1806f8a1f130a536171b0b3d  gltfio-android.aar" | sha256sum -c)
for a in filament-android gltfio-android; do
 unzip -p "$FILAMENT_DEPS/$a.aar" classes.jar > "$out/$a.jar"
 while read -r n; do unzip -p "$FILAMENT_DEPS/$a.aar" "$n" > "$out/lib/$abi/${n##*/}"; done < <(unzip -Z1 "$FILAMENT_DEPS/$a.aar" | grep "^jni/$abi/.*\.so$")
done
bt="$ANDROID_HOME/build-tools/36.0.0"; jar="$ANDROID_HOME/platforms/android-36/android.jar"
javac --release 8 -classpath "$jar:$out/filament-android.jar:$out/gltfio-android.jar" -d "$out/classes" LabPortrait.java LabActivity.java CompareActivity.java
"$bt/d8" --min-api 26 --lib "$jar" --output "$out/dex" $(find "$out/classes" -name '*.class') "$out/filament-android.jar" "$out/gltfio-android.jar"
"$bt/aapt2" link -I "$jar" --manifest AndroidManifest.xml -o "$out/base.apk"
cp "$out/base.apk" "$out/unsigned.apk"
(cd "$out/dex"; zip -q "$out/unsigned.apk" *.dex)
(cd "$out"; zip -q -0 unsigned.apk lib/"$abi"/*.so)
"$bt/zipalign" -P 16 -f 4 "$out/unsigned.apk" "$out/aligned.apk"
a="$out/ava-avatar-lab-$abi.apk"
"$bt/apksigner" sign --ks "$LAB_KEYSTORE" --ks-key-alias ava-vulkan --ks-pass pass:android --key-pass pass:android --out "$a" "$out/aligned.apk"
"$bt/apksigner" verify --verbose "$a"; "$bt/zipalign" -c -P 16 4 "$a"; "$bt/aapt2" dump badging "$a" | grep -E '^package:|^native-code:'
! unzip -Z1 "$a" | grep -E '\.glb$'
sha256sum "$a"
