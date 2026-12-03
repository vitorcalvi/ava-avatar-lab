#!/usr/bin/env python3
"""Generate an original geometric rig fixture, not a human avatar or production asset."""
import json, math, pathlib, struct, sys
data=bytearray(); views=[]; accessors=[]
def acc(values,fmt,typ,count,component,minimum=None,maximum=None):
    data.extend(b"\0"*((-len(data))%4)); offset=len(data)
    packed=struct.pack("<"+fmt*len(values),*values);data.extend(packed)
    views.append({"buffer":0,"byteOffset":offset,"byteLength":len(packed)})
    a={"bufferView":len(views)-1,"componentType":component,"count":count,"type":typ}
    if minimum is not None:a.update(min=minimum,max=maximum)
    accessors.append(a);return len(accessors)-1
names=["viseme_"+v for v in "PP FF TH DD kk CH SS nn RR aa E I O U".split()]+["eyeBlinkLeft","eyeBlinkRight"]
# UV sphere, real nonzero morph deltas, one head joint. Deliberately nonhuman.
verts=[];normals=[];indices=[]
rings=10;segments=20
for j in range(rings+1):
    phi=math.pi*j/rings
    for i in range(segments+1):
        a=2*math.pi*i/segments
        n=(math.sin(phi)*math.cos(a),math.cos(phi),math.sin(phi)*math.sin(a))
        normals.extend(n);verts.extend((.10*n[0],.14*n[1],.10*n[2]))
for j in range(rings):
    for i in range(segments):
        a=j*(segments+1)+i;b=a+segments+1
        indices.extend((a,a+1,b,a+1,b+1,b))
n=len(verts)//3
position=acc(verts,"f","VEC3",n,5126,[-.1,-.14,-.1],[.1,.14,.1])
normal=acc(normals,"f","VEC3",n,5126)
joints=acc([0,0,0,0]*n,"H","VEC4",n,5123)
weights=acc([1.,0.,0.,0.]*n,"f","VEC4",n,5126)
idx=acc(indices,"H","SCALAR",len(indices),5123,[min(indices)],[max(indices)])
targets=[]
for k in range(len(names)):
    d=[]
    for i in range(n):
        x,y,z=verts[i*3:i*3+3]
        f=max(0,z/.1)*max(0,1-abs(y+.04)/.10)
        d.extend((0.,-.012*f*(1+k/20),.005*f))
    targets.append({"POSITION":acc(d,"f","VEC3",n,5126,[0,min(d[1::3]),0],[0,0,max(d[2::3])])})
ib=acc([1.,0.,0.,0.,0.,1.,0.,0.,0.,0.,1.,0.,0.,0.,0.,1.],"f","MAT4",1,5126)
nodes=[{"name":"fixture","mesh":0,"skin":0},{"name":"head"},{"name":"neck_02"},{"name":"chest"},{"name":"shoulder_L"},{"name":"shoulder_R"},{"name":"eye_L","translation":[-.04,.035,.075]},{"name":"eye_R","translation":[.04,.035,.075]}]
g={"asset":{"version":"2.0","generator":"AVA Avatar Lab geometric fixture"},"scene":0,"scenes":[{"nodes":list(range(len(nodes)))}],"nodes":nodes,"skins":[{"joints":[1],"inverseBindMatrices":ib}],"meshes":[{"name":"fixture","extras":{"targetNames":names},"weights":[0.]*len(names),"primitives":[{"attributes":{"POSITION":position,"NORMAL":normal,"JOINTS_0":joints,"WEIGHTS_0":weights},"indices":idx,"material":0,"targets":targets}]}],"materials":[{"pbrMetallicRoughness":{"baseColorFactor":[.12,.42,.26,1],"roughnessFactor":.65,"metallicFactor":0}}],"accessors":accessors,"bufferViews":views,"buffers":[{"byteLength":len(data)}]}
js=json.dumps(g,separators=(",",":")).encode();js+=b" "*((-len(js))%4);data.extend(b"\0"*((-len(data))%4))
out=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "out/fixture.glb");out.parent.mkdir(parents=True,exist_ok=True)
out.write_bytes(struct.pack("<4sII",b"glTF",2,28+len(js)+len(data))+struct.pack("<II",len(js),0x4e4f534a)+js+struct.pack("<II",len(data),0x004e4942)+data)
print(out)
