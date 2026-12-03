# Roadmap

Implemented and tested: standalone x86_64 APK, trusted local GLB hot reload, native Vulkan readback, basic morph controls, orbit/zoom implementation, fixture smoke test, SHA-256 integrity checks and selected-pose PNG capture.

Next work:
1. Deterministic capture acknowledgements tied to asset, pose, camera and weight; warmup frames and stable image hashes.
2. Reproducible test matrix for KTX2 hair/eye/skin materials, neutral/compound expressions and all controls.
3. Interactive side-by-side views and recording, quantitative image comparison.
4. ARM64 physical-device testing, safe surface lifecycle and GPU timing/memory instrumentation; investigate direct presentation instability without modifying user data.
5. Audio-clock multilingual speech playback and synchronized visemes; currently synthetic demo only.
6. CI build and independent review, then owner-selected project license and distribution notice.

None of these planned items is claimed complete.
