"""Private-only original Toni material presets using glTF KHR_materials_variants.
Keep original source-resolution JPEG files; derived alpha and specular maps adapted for glTF.
Never add the private GLB or source texture archive to APK or public repository."""
import pathlib,struct,json,copy,subprocess,hashlib,itertools,collections,re
import sys
src,root=map(lambda p:pathlib.Path(p).resolve(),sys.argv[1:]);source=root/'antonia-full.glb'
files={p.name:p for p in (root/'toni-source/Runtime/Textures/!SaintFox/ToniPolygon').glob('*.jpg')}
raw=source.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);size,tag=struct.unpack_from('<II',raw,20+n);assert tag==0x004e4942
bin=bytearray(raw[28+n:28+n+size])
def add_image(name,p,mime):
 data=p.read_bytes()
 while len(bin)%4:bin.append(0)
 view=len(g['bufferViews']);g['bufferViews'].append({'buffer':0,'byteOffset':len(bin),'byteLength':len(data)});bin.extend(data)
 ii=len(g['images']);g['images'].append({'name':name,'mimeType':mime,'bufferView':view})
 ti=len(g['textures']);g['textures'].append({'sampler':0,'source':ii});return ti
# Use exact source bytes for all diffuse presets, reuse existing texture where its image name matches.
cache={}
for i,t in enumerate(g['textures']):
 im=g['images'][t['source']];name=im.get('name','')+'.jpg'
 if name in files and im['mimeType']=='image/jpeg':
  b=g['bufferViews'][im['bufferView']];payload=bin[b['byteOffset']:b['byteOffset']+b['byteLength']]
  if payload==files[name].read_bytes():cache[name]=i
def image(name):
 if name not in cache:cache[name]=add_image(name,files[name],'image/jpeg')
 return cache[name]
def alpha(name):
 key='alpha:'+name
 if key not in cache:
  p=root/(name+'.rgba.png')
  subprocess.run(['convert',str(files[name]),'-colorspace','gray','-alpha','copy','-channel','RGB','-evaluate','set','100%','+channel','PNG32:'+str(p)],check=True)
  cache[key]=add_image(name+' alpha',p,'image/png')
 return cache[key]
def parse_preset(path):
 s=path.read_text();o={}
 for m in re.finditer(r'(?ms)^\tmaterial (\S+)\s*\n(.*?)(?=^\tmaterial |\Z)',s):
  n,b=m.groups();d={}
  for k in ('textureMap','transparencyMap'):
   r=re.search(r'(?m)^\s*'+k+r'\s+"([^"]+)"',b)
   if r:d[k]=r.group(1).split(':')[-1]
  o[n]=d
 return o
materials=next(src.rglob('ToniBaseNatural.mc6')).parent
skin={p.stem.replace('ToniBase',''):parse_preset(p) for p in materials.glob('ToniBase*.mc6')}
eyes={p.stem.replace('ToniEyes',''):parse_preset(p) for p in materials.glob('ToniEyes*.mc6')}
lashes={p.stem.replace('ToniLashes',''):parse_preset(p) for p in materials.glob('ToniLashes*.mc6')}
assert len(skin)==2 and len(eyes)==9 and len(lashes)==3
# Spec maps represent legacy specular intensity, not roughness. Use glTF specular texture alpha.
specnames={'skin_HEAD':'ToniPHEAD_SPEC.jpg','lacrimals':'ToniPHEAD_SPEC.jpg','lips':'ToniPLIPS_SPEC.jpg','skin_BODY':'ToniPBODY_SPEC.jpg','skin_ARMS':'ToniPARMS_SPEC.jpg','skin_LEGS':'ToniPLEGS_SPEC.jpg'}
def spec(name):
 key='spec:'+name
 if key not in cache:cache[key]=alpha(name)
 return cache[key]
for m in g['materials']:
 if m['name'] in specnames:
  m.setdefault('extensions',{})['KHR_materials_specular']={'specularFactor':.65,'specularTexture':{'index':spec(specnames[m['name']])}}
 if m['name']=='lashes':m['alphaMode']='MASK';m['alphaCutoff']=.35
# Include three brow alternatives for both skin types; original default remains first.
brows={'Original':{'Natural':'ToniPHead.jpg','Tattoo':'ToniPHEAD_tattoo.jpg'},'Symmetric':{'Natural':'ToniPHeadBrowsSym.jpg','Tattoo':'ToniPHeadBrowsSymtattoo.jpg'},'No brows':{'Natural':'ToniPHeadNoBrows.jpg','Tattoo':'ToniPHeadNoBrowstattoo.jpg'}}
brow_normals={k:add_image(n,root/(n+".png"),"image/png") for k,n in [("Symmetric","ToniPHeadBrowsSymBUMP_normal"),("No brows","ToniPHeadNoBrowsBUMP_normal")]}
combos=list(itertools.product(sorted(skin),brows,sorted(eyes),sorted(lashes)))
variants=[{'name':' / '.join(c)} for c in combos]
g.setdefault('extensions',{})['KHR_materials_variants']={'variants':variants}
for key in ('KHR_materials_variants','KHR_materials_specular'):
 if key not in g.setdefault('extensionsUsed',[]):g['extensionsUsed'].append(key)
orig=copy.deepcopy(g['materials']);material_cache={}
for i,m in enumerate(orig):
 name=m['name'];groups=collections.defaultdict(list)
 for vi,(sk,br,eye,lash) in enumerate(combos):
  d=skin[sk].get(name,{})
  if name in eyes[eye]:d={**d,**eyes[eye][name]}
  if name in lashes[lash]:d={**d,**lashes[lash][name]}
  color=d.get('textureMap')
  if name in ('skin_HEAD','lips','lacrimals'):color=brows[br][sk]
  if name=='lashes' and d.get('transparencyMap'):ti=alpha(d['transparencyMap'])
  elif color:ti=image(color)
  else:ti=None
  if ti is None:mi=i
  else:
   nt=brow_normals.get(br) if name in ('skin_HEAD','lips','lacrimals') else None
   key=(i,ti,nt)
   if key not in material_cache:
    v=copy.deepcopy(m);v['name']=name+' preset '+str(ti);v.setdefault('pbrMetallicRoughness',{})['baseColorTexture']={'index':ti}
    if nt is not None:v['normalTexture']={'index':nt,'scale':.45}
    material_cache[key]=len(g['materials']);g['materials'].append(v)
   mi=material_cache[key]
  groups[mi].append(vi)
 for mesh in g['meshes']:
  for p in mesh['primitives']:
   if p.get('material')==i:p.setdefault('extensions',{})['KHR_materials_variants']={'mappings':[{'material':mi,'variants':vs} for mi,vs in groups.items()]}
# Preserve original glTF metadata and private attribution.
g['asset'].setdefault('extras',{}).update({'source':'https://github.com/odf/Antonia.Polygon-1.3/tree/60a51b7fdca907e38c71b683b8f3da557cc64d30','figure_attribution':'Olaf Delgado-Friedrichs and contributors CC BY 3.0','textures':'SaintFox and Digital-Lion; local render only, not for redistribution','conversion':'base geometry complete; source morphs plus aliases; normalized skinning approximation'})
while len(bin)%4:bin.append(0)
g['buffers'][0]['byteLength']=len(bin)
js=json.dumps(g,separators=(',',':')).encode();js+=b' '*((-len(js))%4)
out=root/'antonia-full-textured.glb';out.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(bin))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(bin),0x004e4942)+bin)
r={'variant_count':len(combos),'skin_presets':list(skin),'eye_presets':list(eyes),'lash_presets':list(lashes),'brow_presets':list(brows),'images':len(g['images']),'materials':len(g['materials']),'bytes':out.stat().st_size,'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'default_variant':variants.index({'name':'Natural / Original / Brown / Default'}),'original_source_image_names':sorted(files),'limitations':'Original textures retained; legacy VSS/FireFly/SuperFly node graphs, bump/spec conversion and light presets not exact. Alternate brow bump maps are used through derived 2K tangent normals. Source light probes retained separately.'}
(root/'variants-report.json').write_text(json.dumps(r,indent=2));print('VARIANTS',r)
