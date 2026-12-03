package io.github.vitorcalvi.avaavatarlab;

import android.content.Context;
import android.graphics.Color;
import android.os.Build;
import android.util.Log;
import android.view.Choreographer;
import android.view.Surface;
import android.view.SurfaceView;
import com.google.android.filament.*;
import com.google.android.filament.android.UiHelper;
import com.google.android.filament.gltfio.*;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.security.MessageDigest;
import java.util.*;

public final class LabPortrait implements AutoCloseable, UiHelper.RendererCallback {
    public interface Listener { void onReady(String info); void onError(String reason); }
    private static final String TAG="AvaAvatarLab";
    private String loadedSha; private boolean staticReference,partialReference;
    public boolean isStaticReference(){return staticReference;}
    public boolean isPartialReference(){return partialReference;}
    private static final int MAX_BYTES=96*1024*1024;
    private double yaw=0,zoom=1; private boolean fullBody; private String[] variants=new String[0]; private int selectedVariant=-1; private final Map<String,Integer> sourceJoints=new TreeMap<>(); private final Map<String,float[]> sourceRest=new HashMap<>();
    private static String heroBone(String name){switch(name){case "Head":return "head";case "Neck":return "neck_02";case "Spine2":return "chest";case "LeftShoulder":return "shoulder_L";case "RightShoulder":return "shoulder_R";case "LeftEye":return "eye_L";case "RightEye":return "eye_R";default:throw new IllegalArgumentException("unknown hero bone "+name);}}
    private final android.view.View surface;
    private final Listener listener;
    private Engine engine;
    private Renderer renderer;
    private com.google.android.filament.View view;
    private Scene scene;
    private Camera camera;
    private int cameraEntity;
    private final ArrayList<Integer> lights=new ArrayList<>();
    private IndirectLight ambient;
    private Texture studioReflections;
    private boolean studioLighting;
    public void configureStudioLighting(boolean enabled){check(engine==null,"configure before init");studioLighting=enabled;}
    private SwapChain swap;
    private UiHelper ui;
    private AssetLoader loader;
    private UbershaderProvider material;
    private ResourceLoader resources;
    private FilamentAsset asset;
    private Animator animator;
    private boolean running,closed,ready,loopDemo,offscreen,readPending,onDemand,dirty=true,captureDirty=true; private java.util.function.Consumer<android.graphics.Bitmap> capture; private long captureAt; private ByteBuffer readBuffer; private int previewFrames; private long previewIntervalNs=30_000_000L; private int previewWidth=640,previewHeight=800;
    public void configureComparisonPreview(){check(engine==null,"configure before init");previewIntervalNs=60_000_000L;previewWidth=480;previewHeight=600;}
    private long epoch,lastDraw,statsAt;
    private int frames,missed,applied;
    private int width,height;
    private final float[] eye={0,0,0};
    private final ArrayList<Morph> morphs=new ArrayList<>();
    private final HashSet<String> names=new HashSet<>();
    private final Map<String,Float> pose=new HashMap<>();
    private final Map<String,Integer> bones=new HashMap<>();private final Map<String,float[]> baseTransforms=new HashMap<>();private boolean bonesDirty;
    private final Map<String,float[]> lastBoneMatrices=new HashMap<>();
    private static final String[] VISEMES={"PP","FF","TH","DD","kk","CH","SS","nn","RR","aa","E","I","O","U"};
    private static final class Morph {
        final int instance;final String[] keys;final float[] values;
        Morph(int i,String[] k){instance=i;keys=k;values=new float[k.length];}
    }
    private void check(boolean value,String what){if(!value)throw new IllegalStateException(what);}
    private final Choreographer.FrameCallback frame=new Choreographer.FrameCallback(){
        @Override public void doFrame(long t){
            if(closed||!running)return;
            try {
                if(offscreen&&dirty)captureDirty=true;
                boolean captureDue=offscreen&&capture!=null&&captureDirty&&!readPending&&t-captureAt>=previewIntervalNs;
                if(swap!=null&&(offscreen||ui.isReadyToRender())&&width>0&&height>0&&(!onDemand||dirty||captureDue||(loopDemo&&(!offscreen||readPending||t-captureAt>=previewIntervalNs)))){
                    if(epoch==0)epoch=t;
                    if(statsAt==0)statsAt=t;
                    if(loopDemo)demo((t-epoch)/1e9);
                    applyPose();
                    if(renderer.beginFrame(swap,t)){
                        renderer.render(view);
                        if(offscreen&&capture!=null&&!readPending&&(captureDirty||loopDemo)&&t-captureAt>=previewIntervalNs){
                            captureAt=t;readPending=true;captureDirty=false;final int w=width,h=height;if(readBuffer==null||readBuffer.capacity()!=w*h*4)readBuffer=ByteBuffer.allocateDirect(w*h*4); final ByteBuffer data=readBuffer;data.clear();
                            renderer.readPixels(0,0,w,h,new Texture.PixelBufferDescriptor(data,Texture.Format.RGBA,Texture.Type.UBYTE,1,0,0,0,new android.os.Handler(android.os.Looper.getMainLooper()),()->{
                                readPending=false;if(closed)return;data.rewind();android.graphics.Bitmap bmp=android.graphics.Bitmap.createBitmap(w,h,android.graphics.Bitmap.Config.ARGB_8888);bmp.copyPixelsFromBuffer(data);previewFrames++;capture.accept(bmp);
                            }));
                        }
                        renderer.endFrame();frames++;dirty=false;
                        if(!ready){ready=true;String info="VULKAN_AVATAR_FRAME_SUBMITTED meshes="+asset.getRenderableEntities().length+" morphMeshes="+morphs.size()+" names="+names.size()+" static="+staticReference+" partial="+partialReference+" asset="+loadedSha;Log.i(TAG,info);listener.onReady(info);}
                    }else missed++;
                    if(t-statsAt>=5_000_000_000L){Log.i(TAG,"asset="+loadedSha+" framesSubmitted="+frames+" previewFrames="+previewFrames+" skipped="+missed+" poseUpdates="+applied+" wallSeconds="+((t-statsAt)/1e9)+" viewport="+width+"x"+height+" backend="+engine.getBackend());frames=missed=applied=previewFrames=0;statsAt=t;}
                }
                Choreographer.getInstance().postFrameCallback(this);
            } catch(RuntimeException|LinkageError e){stop();listener.onError(e.toString());Log.e(TAG,"render failure",e);}
        }
    };
    public LabPortrait(android.view.View surface,Listener listener){this.surface=surface;this.listener=listener;}
    public void init(Context context,java.io.File file,String expectedSha,java.util.function.Consumer<android.graphics.Bitmap> capture) throws Exception {
        init(context,file,expectedSha,capture,false);
    }
    public void init(Context context,java.io.File file,String expectedSha,java.util.function.Consumer<android.graphics.Bitmap> capture,boolean allowStatic) throws Exception {
        this.capture=capture;offscreen=capture!=null;
        check(!closed&&engine==null,"already initialized");
        check(context.getPackageManager().hasSystemFeature("android.hardware.vulkan.version",0x00401000),"Vulkan 1.1 unavailable");
        Filament.init();Gltfio.init();
        engine=Engine.create(Engine.Backend.VULKAN);check(engine.getBackend()==Engine.Backend.VULKAN,"unexpected backend");
        renderer=engine.createRenderer();view=engine.createView();scene=engine.createScene();
        cameraEntity=EntityManager.get().create();camera=engine.createCamera(cameraEntity);view.setScene(scene);view.setCamera(camera);
        camera.setExposure(16f,1f/125f,100f);
        view.setShadowingEnabled(false);
        view.setAntiAliasing(com.google.android.filament.View.AntiAliasing.FXAA);
        Renderer.ClearOptions clear=new Renderer.ClearOptions();
        clear.clear=true;clear.discard=true;clear.clearColor=new float[]{0f,0f,0f,0f};
        view.setBlendMode(com.google.android.filament.View.BlendMode.TRANSLUCENT);
        renderer.setClearOptions(clear);
        if(studioLighting){
            // Real directional key and fill plus a generated radiance cubemap.
            view.setShadowingEnabled(true);
            light(-2,2,4,65000,1f,.97f,.94f,true);
            light(3,1,3,26000,.96f,.98f,1f,false);
            light(-2,3,-3,18000,1f,.97f,.92f,false);
            studioReflections=buildStudioReflections();
            ambient=new IndirectLight.Builder().reflections(studioReflections).irradiance(1,new float[]{.46f,.48f,.50f}).intensity(23000).build(engine);
            com.google.android.filament.View.AmbientOcclusionOptions ao=new com.google.android.filament.View.AmbientOcclusionOptions();
            ao.enabled=true;ao.radius=.035f;ao.intensity=.38f;ao.resolution=.5f;ao.quality=com.google.android.filament.View.QualityLevel.LOW;view.setAmbientOcclusionOptions(ao);
            Log.i(TAG,"STUDIO_LIGHTING cubemap=32x32 prefiltered=true shadowKey=true");
        }else{
            light(-2,2,4,75000,1f,.97f,.94f);
            light(3,1,3,30000,.94f,.97f,1f);
            ambient=new IndirectLight.Builder().irradiance(1,new float[]{.55f,.57f,.60f}).intensity(19000).build(engine);
        }
        scene.setIndirectLight(ambient);
        material=new UbershaderProvider(engine);
        loader=new AssetLoader(engine,material,EntityManager.get());
        resources=new ResourceLoader(engine,false); // Preserve supplied skin weights.
        check(expectedSha.matches("[a-f0-9]{64}"),"invalid hash");
        check(file.isFile()&&file.length()>20&&file.length()<=MAX_BYTES,"invalid file size");
        ByteBuffer b=ByteBuffer.allocateDirect((int)file.length());
        MessageDigest digest=MessageDigest.getInstance("SHA-256");
        try(InputStream in=new java.io.FileInputStream(file)){byte[] chunk=new byte[32768];int n;while((n=in.read(chunk))!=-1){check(n<=b.remaining(),"asset size changed");digest.update(chunk,0,n);b.put(chunk,0,n);}}
        check(b.position()==file.length(),"asset truncated");b.flip();
        StringBuilder sha=new StringBuilder();for(byte v:digest.digest())sha.append(String.format(Locale.ROOT,"%02x",v&255));
        check(expectedSha.equals(sha.toString()),"unexpected GLB hash");loadedSha=sha.toString();
        asset=loader.createAsset(b);check(asset!=null,"glTF load failed");
        check(asset.getResourceUris().length==0,"external glTF resources rejected");
        resources.loadResources(asset);
        animator=asset.getInstance().getAnimator();
        variants=asset.getInstance().getMaterialVariantNames();
        for(int i=0;i<variants.length;i++)if(variants[i].equals("Natural / Original / Brown / Default")){applyVariant(i);break;}
        TransformManager jt=engine.getTransformManager();
        for(int i=0;i<asset.getInstance().getSkinCount();i++)for(int e:asset.getInstance().getJointsAt(i)){
            String name=asset.getName(e);int inst=jt.getInstance(e);
            if(name!=null&&inst!=0){sourceJoints.put(name,inst);sourceRest.put(name,jt.getTransform(inst,new float[16]));}
        }
        Log.i(TAG,"SOURCE controls variants="+variants.length+" joints="+sourceJoints.size());
        if(animator!=null)animator.updateBoneMatrices();
        RenderableManager rm=engine.getRenderableManager();
        for(int e:asset.getRenderableEntities()){
            int inst=rm.getInstance(e);
            String[] keys=asset.getMorphTargetNames(e);
            if(keys!=null&&keys.length>0){
                check(keys.length==rm.getMorphTargetCount(inst),"morph count mismatch "+asset.getName(e));
                morphs.add(new Morph(inst,keys));names.addAll(Arrays.asList(keys));
                Log.i(TAG,"morph mesh="+asset.getName(e)+" count="+keys.length);
            }
            rm.setCulling(inst,false);
            if(studioLighting){rm.setCastShadows(inst,true);rm.setReceiveShadows(inst,true);}
        }
        staticReference=allowStatic&&morphs.isEmpty();
        partialReference=allowStatic&&!staticReference&&Arrays.stream(VISEMES).anyMatch(v->!names.contains("viseme_"+v));
        if(partialReference){for(String n:new String[]{"eyeBlinkLeft","eyeBlinkRight","mouthSmileLeft","mouthSmileRight","jawOpen"})check(names.contains(n),"partial reference missing "+n);}
        if(!staticReference&&!partialReference){
        check(!morphs.isEmpty(),"missing hero morph meshes");
        for(String v:VISEMES)check(names.contains("viseme_"+v),"missing viseme "+v);
        check(names.contains("eyeBlinkLeft")&&names.contains("eyeBlinkRight"),"missing blink targets");
        }
        TransformManager tm=engine.getTransformManager();
        for(String name:new String[]{"eye_L","eye_R"}){
            int e=asset.getFirstEntityByName(name);check(e!=0,"missing "+name);
            float[] m=tm.getWorldTransform(tm.getInstance(e),new float[16]);for(int i=0;i<3;i++)eye[i]+=m[12+i]*.5f;
        }
        if(!staticReference)for(String name:new String[]{"Head","Neck","Spine2","LeftShoulder","RightShoulder","LeftEye","RightEye"}){int e=asset.getFirstEntityByName(heroBone(name));check(e!=0,"missing hero bone "+name);int inst=tm.getInstance(e);bones.put(name,inst);baseTransforms.put(name,tm.getTransform(inst,new float[16]));}
        check(Float.isFinite(eye[0])&&Float.isFinite(eye[1])&&Float.isFinite(eye[2]),"bad eye position");
        Log.i(TAG,"eyeMid="+Arrays.toString(eye)+" bbox="+Arrays.toString(asset.getBoundingBox().getCenter())+" half="+Arrays.toString(asset.getBoundingBox().getHalfExtent()));
        scene.addEntities(asset.getEntities());
        asset.releaseSourceData();
        if(offscreen){swap=engine.createSwapChain(previewWidth,previewHeight,SwapChainFlags.CONFIG_READABLE | SwapChainFlags.CONFIG_TRANSPARENT);onResized(previewWidth,previewHeight);}else{ui=new UiHelper(UiHelper.ContextErrorPolicy.DONT_CHECK);ui.setOpaque(false);ui.setRenderCallback(this);if(surface instanceof android.view.TextureView)ui.attachTo((android.view.TextureView)surface);else if(surface instanceof SurfaceView)ui.attachTo((SurfaceView)surface);else throw new IllegalArgumentException("unsupported surface");}
    }
    private void light(float x,float y,float z,float lux,float r,float g,float b){light(x,y,z,lux,r,g,b,false);}
    private void light(float x,float y,float z,float lux,float r,float g,float b,boolean shadows){
        int e=EntityManager.get().create();lights.add(e);
        LightManager.Builder builder=new LightManager.Builder(LightManager.Type.DIRECTIONAL).color(r,g,b).intensity(lux).direction(-x,-y,-z).castShadows(shadows);
        if(shadows){LightManager.ShadowOptions o=new LightManager.ShadowOptions();o.mapSize=512;o.shadowFar=1.5f;builder.shadowOptions(o);}
        builder.build(engine,e);scene.addEntity(e);
    }
    private static double lobe(double x,double y,double z,double sx,double sy,double sz,double sharpness){
        double n=Math.sqrt(sx*sx+sy*sy+sz*sz);
        return Math.exp(sharpness*(Math.max(-1,Math.min(1,(x*sx+y*sy+z*sz)/n))-1));
    }
    private Texture buildStudioReflections(){
        // Linear RGB incident radiance, six OpenGL cube faces. Filament performs the GGX prefilter.
        final int n=32,faceBytes=n*n*3*4;final int[] offsets=new int[6];
        ByteBuffer data=ByteBuffer.allocateDirect(6*faceBytes).order(java.nio.ByteOrder.nativeOrder());
        for(int f=0;f<6;f++){
            offsets[f]=f*faceBytes;
            for(int j=0;j<n;j++)for(int i=0;i<n;i++){
                double u=2*(i+.5)/n-1,v=2*(j+.5)/n-1,x,y,z;
                switch(f){case 0:x=1;y=-v;z=-u;break;case 1:x=-1;y=-v;z=u;break;case 2:x=u;y=1;z=v;break;case 3:x=u;y=-1;z=-v;break;case 4:x=u;y=-v;z=1;break;default:x=-u;y=-v;z=-1;}
                double len=Math.sqrt(x*x+y*y+z*z);x/=len;y/=len;z/=len;
                double key=5*lobe(x,y,z,-.6,.7,1,28),fill=2.2*lobe(x,y,z,.9,.25,1,16),rim=1.8*lobe(x,y,z,-.4,.7,-1,18);
                data.putFloat((float)(.085+key+fill*.94+rim));
                data.putFloat((float)(.090+key*.94+fill*.98+rim*.93));
                data.putFloat((float)(.10+key*.86+fill+rim*.86));
            }
        }
        data.flip();
        Texture t=new Texture.Builder().width(n).height(n).levels(6).sampler(Texture.Sampler.SAMPLER_CUBEMAP).format(Texture.InternalFormat.R11F_G11F_B10F).build(engine);
        Texture.PrefilterOptions o=new Texture.PrefilterOptions();o.sampleCount=64;o.mirror=false;
        t.generatePrefilterMipmap(engine,new Texture.PixelBufferDescriptor(data,Texture.Format.RGB,Texture.Type.FLOAT),offsets,o);
        return t;
    }
    // Main-thread API; explicit semantic name mapping, never guessed morph indices.
    public void setPose(Map<String,Float> weights){
        Map<String,Float> next=new HashMap<>();for(Map.Entry<String,Float> e:weights.entrySet())if(names.contains(e.getKey())&&e.getValue()!=null&&Float.isFinite(e.getValue()))next.put(e.getKey(),Math.max(-1,Math.min(1,e.getValue())));if(!pose.equals(next)){pose.clear();pose.putAll(next);dirty=true;}
    }
    public String[] materialVariants(){return variants.clone();}
    public int currentVariant(){return selectedVariant;}
    public void applyVariant(int index){if(asset!=null&&index>=0&&index<variants.length){asset.getInstance().applyMaterialVariant(index);selectedVariant=index;dirty=true;captureDirty=true;Log.i(TAG,"VARIANT "+index+" "+variants[index]);}}
    public void setFullBody(boolean value){fullBody=value;if(width>0&&height>0)onResized(width,height);}
    public String[] jointNames(){return sourceJoints.keySet().toArray(new String[0]);}
    public void sourceJoint(String name,int axis,float degrees){
        if(engine==null||!sourceJoints.containsKey(name)||axis<0||axis>2||!Float.isFinite(degrees))return;
        TransformManager tm=engine.getTransformManager();
        float[] base=sourceRest.get(name),m=new float[16],r=new float[16];android.opengl.Matrix.setIdentityM(r,0);android.opengl.Matrix.rotateM(r,0,Math.max(-90,Math.min(90,degrees)),axis==0?1:0,axis==1?1:0,axis==2?1:0);
        android.opengl.Matrix.multiplyMM(m,0,base,0,r,0);tm.setTransform(sourceJoints.get(name),m);bonesDirty=true;dirty=true;captureDirty=true;Log.i(TAG,"SOURCE_JOINT "+name+" axis="+axis+" degrees="+degrees);
    }
    public void resetSourceJoints(){if(engine==null)return;TransformManager tm=engine.getTransformManager();for(String n:sourceJoints.keySet())tm.setTransform(sourceJoints.get(n),sourceRest.get(n));bonesDirty=true;dirty=true;captureDirty=true;}
    public void setOnDemand(boolean value){onDemand=value;dirty=true;}
    public void setDemo(boolean on){loopDemo=on;epoch=0;dirty=true;if(!on)pose.clear();}
    public void setBonePose(Map<String,float[]> rotations){
        if(engine==null||closed)return;TransformManager tm=engine.getTransformManager();
        for(Map.Entry<String,Integer> e:bones.entrySet()){
            float[] q=rotations.get(e.getKey());float[] base=baseTransforms.get(e.getKey());float[] m=base.clone();
            if(q!=null&&q.length==4){double n=0;for(float x:q)n+=x*x;if(Double.isFinite(n)&&n>.99&&n<1.01){float x=q[0],y=q[1],z=q[2],w=q[3];float s=(float)(2/n);float[] r={1-s*(y*y+z*z),s*(x*y+z*w),s*(x*z-y*w),s*(x*y-z*w),1-s*(x*x+z*z),s*(y*z+x*w),s*(x*z+y*w),s*(y*z-x*w),1-s*(x*x+y*y)};for(int col=0;col<3;col++){int i=col*4;float scale=(float)Math.sqrt(base[i]*base[i]+base[i+1]*base[i+1]+base[i+2]*base[i+2]);for(int row=0;row<3;row++)m[i+row]=r[col*3+row]*scale;}}}
            float[] previous=lastBoneMatrices.get(e.getKey());
            if(previous==null || !sameMatrix(previous,m)){
                tm.setTransform(e.getValue(),m);lastBoneMatrices.put(e.getKey(),m);bonesDirty=true;dirty=true;
            }
        }
    }
    static boolean sameMatrix(float[] a,float[] b){
        if(a.length!=b.length)return false;
        for(int i=0;i<a.length;i++)if(Math.abs(a[i]-b[i])>0.00005f)return false;
        return true;
    }
    private void demo(double t){
        pose.clear();double cycle=t%5.0;
        float blink=(float)Math.max(0,1-Math.abs(cycle-3.8)/.12);
        pose.put("eyeBlinkLeft",blink);pose.put("eyeBlinkRight",blink);
        double speech=t%7.5;
        if(speech<4.2){
            double step=speech/.30;int idx=((int)step)%VISEMES.length;float w=(float)(.85*Math.sin(Math.PI*(step-Math.floor(step))));
            pose.put("viseme_"+VISEMES[idx],w);
            if(VISEMES[idx].equals("TH"))pose.put("tongueOut",w*.18f);
        }else if(speech>5){
            float smile=(float)(.18*Math.sin(Math.PI*(speech-5)/2.5));pose.put("mouthSmileLeft",smile);pose.put("mouthSmileRight",smile);
        }
    }
    private void applyPose(){
        if(bonesDirty){animator.updateBoneMatrices();bonesDirty=false;}
        RenderableManager rm=engine.getRenderableManager();
        for(Morph m:morphs){
            boolean changed=false;
            for(int i=0;i<m.keys.length;i++){
                float next=pose.getOrDefault(m.keys[i],0f);
                if(next!=m.values[i]){changed=true;m.values[i]=next;}
            }
            if(changed){rm.setMorphWeights(m.instance,m.values,0);applied++;}
        }
    }
    public void start(){if(closed||running||engine==null)return;running=true;dirty=true;captureDirty=true;epoch=statsAt=0;frames=missed=applied=previewFrames=0;Choreographer.getInstance().postFrameCallback(frame);}
    public void stop(){running=false;Choreographer.getInstance().removeFrameCallback(frame);}
    @Override public void onNativeWindowChanged(Surface s){if(closed||engine==null)return;if(swap!=null){engine.destroySwapChain(swap);engine.flushAndWait();}swap=engine.createSwapChain(s,SwapChainFlags.CONFIG_TRANSPARENT);dirty=true;}
    @Override public void onDetachedFromSurface(){if(engine!=null&&swap!=null){engine.destroySwapChain(swap);engine.flushAndWait();swap=null;}}
    @Override public void onResized(int w,int h){
        if(closed||engine==null||w<1||h<1)return;width=w;height=h;dirty=true;
        view.setViewport(new Viewport(0,0,w,h));
        if(!offscreen){com.google.android.filament.View.DynamicResolutionOptions d=new com.google.android.filament.View.DynamicResolutionOptions();d.enabled=true;d.homogeneousScaling=true;d.maxScale=Math.min(1f,800f/Math.max(w,h));d.minScale=Math.min(d.maxScale,Math.max(.25f,d.maxScale*.65f));view.setDynamicResolutionOptions(d);}
        double aspect=(double)w/h,distance=.73*Math.max(1,.88/aspect);
        camera.setProjection(28,aspect,.05,10,Camera.Fov.VERTICAL);
        // Camera faces positive glTF Z; lower target frames shoulders.
        if(fullBody&&asset!=null){
            float[] c=asset.getBoundingBox().getCenter(),h1=asset.getBoundingBox().getHalfExtent();
            double d=1.15*Math.max(h1[1],Math.max(h1[0],h1[2])/aspect)/Math.tan(Math.toRadians(14));
            camera.lookAt(c[0]+Math.sin(yaw)*d/zoom,c[1],c[2]+Math.cos(yaw)*d/zoom,c[0],c[1],c[2],0,1,0);
        }else camera.lookAt(eye[0]+Math.sin(yaw)*distance/zoom,eye[1],eye[2]+Math.cos(yaw)*distance/zoom,eye[0],eye[1]-.065,eye[2],0,1,0);
    }
    public java.util.List<String> channels(){java.util.List<String> list=new java.util.ArrayList<>(names);java.util.Collections.sort(list);return list;}
    public void orbit(double degrees,double z){yaw=Math.toRadians(degrees%360);zoom=Math.max(.65,Math.min(2,z));if(width>0&&height>0)onResized(width,height);}
    @Override public void close(){
        if(closed)return;closed=true;stop();if(ui!=null)ui.detach();if(engine==null)return;
        if(swap!=null){engine.destroySwapChain(swap);swap=null;}
        if(asset!=null){scene.removeEntities(asset.getEntities());loader.destroyAsset(asset);asset=null;}
        if(resources!=null)resources.destroy();if(loader!=null)loader.destroy();
        if(material!=null){material.destroyMaterials();material.destroy();}
        if(scene!=null&&ambient!=null){scene.setIndirectLight(null);engine.destroyIndirectLight(ambient);}
        if(studioReflections!=null){engine.destroyTexture(studioReflections);studioReflections=null;}
        for(int e:lights){engine.destroyEntity(e);EntityManager.get().destroy(e);}
        if(view!=null)engine.destroyView(view);if(scene!=null)engine.destroyScene(scene);
        if(cameraEntity!=0){engine.destroyCameraComponent(cameraEntity);EntityManager.get().destroy(cameraEntity);}
        if(renderer!=null)engine.destroyRenderer(renderer);engine.destroy();engine=null;
    }
}
