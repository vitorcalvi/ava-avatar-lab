#!/usr/bin/env python3
"""Validate the public lab's trusted local GLB input; not a sandbox or glTF conformance validator."""
import argparse, hashlib, json, pathlib, struct
VISEMES = "PP FF TH DD kk CH SS nn RR aa E I O U".split()
BONES = {"head","neck_02","chest","shoulder_L","shoulder_R","eye_L","eye_R"}
def validate(path):
    path = pathlib.Path(path)
    if not 20 < path.stat().st_size <= 96*1024*1024: raise ValueError("GLB size outside allowed range")
    data = path.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", data)
    if (magic, version, length) != (b"glTF", 2, len(data)): raise ValueError("Invalid GLB header")
    size, kind = struct.unpack_from("<II", data,12)
    if kind != 0x4e4f534a or size > len(data)-20: raise ValueError("Invalid JSON chunk")
    gltf = json.loads(data[20:20+size])
    if any("uri" in entry for key in ("images","buffers") for entry in gltf.get(key,[])): raise ValueError("External resources forbidden")
    names = {n.get("name") for n in gltf.get("nodes",[])}
    channels = {n for m in gltf.get("meshes",[]) for n in m.get("extras",{}).get("targetNames",[])}
    missing = (BONES-names) | ({"viseme_"+v for v in VISEMES}|{"eyeBlinkLeft","eyeBlinkRight"})-channels
    if missing: raise ValueError("Missing rig contract: "+", ".join(sorted(missing)))
    if not gltf.get("skins"): raise ValueError("No skin")
    return {"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data),"channels":len(channels),"nodes":len(names)}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("glb");args=p.parse_args()
    print(json.dumps(validate(args.glb)))
