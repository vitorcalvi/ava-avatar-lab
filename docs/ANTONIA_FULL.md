# Avatar Lab 1.6.2 — full-source Antonia reference

This source-only change adds a private, local import workflow for Antonia Polygon 1.3. It does not redistribute the Toni texture set, generated textured GLB or any private AVA asset. The public APK contains no GLB. The upstream figure is by Olaf Delgado-Friedrichs and contributors (CC BY 3.0). The Toni Polygon photographic textures are by SaintFox and Digital-Lion; the separate upstream readme expressly prohibits inclusion in redistributed products or freebies. Retain both upstream license notices. See https://github.com/odf/Antonia.Polygon-1.3/blob/60a51b7fdca907e38c71b683b8f3da557cc64d30/Docs/odf/Antonia-1.3-README.txt.

## Local conversion
Requires Blender 4.5, Python 3, ImageMagick, an independently obtained upstream checkout at 60a51b7fdca907e38c71b683b8f3da557cc64d30, and an output directory outside this public repository.
```sh
blender -b --python tools/import_antonia_full.py -- "$ANTONIA_SOURCE" "$PRIVATE_OUTPUT"
blender -b --python tools/antonia_brow_normals.py -- "$PRIVATE_OUTPUT"
python3 tools/antonia_material_variants.py "$ANTONIA_SOURCE" "$PRIVATE_OUTPUT"
python3 tools/audit_antonia_full.py "$PRIVATE_OUTPUT"
bash build.sh x86_64
```
Stage the resulting local `antonia-full-textured.glb` using the existing SHA-addressed load-adb workflow. Never check it, extracted textures, the original texture archive, or the generated Blender file into this public repo.

## Actual import
38,862 source vertices, 38,776 source faces, 77,552 triangles without crop or decimation, 65 skeletal actors, 6 region meshes, 26 material primitives, 148 nonempty source level-0 deformation blocks imported (73 unique names; no skipped blocks), ten Lab aliases, 53 sampled endpoints of 33 source geometric master controls, 136 unique nonzero exported targets. 39 embedded image maps (original diffuse JPEGs, derived bump normals, alpha and specular maps), 162 combinations of 2 skin, 3 brow, 9 eye and 3 lash presets. Complete original texture archive retained locally. Source rig's 64 axis-map blocks parsed with no invalid group counts; portable normalized top-four weight approximation, no complete Poser joint zone/bulge or automatic JCM solver. No baked subdivision-level delta evaluation. Four source material dials and additional internal/driver-only controls do not have equivalent live Poser behavior. Source material shaders and original light probes retained separately, not exact FireFly/SuperFly rendering. This is a full base geometry and source-deformation reference, not a Poser engine clone.

## Lab changes
VC12/version 1.6.2: shared studio lighting, full-figure/portrait framing, per-pane material variant selection, all source target selection in comparison, signed morph slider in single view, all named skeletal joint controls with local axis rotation and reset, explicit source credit dialog, streaming SHA verification into one direct buffer. Previous models stay selectable. The 96 MiB input safety bound remains; no AVA triangle budget applies to this reference. Existing source GLB and hero-specific viseme contracts remain distinct.

## Actual QA
x86_64 APK built/signed, installed in place on Redroid VC12; APK SHA-256 d112a8d88db16dfb6369e421794116cfb4d45bf2064df5d46800e98d74750dcf. Private GLB 82,105,732 bytes SHA-256 2552d3a154d9be3f2d451f389ef1860acca5482e131f6307126679bdf2689fe3. Native runtime reported exact hash, 6 morph meshes, 136 names, 65 joints, 162 variants; comparison with previous AVA V43.4. Three material configurations tested (natural/brown, natural/blue-green, tattoo/no brows/green-gold/sparse lashes); distinct right-pane pixels. Actual raw 640x800 native frames compared against neutral: left blink 8,597 changed pixels; gaze 14,136; mouth open 42,382; smile 35,923. Jaw local X rotation via real UI reached 20 degrees. SurfaceFlinger remained running. Portable scripts reproduced counts, size and structural audit; binary hash differed on independent re-export, so no claim of byte reproducibility. No full commercial AVA app change, physical-device performance certification, exhaustive variant/pose QA, or independent Poser parity review.
