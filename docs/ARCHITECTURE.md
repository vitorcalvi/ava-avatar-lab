# Architecture

```mermaid
flowchart TD
 A[Blender or procedural GLB] --> B[Host contract and SHA256 validation]
 B --> C[ADB run-as private models directory]
 C --> D[LabActivity: select asset and pose]
 D --> E[LabPortrait: Filament Vulkan Engine]
 E --> F[gltfio AssetLoader and ResourceLoader]
 F --> G[Scene, PBR, skin and named morph channels]
 G --> H[Offscreen readable transparent swapchain]
 H --> I[RGBA readback on main looper]
 I --> J[ImageView live preview]
 I --> K[Worker PNG encode / atomic rename]
```

## Components
LabActivity owns the Android view, controls, selected pose, asset generation token and PNG worker. LabPortrait owns native engine, renderer, scene, camera, two directional studio lights, SH fill, resource loader, material provider, renderables and morph maps. All Filament state is accessed from the main Android thread. On reload the old renderer is closed, resources destroyed and the new asset initialized. No hot replacement of an existing native buffer is attempted. On pause Choreographer scheduling stops, on resume it starts again.

Assets are private app files named by their exact SHA-256. The host validator checks GLB header, size, embedded resources and semantic rig names; native loader rechecks the digest, rejects external resource URIs, validates semantic names and viseme availability. This is not a full malicious-file defense or standards validator.

## Render pacing
The x86_64 path uses a 640×800 offscreen readable swapchain, transparent clear, FXAA, and a reusable direct RGBA buffer. Choreographer drives submission, a 30 ms readback threshold avoids the 33.333 ms rounding problem on a 60 Hz device. Pending readbacks are not overlapped. Only a selected pose's PNG is encoded on a worker; dynamic frames update the ImageView. This is a CPU readback/composition path, not direct GPU presentation. The native renderer's direct surface path is experimental; direct mode on the tested Redroid previously destabilized SurfaceFlinger and is disabled for x86_64.

Camera assumes a glTF +Z-facing portrait and centers around the two eye bone world positions. Bone API accepts normalized quaternions; the public UI drives named morph targets, not independent eye or jaw bone animation. Demo is synthetic, not TTS.

## Boundaries
The lab is independent of the production app. No production qualification state is changed; passing the lab is not a release gate waiver. No network service is exposed. Source code is intentionally minimal and uses the Android SDK and pinned Filament AARs, no Gradle dependency graph.
