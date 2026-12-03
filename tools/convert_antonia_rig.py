"""Partial Antonia Poser-to-glTF portrait conversion, CC BY 3.0 source.
Source joint origins and jaw/tongue X maps; not full Poser rig parity.
Run: blender -b --python tools/convert_antonia_rig.py -- OBJ CR2 GLB
"""
import bpy,sys,pathlib,re,json,hashlib,math
from mathutils import Vector,Quaternion
import numpy as np
objpath,cr2path,out=map(pathlib.Path,sys.argv[sys.argv.index('--')+1:])
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
vs=[];faces=[];materials=[];groups={};group='';mat=''
for line in objpath.open():
 a=line.split()
 if not a:continue
 if a[0]=='v':vs.append(tuple(map(float,a[1:4])))
 elif a[0]=='g':group=a[1]
 elif a[0]=='usemtl':mat=a[1]
 elif a[0]=='f':
  ids=[int(x.split('/')[0])-1 for x in a[1:]]
  groups.setdefault(group,set()).update(ids)
  if min(vs[i][1] for i in ids)>=.54 and max(abs(vs[i][0]) for i in ids)<=.11 and not mat.startswith('cornea'):
   faces.append(ids);materials.append(mat)
def coord(p):return (p[0]*2.4,-p[2]*2.4,p[1]*2.4)
source=np.array(vs);ids=sorted({i for f in faces for i in f});index={i:j for j,i in enumerate(ids)}
mesh=bpy.data.meshes.new('Antonia source portrait');mesh.from_pydata([coord(vs[i]) for i in ids],[],[[index[i] for i in f] for f in faces]);mesh.update()
obj=bpy.data.objects.new('Antonia Polygon 1.3 experimental rig',mesh);bpy.context.collection.objects.link(obj)
palette={'skin_HEAD':(.54,.32,.23),'skin_BODY':(.54,.32,.23),'skin_ARMS':(.54,.32,.23),'lips':(.40,.16,.13),'mouthInner':(.15,.035,.035),'tongue':(.38,.09,.08),'teeth':(.79,.76,.65),'lacrimals':(.45,.19,.16),'lashes':(.036,.022,.018)}
mats={}
for name in sorted(set(materials)):
 color=palette.get(name,(.54,.32,.23))
 if name.startswith('iris'):color=(.16,.11,.055)
 if name.startswith('pupil'):color=(.009,.008,.006)
 if name.startswith('sclera'):color=(.83,.80,.72)
 m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=.60;mesh.materials.append(m);mats[name]=len(mesh.materials)-1
for p,n in zip(mesh.polygons,materials):p.material_index=mats[n];p.use_smooth=True
s=cr2path.read_text();actors={m.group(1):m.group(2) for m in re.finditer(r'(?ms)^actor (\w+):1\s*\n(.*?)(?=^actor |^figure |\Z)',s)}
def field(actor,name):
 a=re.search(r'(?m)^\s*'+name+r'\s+([^\n]+)',actors[actor]);return a.group(1).split()
def deltas(actor,name):
 b=re.search(r'(?ms)^\s*targetGeom '+re.escape(name)+r'\s*\n(.*?)(?=^\s*targetGeom |\Z)',actors[actor])
 if b is None:return {}
 b=b.group(1);m=re.search(r'numbDeltas\s+(\d+)',b);assert m and int(m.group(1))==len(groups[actor]),(actor,name)
 local=sorted(groups[actor]);out={}
 for i,x,y,z in re.findall(r'(?m)^\s*d\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)',b):
  out[local[int(i)]]=np.array([float(x),float(y),float(z)])
 return out
# Verify source actor-local order by bilateral lid/cheek locality; first-face ordering fails this check.
for name,side in [('UpperLidsDown_l',1),('UpperLidsDown_r',-1)]:
 d=deltas('head',name);top=sorted(d,key=lambda i:np.linalg.norm(d[i]),reverse=True)[:20]
 assert all(vs[i][0]*side>0 and .64<vs[i][1]<.67 for i in top),name
d=deltas('head','Smile');top=sorted(d,key=lambda i:np.linalg.norm(d[i]),reverse=True)[:20];assert all(.61<vs[i][1]<.64 for i in top)
mapping={'head':'head','neck':'neck_02','chest':'chest','lCollar':'shoulder_L','rCollar':'shoulder_R','lEye':'eye_L','rEye':'eye_R','jawLower':'jaw','jawUpper':'jaw_upper','tongue1':'tongue_base','tongue2':'tongue_tip'}
rigdata=bpy.data.armatures.new('Antonia partial Poser rig');rig=bpy.data.objects.new('AntoniaRig',rigdata);bpy.context.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for a,n in mapping.items():
 b=rigdata.edit_bones.new(n);b.head=coord(tuple(map(float,field(a,'origin'))));b.tail=coord(tuple(map(float,field(a,'endPoint'))))
 if (b.tail-b.head).length<.001:b.tail=b.head+Vector((0,0,.01))
for a,n in mapping.items():
 p=field(a,'parent')[0].split(':')[0]
 if p in mapping:rigdata.edit_bones[n].parent=rigdata.edit_bones[mapping[p]]
bpy.ops.object.mode_set(mode='OBJECT')
def weights(actor,name):
 m=re.search(r'(?ms)^\s*weightMap\s+'+re.escape(name)+r'\s*\{(.*?)\}',actors[actor])
 if not m:return {}
 b=m.group(1);assert int(re.search(r'numbVerts\s+(\d+)',b).group(1))==len(groups[actor]);local=sorted(groups[actor])
 return {local[int(i)]:float(w) for i,w in re.findall(r'(?m)^\s*v\s+(\d+)\s+(\S+)',b)}
jaw={};tongue={}
for a in ['head','neck','chest','jawLower']:
 for i,w in weights(a,'1659516468_2').items():jaw[i]=max(jaw.get(i,0),w)
for a in ['jawLower','tongue1']:
 for i,w in weights(a,'1663472454_0').items():tongue[i]=max(tongue.get(i,0),w)
vg={n:obj.vertex_groups.new(name=n) for n in mapping.values()};jaww=np.zeros(len(ids))
for j,i in enumerate(ids):
 if i in groups['lEye']:w={'eye_L':1}
 elif i in groups['rEye']:w={'eye_R':1}
 elif i in groups['tongue2']:w={'tongue_tip':1};jaww[j]=1
 elif i in groups['tongue1']:w={'tongue_base':1};jaww[j]=1
 else:
  base='head' if i in groups['head'] or i in groups['jawLower'] or i in groups['jawUpper'] else 'neck_02' if i in groups['neck'] else 'shoulder_L' if i in groups['lCollar'] else 'shoulder_R' if i in groups['rCollar'] else 'chest'
  q=min(1,max(0,jaw.get(i,0)));t=min(1,max(0,tongue.get(i,0)));jaww[j]=q
  w={base:(1-q)*(1-t),'jaw':q*(1-t),'tongue_base':t}
  if i in groups['jawUpper'] and i not in groups['head'] and i not in groups['jawLower']:w={'jaw_upper':1}
 for n,q in w.items():
  if q>1e-8:vg[n].add([j],q,'REPLACE')
 assert abs(sum(w.values())-1)<1e-6
obj.parent=rig;md=obj.modifiers.new('Partial source rig','ARMATURE');md.object=rig
base=np.array([v.co[:] for v in mesh.vertices]);obj.shape_key_add(name='Basis')
stats={}
def add(name,d):
 assert np.isfinite(d).all() and np.max(np.abs(d))>1e-7,name
 k=obj.shape_key_add(name=name,from_mix=False);k.data.foreach_set('co',(base+d).astype(np.float32).ravel());stats[name]={'affected_vertices':int(np.sum(np.linalg.norm(d,axis=1)>1e-7)),'max_mm':float(np.max(np.linalg.norm(d,axis=1))*1000)}
def morph(name,terms):
 d=np.zeros_like(base)
 for src,scale in terms:
  for i,q in deltas('head',src).items():
   if i in index:d[index[i]]+=np.array(coord(q))*scale
 add(name,d)
for name,terms in {
 'eyeBlinkLeft':[('UpperLidsDown_l',1),('LowerLidsUp_l',.35)],
 'eyeBlinkRight':[('UpperLidsDown_r',1),('LowerLidsUp_r',.35)],
 'mouthSmileLeft':[('Smile_l',1)],'mouthSmileRight':[('Smile_r',1)],
 'mouthFrown':[('Frown',1)],'mouthPucker':[('Narrow',1)],
 'browInnerUp':[('BrowsMidUp',1)],'browDown':[('BrowsDown',1)],
 'eyeSquint':[('Squint',1)],'mouthUpperUp':[('LipUpperUp',1)],'mouthLowerDown':[('LipLowerDown',1)]
}.items():morph(name,terms)
# Bake a jaw opening from the source joint X map, source joint origin, bounded 12-degree rotation.
pivot=Vector(coord(tuple(map(float,field('jawLower','origin')))));q=Quaternion((1,0,0),math.radians(12))
d=np.array([(pivot+q@(Vector(p)-pivot)-Vector(p))[: ] for p in base])*jaww[:,None]
# Choose direction that lowers the front lower lip in Z.
if np.mean(d[(base[:,1]<-.04)&(jaww>.3),2])>0:d=np.array([(pivot+q.inverted()@(Vector(p)-pivot)-Vector(p))[:] for p in base])*jaww[:,None]
add('jawOpen',d)
# Verify nonzero actual bone motion, separate from morph driver.
def evalpos():
 e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();a=np.array([v.co[:] for v in m.vertices]);e.to_mesh_clear();return a
before=evalpos();b=rig.pose.bones['jaw'];b.rotation_mode='QUATERNION';b.rotation_quaternion=Quaternion(b.bone.matrix_local.to_quaternion().inverted()@Vector((1,0,0)),math.radians(8));bpy.context.view_layer.update();after=evalpos();b.rotation_quaternion=(1,0,0,0);bpy.context.view_layer.update()
movement=float(np.max(np.linalg.norm(after-before,axis=1))*1000);assert movement>1
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_yup=True,export_morph=True,export_skins=True)
report={'status':'experimental_partial_rig','source_obj_sha256':hashlib.sha256(objpath.read_bytes()).hexdigest(),'source_cr2_sha256':hashlib.sha256(cr2path.read_bytes()).hexdigest(),'asset_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'triangles':sum(len(p.vertices)-2 for p in mesh.polygons),'bones':list(mapping.values()),'morphs':stats,'jaw_bone_8deg_max_mm':movement,'limitations':'Sorted group index mapping verified by lid laterality and mouth locality; rigid group fallback, jaw/tongue X weights only, no full Poser axis weight map/JCM parity. No 14 viseme mapping.'}
out.with_suffix('.json').write_text(json.dumps(report,indent=2));print('RIG',json.dumps(report))
