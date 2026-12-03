# AVA Avatar Lab

A standalone Android developer laboratory for native Vulkan rendering, GLB hot reload, facial morph inspection and Redroid-based visual iteration. Built with Google's Filament 1.71.0. No Expo, React Native, backend, internet permission or bundled character required.

**Version 1.3 · development tool · Android 8+ (API 26), Vulkan 1.1 required.**

## Why
Export a new GLB from Blender, stage it to an already installed lab, and inspect the native renderer instead of recompiling the full mobile application for every mesh/material change. The lab verifies the asset SHA-256, destroys the previous renderer, initializes the new asset in the same process, and offers an interactive camera and named morph controls. It does not certify production visual quality.

## Features
- Vulkan/Filament native rendering, including KTX2/BasisU textures supported by the runtime.
- Hash-addressed GLB selection and reload; self-contained GLBs only, maximum 96 MiB.
- Morph selection and strength, 360-degree orbit, zoom, neutral, blink, synthetic viseme demo.
- Offscreen 640 × 800 PNG readback, asynchronous capture, approximately 30 preview callbacks/s on the tested Redroid setup.
- A procedural fixture generator; no human likeness or private avatar assets needed.
- x86_64 and arm64-v8a build targets. Both ABIs built from an anonymous clean clone; x86_64 runtime tested, ARM64 execution not tested.

## Quick start (Linux)
Prerequisites: JDK 17+, Android SDK platform 36, build-tools 36.0.0, platform-tools, Python 3, curl, unzip, zip, sha256sum, and a Vulkan-capable Android device or Redroid. Set ANDROID_HOME and add platform-tools to PATH.

```bash
git clone https://github.com/vitorcalvi/ava-avatar-lab.git
cd ava-avatar-lab
sdkmanager "platforms;android-36" "build-tools;36.0.0" "platform-tools"
bash fetch-deps.sh
bash build.sh x86_64   # use arm64-v8a for a phone
adb devices -l
adb install -r build-x86_64/ava-avatar-lab-x86_64.apk
python3 tools/make_fixture.py out/fixture.glb
python3 -m unittest discover -s tests -v
bash load-adb.sh out/fixture.glb Neutral out/neutral.png
bash load-adb.sh out/fixture.glb viseme_aa out/aa.png
```

Choose the target with ANDROID_SERIAL when multiple devices are connected. Keep an existing Android installation's signing key if upgrading it; keys generated here are local debug keys and must never be published. This is a separate app (io.github.vitorcalvi.avaavatarlab). No production app is touched.

If ADB is unavailable across container networks, use the local Docker/Redroid instructions in [REPRODUCING.md](docs/REPRODUCING.md).

## Side-by-side comparison

Select two staged models independently in Compare, swap sides, use shared orbit/zoom and animate supported rigged models. Last selected assets are restored on reopening. Antonia Polygon 1.3 is supported as a static reference using its original CC BY 3.0 figure geometry, without the separate Toni texture. See [COMPARISON.md](docs/COMPARISON.md) for conversion, staging, attribution and native dual-render evidence.

## Asset contract
A GLB is not required to be photorealistic. It must be glTF 2.0 with embedded resources, at least one skin, named bones head, neck_02, chest, shoulder_L, shoulder_R, eye_L, eye_R, and at minimum 14 named visemes and two blink targets. See [ASSET_CONTRACT.md](docs/ASSET_CONTRACT.md). Use only trusted assets you have rights to inspect.

## Verified evidence
The public x86_64 build passed signature and alignment verification, was installed on Android 15 Redroid, and loaded the procedural fixture in Vulkan with 16 morph channels. Neutral and AA produced distinct PNGs in the same process. The private precursor also demonstrated loading a 78-channel KTX2 character and ~30 preview readbacks/s at 640×800. The private assets are intentionally excluded. See [VALIDATION.md](docs/VALIDATION.md).

### Native fixture captures

| Neutral | AA morph |
| --- | --- |
| ![Native neutral fixture](docs/evidence/fixture-neutral.jpg) | ![Native AA fixture](docs/evidence/fixture-aa.jpg) |

These are actual Redroid readbacks, resized and composited onto a sage background for documentation. They are deliberately geometric, not proprietary AVA models.

## Documentation
- [Architecture and lifecycle](docs/ARCHITECTURE.md)
- [Build, device staging and captures](docs/REPRODUCING.md)
- [GLB and rig requirements](docs/ASSET_CONTRACT.md)
- [Test results and benchmark methodology](docs/VALIDATION.md)
- [Security and limitations](SECURITY.md)
- [Roadmap](docs/ROADMAP.md)
- [Third-party notices](THIRD_PARTY.md)

Public source repository. No project-wide open-source license has been selected yet; publication alone does not grant redistribution rights. Filament is separately licensed upstream. No proprietary assets, debug signing keys, application credentials or private deployment settings are included.

### Antonia full-source reference (Lab 1.6.2)
See [local Antonia conversion and native validation](docs/ANTONIA_FULL.md). Source-only tools; separately licensed photographic assets must remain local.
