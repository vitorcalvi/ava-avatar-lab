"""Private source-faithful Antonia 1.3 glTF conversion. No crop/decimation.
Original CR2, OBJ, and Toni texture archive retained locally. Poser-specific
axis maps, joint-driver evaluation and procedural materials are not exactly glTF."""
import bpy,numpy as np,math,pathlib,re,json,hashlib,collections,zipfile
from mathutils import Vector,Quaternion
import sys
src,root=map(lambda p:pathlib.Path(p).resolve(),sys.argv[sys.argv.index('--')+1:])
root.mkdir(parents=True,exist_ok=True)
objpath=next(src.rglob('*.obj'));cr2path=next(src.rglob('*.cr2'));archive=next(src.rglob('*.zip'))
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
v=[];uv=[];polys=[];groups=collections.defaultdict(set);mat=actor=''
for line in objpath.open():
 a=line.split()
 if not a:continue
 if a[0]=='v':v.append(tuple(map(float,a[1:4])))
 elif a[0]=='vt':uv.append(tuple(map(float,a[1:3])))
 elif a[0]=='g':actor=a[1]
 elif a[0]=='usemtl':mat=a[1]
 elif a[0]=='f':
  q=[x.split('/') for x in a[1:]];ids=[int(x[0])-1 for x in q];us=[int(x[1])-1 for x in q]
  polys.append((actor,mat,ids,us));groups[actor].update(ids)
local={a:sorted(x) for a,x in groups.items()}
def coord(p):return (p[0]*2.4,-p[2]*2.4,p[1]*2.4)
base=np.array([coord(p) for p in v],np.float64)
s=cr2path.read_text();actors={m.group(1):m.group(2) for m in re.finditer(r'(?ms)^actor (\w+):1\s*\n(.*?)(?=^actor |^figure |\Z)',s)}
def field(a,k,default=None):
 m=re.search(r'(?m)^\t'+k+r'\s+([^\n]+)',actors[a]);return m.group(1).split() if m else default
def channels(a):
 return [(m.group(1),m.group(2).strip(),m.group(3)) for m in re.finditer(r'(?ms)^\t\t(targetGeom|joint[XYZ]|twist[XYZ]|rotate[XYZ]|translate[XYZ]|valueParm) ([^\n]+)\n(.*?)(?=^\t\t\S|\Z)',actors[a])]
rename={'BODY':'root','neck':'neck_02','lCollar':'shoulder_L','rCollar':'shoulder_R','lEye':'eye_L','rEye':'eye_R','jawLower':'jaw','jawUpper':'jaw_upper','tongue1':'tongue_base','tongue2':'tongue_tip'}
bn=lambda a:rename.get(a,a)
boneactors=[a for a in actors if a=='BODY' or (a in groups and field(a,'origin') and field(a,'endPoint'))]
rigdata=bpy.data.armatures.new('Antonia original actor hierarchy');rig=bpy.data.objects.new('Antonia13_Rig',rigdata);bpy.context.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for a in boneactors:
 b=rigdata.edit_bones.new(bn(a));b.head=coord(tuple(map(float,field(a,'origin'))));b.tail=coord(tuple(map(float,field(a,'endPoint'))))
 if (b.tail-b.head).length<.001:b.tail=b.head+Vector((0,0,.01))
for a in boneactors:
 p=field(a,'parent',['BODY:1'])[0].split(':')[0]
 if p in boneactors and p!=a:rigdata.edit_bones[bn(a)].parent=rigdata.edit_bones[bn(p)]
bpy.ops.object.mode_set(mode='OBJECT')
# Source weight maps collected by map ID, actor-local sorted OBJ indices.
maps=collections.defaultdict(dict);map_count=0;bad_maps=[]
for a in groups:
 for m in re.finditer(r'(?ms)^\tweightMap\s+(\S+)\s*\{(.*?)\}',actors[a]):
  n,b=m.groups();num=re.search(r'numbVerts\s+(\d+)',b)
  if not num or int(num.group(1))!=len(local[a]):bad_maps.append([a,n]);continue
  map_count+=1
  for i,w in re.findall(r'(?m)^\s*v\s+(\d+)\s+(\S+)',b):
   idx=local[a][int(i)];maps[n][idx]=max(maps[n].get(idx,0),float(w))
# Axis-specific source map conversion: mean of available own-axis maps; retain all source maps in CR2.
bm={}
for a in boneactors:
 ids=[]
 for kind,n,b in channels(a):
  if kind.startswith(('joint','twist')) and n in ('jointx','jointy','jointz','twistx','twisty','twistz'):
   ids.extend(x for x in re.findall(r'mapname\s+(\S+)',b) if x in maps)
 if ids:bm[a]=sorted(set(ids))
weight=np.zeros((len(v),len(boneactors)),np.float32);ix={a:i for i,a in enumerate(boneactors)}
# Base actor membership, then local mapped influences; shared vertex base is common ancestor if possible.
owner=collections.defaultdict(list)
for a,ids in groups.items():
 for i in ids:owner[i].append(a)
def depth(a):
 p=field(a,'parent',['BODY:1'])[0].split(':')[0];return 0 if a=='BODY' or p==a or p not in boneactors else 1+depth(p)
for i,owners in owner.items():
 a=min(owners,key=depth);weight[i,ix[a]]=1
for a,ids in sorted(bm.items(),key=lambda z:depth(z[0])):
 union=set().union(*(maps[n].keys() for n in ids));j=ix[a]
 for i in union:
  w=float(np.clip(sum(maps[n].get(i,0) for n in ids)/len(ids),0,1))
  if w>0:
   weight[i]*=1-w;weight[i,j]+=w
for i in range(len(v)):
 if weight[i].sum()<=0:weight[i,ix['BODY']]=1
 # preserve four strongest weights supported by portable glTF.
 weight[i,np.argsort(weight[i])[:-4]]=0;weight[i]/=weight[i].sum()
# All nonempty original level-0 deltas. Keep same-name corrections aggregated across actors;
# shared vertices use average of supplied nonzero entries, no face-order guesses.
raw={};counts={};targets=[];zero=[];skipped=[];drivers=[]
for a in boneactors:
 for kind,n,b in channels(a):
  if kind!='targetGeom':continue
  b0=b.split('targetExtendedInfo')[0]
  ds=re.findall(r'(?m)^\s*d\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)',b0)
  if not ds:zero.append([a,n]);continue
  num=re.search(r'numbDeltas\s+(\d+)',b0)
  if a not in local or not num or int(num.group(1))!=len(local[a]):skipped.append([a,n,len(ds)]);continue
  d=raw.setdefault(n,np.zeros_like(base));c=counts.setdefault(n,np.zeros(len(v),np.int32))
  for i,x,y,z in ds:
   i=local[a][int(i)];d[i]+=coord((float(x),float(y),float(z)));c[i]+=1
  targets.append([a,n,len(ds)])
  if 'valueOp' in b0:drivers.append([a,n])
for n,d in raw.items():d/=np.maximum(1,counts[n])[:,None]
# Explicit familiar lab aliases; originals remain accessible by their source names.
def blend(terms):return sum((raw[n]*w for n,w in terms),np.zeros_like(base))
aliases={'eyeBlinkLeft':[('UpperLidsDown_l',.85),('LowerLidsUp_l',.35)],'eyeBlinkRight':[('UpperLidsDown_r',.85),('LowerLidsUp_r',.35)],'mouthSmileLeft':[('Smile_l',1)],'mouthSmileRight':[('Smile_r',1)],'mouthPucker':[('Narrow',1)],'mouthFrown':[('Frown',1)],'browInnerUp':[('BrowsMidUp',1)],'browDown':[('BrowsDown',1)],'eyeSquint':[('Squint',1)]}
for n,terms in aliases.items():raw[n]=blend(terms)
# Jaw opening uses source joint X weight map; exact source geometry retained.
pivot=Vector(coord(tuple(map(float,field('jawLower','origin')))));q=Quaternion((1,0,0),math.radians(12));jw=np.array([maps.get('1659516468_2',{}).get(i,1 if i in groups['jawLower'] or i in groups['tongue1'] or i in groups['tongue2'] else 0) for i in range(len(v))])
d=np.array([(pivot+q@(Vector(p)-pivot)-Vector(p))[:] for p in base])*jw[:,None]
if np.mean(d[(base[:,1]<-.04)&(jw>.3),2])>0:d=np.array([(pivot+q.inverted()@(Vector(p)-pivot)-Vector(p))[:] for p in base])*jw[:,None]
raw['jawOpen']=d
# Source master-control endpoint sampling. Preserve all original raw targets.
from mathutils import Euler,Matrix
source_unique_count=len(raw)-len(aliases)-1
def channel_field(block,k,default=None):
 m=re.search(r'(?m)^\s*'+k+r'\s+([^\n]+)',block);return m.group(1).strip() if m else default
def ops(block):
 out=[]
 for op,fig,srcn,parm,rest in re.findall(r'(?ms)^\s*(valueOp\w+)\s*\n\s*([^\n]+)\n\s*(\w+:1)\s*\n\s*([^\n]+)\n(.*?)(?=^\s*valueOp|^\s*indexes |^\t\t\t\}|\Z)',block.split('targetExtendedInfo')[0]):
  st=float(channel_field(rest,'strength','1'));keys2=sorted([(float(x),float(y)) for x,y in re.findall(r'valueKey\s+(\S+)\s+(\S+)',rest)])
  if srcn=='BODY:1' and op in ('valueOpKey','valueOpDeltaAdd'):out.append((op,parm.strip(),st,keys2))
 return out
body={}
for kind,n,b in channels('BODY'):
 if kind=='targetGeom' and n not in body:body[n]=b
master_names=[n for n,b in body.items() if not n.startswith('JCM') and channel_field(b,'forceLimits')=='1' and channel_field(b,'hidden')=='0']
def coeff(o,x):
 kind,n,st,ks=o
 if kind=='valueOpDeltaAdd':return st*x
 if not ks:return 0
 return st*(float(np.interp(x,[k[0] for k in ks],[k[1] for k in ks]))-float(np.interp(0,[k[0] for k in ks],[k[1] for k in ks])))
def bodyval(n,master,value,seen=()):
 if n==master:return value
 if n in seen or n not in body:return 0
 return sum(coeff(o,bodyval(o[1],master,value,seen+(n,))) for o in ops(body[n]))
source_blocks=[];transform_blocks=[]
for a in boneactors:
 if a=='BODY':continue
 for kind,n,b in channels(a):
  if kind=='targetGeom':
   b0=b.split('targetExtendedInfo')[0]
   ds=re.findall(r'(?m)^\s*d\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)',b0)
   if not ds or a not in local or n not in counts:continue
   ids=np.array([local[a][int(i)] for i,*_ in ds]);d=np.array([coord(tuple(map(float,q))) for i,*q in ds]);d/=np.maximum(1,counts[n][ids])[:,None]
   source_blocks.append((a,n,ids,d,ops(b0)))
  elif kind.startswith(('rotate','translate')):
   op=ops(b)
   if op:transform_blocks.append((a,kind,op))
# Pose source-driven actor rotations/translation using CR2 Euler orientation, converted to Blender axes.
# This is an explicit glTF approximation, not the Poser axis-specific deformer.
C=Matrix(((1,0,0),(0,0,-1),(0,1,0)))
def baked(master,val):
 d=np.zeros_like(base)
 for a,n,ids,dd,op in source_blocks:
  k=sum(coeff(o,bodyval(o[1],master,val)) for o in op)
  if k:np.add.at(d,ids,dd*k)
 rotations=collections.defaultdict(lambda:[0.,0.,0.]);trans=collections.defaultdict(lambda:[0.,0.,0.])
 for a,kind,op in transform_blocks:
  k=sum(coeff(o,bodyval(o[1],master,val)) for o in op)
  axis='XYZ'.index(kind[-1]);(rotations if kind.startswith('rotate') else trans)[a][axis]+=k
 if not any(abs(x)>1e-10 for row in list(rotations.values())+list(trans.values()) for x in row):return d
 for a in boneactors:
  b=rig.pose.bones[bn(a)];b.rotation_mode='QUATERNION';b.rotation_quaternion=(1,0,0,0);b.location=(0,0,0)
  rr=rotations[a];tt=trans[a]
  if max(map(abs,rr+tt))<1e-10:continue
  orient=Euler(tuple(math.radians(float(x)) for x in field(a,'orientation',[0,0,0])),'XYZ').to_matrix()
  sourceR=orient@Euler(tuple(math.radians(x) for x in rr),'XYZ').to_matrix()@orient.inverted()
  worldR=C@sourceR@C.inverted()
  q=b.bone.matrix_local.to_3x3();b.rotation_quaternion=(q.inverted()@worldR@q).to_quaternion()
  b.location=q.inverted()@Vector(coord(tt))
 bpy.context.view_layer.update()
 p=base+d;out=np.zeros_like(p)
 for j,a in enumerate(boneactors):
  ids=np.flatnonzero(weight[:,j]>1e-8)
  if not len(ids):continue
  b=rig.pose.bones[bn(a)];M=np.array(b.matrix@b.bone.matrix_local.inverted(),np.float64)
  out[ids]+=(p[ids]@M[:3,:3].T+M[:3,3])*weight[ids,j,None]
 for b in rig.pose.bones:b.rotation_quaternion=(1,0,0,0);b.location=(0,0,0)
 bpy.context.view_layer.update()
 d=out-base;d[np.linalg.norm(d,axis=1)<1e-6]=0
 return d
master_report={};unrepresented=[]
for n in master_names:
 b=body[n];ends=[]
 for val in [float(channel_field(b,'min','0')),float(channel_field(b,'max','1'))]:
  if abs(val)<1e-8:continue
  d=baked(n,val)
  if np.max(abs(d))<1e-7:continue
  label='Control '+n+' '+('%+g'%val);raw[label]=d;ends.append({'name':label,'source_value':val,'max_displacement_mm':float(np.linalg.norm(d,axis=1).max()*1000)})
 if ends:master_report[n]=ends
 else:unrepresented.append(n)
print('SOURCE_MASTERS',len(master_names),len(master_report),sum(len(x) for x in master_report.values()),unrepresented,flush=True)
(root/'master-controls.json').write_text(json.dumps({'source_master_count':len(master_names),'geometric_controls':master_report,'not_represented':unrepresented,'method':'sample endpoints of direct BODY valueOpKey/valueOpDeltaAdd source morph and skeletal curves, including intermediate BODY controls; linear glTF morph interpolation; no automatic Poser joint corrective driver evaluation'},indent=2))

# Original material library references; extract original ZIP only into this private workspace.
tex=root/'toni-source';tex.mkdir(exist_ok=True)
with zipfile.ZipFile(archive) as z:
 for info in z.infolist():
  p=pathlib.PurePosixPath(info.filename)
  if info.is_dir():continue
  assert not p.is_absolute() and '..' not in p.parts
  z.extract(info,tex)
images={p.name:p for p in tex.rglob('*.jpg') if 'Textures' in p.parts}
mc=next(src.rglob('ToniBaseNatural.mc6')).read_text()
materialdefs={}
for mm in re.finditer(r'(?ms)^\tmaterial (\S+)\s*\n(.*?)(?=^\tmaterial |\Z)',mc):
 n,b=mm.groups();d={}
 for k in ('textureMap','bumpMap','transparencyMap'):
  q=re.search(r'(?m)^\s*'+k+r'\s+"([^"]+)"',b)
  if q:d[k]=q.group(1).split(':')[-1]
 materialdefs[n]=d
mats={};imcache={};normalcache={}
def load(n,non=False):
 key=(n,non)
 if key not in imcache:
  i=bpy.data.images.load(str(images[n]),check_existing=False);i.name=n
  if non:i.colorspace_settings.name='Non-Color'
  imcache[key]=i
 return imcache[key]
def texnode(nt,im):
 t=nt.nodes.new('ShaderNodeTexImage');t.image=im;return t
def normal(n):
 if n in normalcache:return normalcache[n]
 im=load(n,True);w,h=im.size;a=np.empty(w*h*4,np.float32);im.pixels.foreach_get(a);a=a.reshape(h,w,4)[::max(1,h//2048),::max(1,w//2048),0]
 gx=(np.roll(a,-1,1)-np.roll(a,1,1))*.6;gy=(np.roll(a,-1,0)-np.roll(a,1,0))*.6
 b=np.stack([-gx,-gy,np.ones_like(gx)],2);b/=np.linalg.norm(b,axis=2)[:,:,None]
 c=np.ones((*b.shape[:2],4),np.float32);c[:,:,:3]=b*.5+.5
 i=bpy.data.images.new(n.replace('.jpg','_normal'),width=b.shape[1],height=b.shape[0]);i.colorspace_settings.name='Non-Color';i.pixels.foreach_set(c.ravel());i.filepath_raw=str(root/(i.name+'.png'));i.file_format='PNG';i.save();i.pack();normalcache[n]=i;return i
for n in sorted({p[1] for p in polys}):
 ma=bpy.data.materials.new(n);ma.use_nodes=True;nt=ma.node_tree;bs=nt.nodes.get('Principled BSDF');d=materialdefs.get(n,{})
 bs.inputs['Base Color'].default_value=(.55,.34,.24,1);bs.inputs['Roughness'].default_value=.58
 if 'textureMap' in d:nt.links.new(texnode(nt,load(d['textureMap'])).outputs['Color'],bs.inputs['Base Color']);bs.inputs['Base Color'].default_value=(1,1,1,1)
 if 'bumpMap' in d:
  no=nt.nodes.new('ShaderNodeNormalMap');no.inputs['Strength'].default_value=.45;nt.links.new(texnode(nt,normal(d['bumpMap'])).outputs['Color'],no.inputs['Color']);nt.links.new(no.outputs['Normal'],bs.inputs['Normal'])
 if n.startswith('cornea'):
  # transparent optical shell retained, glTF alpha approximation instead of opaque transmission.
  bs.inputs['Base Color'].default_value=(.98,.98,.98,1);bs.inputs['Alpha'].default_value=.035;bs.inputs['Roughness'].default_value=.08;bs.inputs['Coat Weight'].default_value=.2;ma.surface_render_method='DITHERED'
 if n.startswith(('iris','pupil','sclera')):bs.inputs['Roughness'].default_value=.27;bs.inputs['Coat Weight'].default_value=.2
 if n=='lashes':
  bs.inputs['Base Color'].default_value=(.025,.016,.010,1);nt.links.new(texnode(nt,load(d['transparencyMap'],True)).outputs['Color'],bs.inputs['Alpha']);ma.surface_render_method='DITHERED'
 if n=='lips':bs.inputs['Roughness'].default_value=.42
 mats[n]=ma
# Partition only by contiguous actor region for bounded morph buffers. No triangle removed.
def region(a):
 if a in ('head','lEye','rEye','jawLower','jawUpper','tongue1','tongue2','neck'):return 'Head'
 if a in ('waist','hip','abdomen','chest','lCollar','rCollar'):return 'Torso'
 if a.startswith(('lThigh','lShin','lFoot','lInstep','lToe','lBigToe')):return 'Leg_L'
 if a.startswith(('rThigh','rShin','rFoot','rInstep','rToe','rBigToe')):return 'Leg_R'
 return 'Arm_L' if a.startswith('l') else 'Arm_R'
regions=collections.defaultdict(list)
for p in polys:regions[region(p[0])].append(p)
report_parts={}
for name,ps in regions.items():
 ids=sorted({i for _,_,f,_ in ps for i in f});index={i:j for j,i in enumerate(ids)}
 me=bpy.data.meshes.new('Antonia13_'+name);me.from_pydata(base[ids].tolist(),[],[[index[i] for i in f] for _,_,f,_ in ps]);me.update()
 ob=bpy.data.objects.new(me.name,me);bpy.context.collection.objects.link(ob)
 names=sorted({p[1] for p in ps});mi={n:j for j,n in enumerate(names)}
 for n in names:me.materials.append(mats[n])
 layer=me.uv_layers.new(name='Original UV')
 for p,(_,n,f,us) in zip(me.polygons,ps):
  p.material_index=mi[n];p.use_smooth=True
  tile=math.floor(sum(uv[u][0] for u in us)/len(us)+1e-8)
  for li,u in zip(p.loop_indices,us):layer.data[li].uv=(uv[u][0]-tile,uv[u][1])
 for j,a in enumerate(boneactors):
  g=ob.vertex_groups.new(name=bn(a))
  for i in np.flatnonzero(weight[ids,j]>1e-8):g.add([int(i)],float(weight[ids[i],j]),'REPLACE')
 ob.parent=rig;md=ob.modifiers.new('Source maps normalized glTF approximation','ARMATURE');md.object=rig
 ob.shape_key_add(name='Basis');used=[]
 for n,d in raw.items():
  if np.max(abs(d[ids]))<=1e-10:continue
  k=ob.shape_key_add(name=n,from_mix=False);k.data.foreach_set('co',(base[ids]+d[ids]).astype(np.float32).ravel());k.slider_min=-1;k.slider_max=1;used.append(n)
 report_parts[name]={'vertices':len(ids),'faces':len(ps),'triangles':sum(len(f)-2 for _,_,f,_ in ps),'targets':used}
# Preserve source full mesh, UVs and original topology; no subdivision baked. Source files remain available.
out=root/'antonia-full.glb';bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(root/'antonia-full.blend'))
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_yup=True,export_morph=True,export_morph_normal=False,export_skins=True,export_image_format='AUTO')
r={'status':'full_base_geometry_source_morphs_gltf_approximation','source_commit':'60a51b7fdca907e38c71b683b8f3da557cc64d30','source_vertices':len(v),'source_faces':len(polys),'source_triangles':sum(len(f)-2 for _,_,f,_ in polys),'bones':boneactors,'source_nonempty_target_blocks':targets,'source_unique_nonzero_names':source_unique_count,'aliases':list(aliases)+['jawOpen'],'master_controls':master_report,'empty_or_driver_only_blocks':len(zero),'skipped_target_blocks':skipped,'source_map_blocks':map_count,'invalid_map_blocks':bad_maps,'axis_map_bones':bm,'max_weight_error':float(np.max(abs(weight.sum(1)-1))),'parts':report_parts,'materials':materialdefs,'available_source_texture_files':sorted(images),'source_archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'asset_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'limitations':['Poser axis-specific weights reduced to normalized top four','Poser JCM automatic driver graph and material node graphs not reproduced','original base-level geometry and morphs retained; no subdivision-level delta evaluation','local Toni texture usage only']}
(root/'import-report.json').write_text(json.dumps(r,indent=2));print('FULL',len(v),len(polys),r['source_triangles'],len(boneactors),len(raw),len(targets),len(skipped),map_count,len(bad_maps),out.stat().st_size)
