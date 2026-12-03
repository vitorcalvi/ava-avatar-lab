# Validation and performance evidence

## Public source snapshot (2026-12-03)
- JDK/Android SDK 36 build succeeded for x86_64, signed and zipaligned.
- APK SHA-256: d1890c678aabfa62eaa45f75f6c805475946097673bf19fb8b1df7837338bbdd (local debug build; different signing keys produce different APK bytes).
- Package io.github.vitorcalvi.avaavatarlab, versionName 1.2, versionCode 3.
- Fixture GLB SHA-256: 3c51c025b0e3283c58ce5c49cb3c11642d07af80201c8612474d2fa9a8da720e, 62,860 bytes, 16 named channels.
- Python test: generated fixture accepted; malformed and truncated fixtures rejected.
- Public APK installed on Android 15 Redroid via local Docker shell. Vulkan logs: 1 renderable, 1 morph mesh, 16 native names, exact fixture SHA. Neutral and AA rendered in same process.
- Neutral PNG SHA-256: e04d05b5339bb2084047e92d15e8b4804eb84f4eba089af04593d780100ea891
- AA PNG SHA-256: ff92163c986ec75a527faffe50a2b5bef91b05854cb34bb4e7afa995860e7569
- Direct ADB route from the builder container timed out; local Docker transport verified. ADB helper syntax checked, not yet end-to-end certified in this network.
- Public ARM64 and real-device runtime not tested.

## Private precursor performance (same renderer approach, not the public fixture benchmark)
Android 15 Redroid, AMD host GPU, Radeon Vulkan driver, 60 Hz 720×1600 display, offscreen 640×800 preview. Character with 78 named morph channels and KTX2 textures. Assets not published.

| Variant | Preview readback callbacks/s | Notes |
|---|---:|---|
| 1.0 | 2 | intentional 500 ms capture throttle |
| 1.1 | ~20 | threshold rounded to 33.333 ms |
| 1.2 | ~30 | 151 callbacks / 5.033 s in steady windows |
 
UI gfxinfo in a measured run: 1 janky frame / 1,092, p95 UI frame time 5 ms, UI GPU p95 1 ms. These are Android UI metrics, not native scene GPU timestamps. No claim of 60 FPS physical presentation, GPU allocation measurement or remote scrcpy FPS. Direct presentation caused service instability in an earlier test, so offscreen path retained.

## Reproduce a benchmark
Load Demo on the chosen fixture/character, discard startup windows, capture at least six consecutive 5-second logs. Calculate previewFrames/wallSeconds, report framesSubmitted, skipped, viewport, driver, device and exact GLB SHA. Separate callback rate, UI frame time and screen streaming. Record thermal state and memory if available. Compare equal assets and viewport sizes. Static pose timing is not a meaningful animation benchmark.
