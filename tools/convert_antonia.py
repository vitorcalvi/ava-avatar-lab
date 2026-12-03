"""Convert Antonia 1.3.0 source OBJ into a static, neutral-material portrait reference.
Run using Blender 4.5: blender -b --python tools/convert_antonia.py -- SOURCE.obj OUT.glb
No Poser rig, morphs, or third-party Toni textures are imported. CC BY 3.0.
"""
import bpy,sys,pathlib,json,hashlib
from mathutils import Vector
src,out=map(pathlib.Path,sys.argv[sys.argv.index('--')+1:])
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
v=[];faces=[];materials=[];groups={};group='';mat=''
for line in src.open():
 a=line.split()
 if not a:continue
 if a[0]=='v':v.append(tuple(map(float,a[1:4])))
 elif a[0]=='g':group=a[1]
 elif a[0]=='usemtl':mat=a[1]
 elif a[0]=='f':
  ids=[int(x.split('/')[0])-1 for x in a[1:]]
  groups.setdefault(group,set()).update(ids)
  # Portrait-only crop, above chest; source coordinates are Poser units.
  if min(v[i][1] for i in ids)>=.54 and max(abs(v[i][0]) for i in ids)<=.11:
   faces.append(ids);materials.append(mat)
def coord(p):return (p[0]*2.4,-p[2]*2.4,p[1]*2.4)
ids=sorted({i for f in faces for i in f});index={i:j for j,i in enumerate(ids)}
mesh=bpy.data.meshes.new('Antonia original cropped mesh');mesh.from_pydata([coord(v[i]) for i in ids],[],[[index[i] for i in f] for f in faces]);mesh.update()
obj=bpy.data.objects.new('Antonia Polygon 1.3 static reference',mesh);bpy.context.collection.objects.link(obj)
palette={'skin_HEAD':(.54,.32,.23),'skin_BODY':(.54,.32,.23),'skin_ARMS':(.54,.32,.23),'lips':(.40,.16,.13),'mouthInner':(.15,.035,.035),'tongue':(.38,.09,.08),'teeth':(.79,.76,.65),'lacrimals':(.45,.19,.16),'lashes':(.036,.022,.018)}
mats={}
for name in sorted(set(materials)):
 color=palette.get(name,(.54,.32,.23))
 if name.startswith('iris'):color=(.16,.11,.055)
 if name.startswith('pupil'):color=(.009,.008,.006)
 if name.startswith('sclera'):color=(.83,.80,.72)
 if name.startswith('cornea'):continue
 m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=.60;mesh.materials.append(m);mats[name]=len(mesh.materials)-1
# Remove only optical outer shells, since neutral opaque materials would obscure the iris.
import bmesh
bm=bmesh.new();bm.from_mesh(mesh)
bm.faces.ensure_lookup_table()
remove=[]
for i,p in enumerate(bm.faces):
 name=materials[i]
 if name.startswith('cornea'):remove.append(p)
 else:p.material_index=mats[name];p.smooth=True
bmesh.ops.delete(bm,geom=remove,context='FACES');bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
for source,name in [('lEye','eye_L'),('rEye','eye_R')]:
 a=[v[i] for i in groups[source]]
 c=[(min(p[j] for p in a)+max(p[j] for p in a))/2 for j in range(3)]
 e=bpy.data.objects.new(name,None);e.location=coord(c);bpy.context.collection.objects.link(e)
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_yup=True)
print('ANTONIA_STATIC',len(mesh.vertices),sum(len(p.vertices)-2 for p in mesh.polygons),hashlib.sha256(out.read_bytes()).hexdigest())
