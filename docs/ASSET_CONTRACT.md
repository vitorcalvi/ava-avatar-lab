# Asset contract

| Field | Requirement |
|---|---|
| Container | glTF 2.0 binary GLB, complete header/length |
| Resources | Embedded buffers and images; no external URI |
| Size | More than 20 bytes, at most 96 MiB |
| Integrity | SHA-256 filename and matching bytes |
| Skin | At least one skinned mesh and named nodes |
| Orientation | Portrait faces +Z, +Y up, meters recommended |
| Bones | head, neck_02, chest, shoulder_L, shoulder_R, eye_L, eye_R |
| Required morphs | eyeBlinkLeft, eyeBlinkRight and 14 visemes |
| Optional morphs | All additional named targets appear in selector |

Visemes: viseme_PP, viseme_FF, viseme_TH, viseme_DD, viseme_kk, viseme_CH, viseme_SS, viseme_nn, viseme_RR, viseme_aa, viseme_E, viseme_I, viseme_O, viseme_U. Names are case-sensitive. Morph targetNames are taken from mesh extras. Weights clamped to [0,1]. Do not pad missing targets with zero deltas to pretend animation quality is qualified.

Use Blender glTF export with skinning, morphs and embedded images. KTX2/BasisU supported through Filament's resource loader; verify KHR_texture_basisu and color space/mips with Khronos tools. glTF PBR can differ from Cycles shaders. Test transparent hair, eye materials, culling, lighting, morph interactions and pose contact independently.

The generated sphere fixture has 16 real geometric deformation targets and seven named rig nodes; it is a smoke-test geometry only, not a realistic avatar or speech model.
