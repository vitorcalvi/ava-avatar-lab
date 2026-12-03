"""Generate tangent-space normals from the two original alternate brow bump maps."""
import bpy,numpy as np,pathlib
import sys
root=pathlib.Path(sys.argv[sys.argv.index('--')+1]).resolve();tex=root/'toni-source/Runtime/Textures/!SaintFox/ToniPolygon'
for n in ('ToniPHeadBrowsSymBUMP','ToniPHeadNoBrowsBUMP'):
 im=bpy.data.images.load(str(tex/(n+'.jpg')));im.colorspace_settings.name='Non-Color';w,h=im.size;a=np.empty(w*h*4,np.float32);im.pixels.foreach_get(a);a=a.reshape(h,w,4)[::2,::2,0]
 gx=(np.roll(a,-1,1)-np.roll(a,1,1))*.6;gy=(np.roll(a,-1,0)-np.roll(a,1,0))*.6
 b=np.stack([-gx,-gy,np.ones_like(gx)],2);b/=np.linalg.norm(b,axis=2)[:,:,None]
 c=np.ones((*b.shape[:2],4),np.float32);c[:,:,:3]=b*.5+.5
 i=bpy.data.images.new(n+'_normal',width=b.shape[1],height=b.shape[0]);i.colorspace_settings.name='Non-Color';i.pixels.foreach_set(c.ravel());i.filepath_raw=str(root/(i.name+'.png'));i.file_format='PNG';i.save()
 print(n,b.shape)
