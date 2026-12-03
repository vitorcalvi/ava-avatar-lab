"""Audit the full private reference export without publishing texture payloads."""
import json,struct,pathlib,sys,hashlib,math
root=pathlib.Path(sys.argv[1]).resolve();p=root/'antonia-full-textured.glb'
b=p.read_bytes();magic,version,length=struct.unpack_from('<4sII',b);assert magic==b'glTF' and version==2 and length==len(b)
n,t=struct.unpack_from('<II',b,12);assert t==0x4e4f534a;g=json.loads(b[20:20+n]);size,tag=struct.unpack_from('<II',b,20+n);assert tag==0x004e4942
bin=b[28+n:28+n+size];assert len(bin)==size
for v in g['bufferViews']:assert v.get('byteOffset',0)+v['byteLength']<=len(bin)
def extent(a):
 return max(abs(float(x)) for x in a.get('min',[0])+a.get('max',[0]))
targets=set();nz=set();tris=0;primitives=0;variant_count=len(g['extensions']['KHR_materials_variants']['variants'])
for m in g['meshes']:
 names=m['extras']['targetNames'];targets.update(names)
 for p0 in m['primitives']:
  primitives+=1;tris+=g['accessors'][p0['indices']]['count']//3
  assert len(names)==len(p0['targets'])
  for name,target in zip(names,p0['targets']):
   a=g['accessors'][target['POSITION']]
   assert all(math.isfinite(x) for x in a.get('min',[])+a.get('max',[]))
   if extent(a)>1e-10:nz.add(name)
  idx=[i for v in p0['extensions']['KHR_materials_variants']['mappings'] for i in v['variants']]
  assert sorted(idx)==list(range(variant_count))
assert targets==nz,(targets-nz)
r=json.loads((root/'import-report.json').read_text());assert len(r['source_nonempty_target_blocks'])==148 and not r['skipped_target_blocks'];assert r['source_unique_nonzero_names']==73
assert tris==r['source_triangles']==77552 and len(g['skins'][0]['joints'])==65 and len(targets)==136 and variant_count==162
assert all(im['mimeType'] in ('image/png','image/jpeg') for im in g['images'])
out={'source_vertices':r['source_vertices'],'triangles':tris,'joints':65,'source_nonempty_target_blocks':148,'source_unique_targets':73,'nonzero_morph_names':len(nz),'master_endpoints':sum(len(v) for v in r['master_controls'].values()),'variants':variant_count,'variant_mapping_verified_primitives':primitives,'images':len(g['images']),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'weight_sum_max_error':r['max_weight_error'],'source_texture_license':'private render only; not included in APK'}
(root/'audit-final.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
