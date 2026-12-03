# Side-by-side comparison (Avatar Lab 1.3)

Open **Compare** from the single-model lab. The left and right dropdowns list the independently staged GLBs. Choose a model and press Load on each side. Swap exchanges the selected assets; the selections persist across relaunch. Shared orbit and zoom use the same camera parameters, not automatic facial alignment. Demo animates rigged models only; static references stay still. Two native Vulkan engines are used, so dual-render performance is not certified at 30 FPS. The single-model view retains the strict rig contract.

## Antonia Polygon reference

Source: https://sites.google.com/site/antoniapolygon/ and https://github.com/odf/Antonia.Polygon-1.3, release 1.3.0, commit 60a51b7fdca907e38c71b683b8f3da557cc64d30. Original figure by Olaf Delgado-Friedrichs (odf), with phantom3D, MikeJ and other contributors. Figure license: [CC BY 3.0 Unported](https://creativecommons.org/licenses/by/3.0/), as declared in the upstream Docs/odf/Antonia-1.3-README.txt. The separately licensed Toni Polygon texture by SaintFox and Digital-Lion is **not used or distributed**.

The converter crops the original OBJ above the chest, scales Poser coordinates by 2.4, transforms axes, retains original face topology in the crop, assigns neutral procedural materials, removes outer cornea shells to show the iris with neutral shading, and adds two eye-position reference nodes. It does not import Poser weight maps, morphs, clothing or hair. The result is a static anatomy reference, not a fully rigged replacement. 17,922 vertices / 35,524 triangles in the Blender mesh. Upstream geometry and textures are not committed here.

```bash
git clone https://github.com/odf/Antonia.Polygon-1.3.git upstream-antonia
git -C upstream-antonia checkout 60a51b7fdca907e38c71b683b8f3da557cc64d30
blender -b --python tools/convert_antonia.py -- \
  upstream-antonia/Runtime/Libraries/Character/odf/Antonia-1.3/Antonia-1.3.obj out/antonia.glb
```

With a local authorized Redroid shell, stage each trusted GLB into private files/models, verify its hash and optionally provide a one-line .label file. Example for the Antonia reference:
```bash
R=your-redroid-container
P=io.github.vitorcalvi.avaavatarlab
F=out/antonia.glb
B=$(sha256sum "$F" | cut -d' ' -f1)
docker exec "$R" run-as "$P" mkdir -p files/models
docker exec -i "$R" run-as "$P" sh -c "cat > files/models/$B.tmp" < "$F"
test "$(docker exec "$R" run-as "$P" sha256sum "files/models/$B.tmp" | cut -d' ' -f1)" = "$B"
docker exec "$R" run-as "$P" mv "files/models/$B.tmp" "files/models/$B.glb"
printf 'Antonia Polygon 1.3\n' | docker exec -i "$R" run-as "$P" sh -c "cat > files/models/$B.label"
```
Stage your own rigged avatar similarly, or use the fixture and load-adb.sh. Select the two models in Compare, or launch via `am start -n io.github.vitorcalvi.avaavatarlab/.CompareActivity --es left LEFT_SHA --es right RIGHT_SHA`. Do not send untrusted GLBs to native parsers.

## Validation (2026-12-03)
- x86_64 VC5 / 1.3 APK built, signed and zipaligned. SHA256 a22b717e49d61bd1f51c1cdd7da5153e8a0cd624fc71491bf611a988c235a163.
- Actual Redroid dual render: private rigged model with 78 named morphs and 18 renderables on one side, Antonia static GLB on the other (SHA256 8a9a12b13d35f9623d69da0e8294d846eb31ed264f392659e59d5fda63bada73; Blender 4.5.3 export). Both native frames submitted and visually inspected. Swap succeeded twice in the same process, both selections restored after force-stop/relaunch. Android compositor running; production app untouched.
- Private avatar and comparison screenshots containing it are not included in this repository. Dual FPS, synchronized animation, source Poser rig conversion, physical ARM64 runtime and pixel-level equal camera alignment remain unqualified. Shared orbit and zoom implemented, not yet individually measured in this validation.
