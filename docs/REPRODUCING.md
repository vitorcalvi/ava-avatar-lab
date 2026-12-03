# Reproducing builds and native captures

## Build
Run the README commands from repo root. fetch-deps.sh downloads exact Maven artifacts and checks pinned SHA-256 values before renaming files. build.sh uses javac, d8, aapt2, zipalign and apksigner. It creates a local debug key if missing (standard public debug password, not a secret). Do not use this key to sign any production release. The APK contains native libraries for one ABI and no GLB. The build outputs include the signed APK and verification results printed to stdout.

## Redroid
Use an existing Vulkan-capable Redroid instance configured for hardware acceleration. Inspect the device with adb shell getprop and dumpsys SurfaceFlinger; confirm the actual Vulkan driver loaded rather than relying on a property alone. Do not expose unauthenticated ADB to the internet. This repository does not provision Redroid or change its lifecycle, GPU, camera, audio or host settings.

If ADB is reachable, run load-adb.sh sequentially. If not, local Docker users can use these commands (replace the container name with their own authorized instance):
```bash
R=your-redroid-container
P=io.github.vitorcalvi.avaavatarlab
F=out/fixture.glb
python3 tools/check_glb.py "$F"
S=$(sha256sum "$F" | cut -d' ' -f1)
docker cp build-x86_64/ava-avatar-lab-x86_64.apk "$R":/data/local/tmp/avatar-lab.apk
docker exec "$R" pm install -r /data/local/tmp/avatar-lab.apk
docker exec "$R" run-as "$P" mkdir -p files/models
docker exec -i "$R" run-as "$P" sh -c "cat > files/models/$S.tmp" < "$F"
test "$(docker exec "$R" run-as "$P" sha256sum "files/models/$S.tmp" | cut -d' ' -f1)" = "$S"
docker exec "$R" run-as "$P" mv "files/models/$S.tmp" "files/models/$S.glb"
docker exec "$R" am start -W -n "$P/.LabActivity" --ez offscreen true --es sha "$S" --es pose Neutral
docker exec "$R" logcat -d -s AvaAvatarLab | tail -20
# After the matching CAPTURE sha=... pose=Neutral message:
docker exec "$R" run-as "$P" cat files/frame.png > out/neutral.png
```

Repeat am start with --es pose viseme_aa and capture to another path. Verify logs, asset digest, process ID and PNG hash; inspect the images, not just success strings. Use the Demo pose for continuous preview. ADB helper has a bounded wait but does not bind capture readiness cryptographically to exact camera/weight state. Initial captures can be inconsistent on reload; repeat after stable preview. UI orbit/weight changes may not update the stored PNG unless the pose is reselected/reloaded. No remote capture API is provided.

## Troubleshooting
- Missing Vulkan 1.1: verify hardware and driver support; software fallback is deliberately not implemented.
- Missing morphs or bones: inspect GLB extras and node names, run tools/check_glb.py.
- Wrong hash: stage again; never rename unrelated bytes to a known digest.
- No frame: inspect logcat for BLOCKED/driver errors, use offscreen mode, reload trusted fixture first.
- Slow preview: distinguish render submission, readback callback, UI composition, and screen-stream FPS.
- ADB network timeout: use a local authorized connection or the Docker shell path above, not public port exposure.
