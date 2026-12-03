package io.github.vitorcalvi.avaavatarlab;
import android.app.Activity;
import android.os.Bundle;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Bitmap;
import android.graphics.drawable.GradientDrawable;
import android.view.TextureView;
import android.widget.*;
import android.util.Log;
import java.io.*;
import java.util.*;

public final class LabActivity extends Activity {
 private LabPortrait portrait;private boolean fullBody;private TextView status;private ImageView preview;private TextureView surface;private Spinner assets,poses;private SeekBar orbit,zoom,weight;private boolean offscreen;private String activeSha="";private String currentPose="Neutral";private long generation=0;private boolean resumed=false;private String lastSavedPose="";private final java.util.concurrent.ExecutorService pngWorker=java.util.concurrent.Executors.newSingleThreadExecutor();
 private final String TAG="AvaAvatarLab";
 private File root(){return new File(getFilesDir(),"models");}
 private String[] assetNames(){File[] files=root().listFiles((dir,name)->name.matches("[a-f0-9]{64}\\.glb"));if(files==null)return new String[0];String[] result=new String[files.length];for(int i=0;i<files.length;i++)result[i]=files[i].getName().substring(0,64);Arrays.sort(result);return result;}
 private void refresh(String preferred){String[] a=assetNames();assets.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,a));for(int i=0;i<a.length;i++)if(a[i].equals(preferred))assets.setSelection(i);}
 private void status(String s){status.setText(s);Log.i(TAG,s);}
 private Button button(LinearLayout parent,String name,Runnable f){Button b=new Button(this);b.setText(name);b.setOnClickListener(v->f.run());parent.addView(b,new LinearLayout.LayoutParams(0,-2,1));return b;}
 private TextView label(LinearLayout parent,String s){TextView t=new TextView(this);t.setTextColor(Color.rgb(21,51,36));t.setText(s);parent.addView(t);return t;}
 private SeekBar bar(LinearLayout parent,String name,int max,int value,Runnable cb){label(parent,name);SeekBar b=new SeekBar(this);b.setMax(max);b.setProgress(value);parent.addView(b);b.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){public void onStartTrackingTouch(SeekBar s){}public void onStopTrackingTouch(SeekBar s){}public void onProgressChanged(SeekBar s,int p,boolean user){if(user)cb.run();}});return b;}
 @Override public void onCreate(Bundle b){super.onCreate(b);root().mkdirs();
 offscreen=android.os.Build.SUPPORTED_ABIS[0].equals("x86_64")||getIntent().getBooleanExtra("offscreen",false);
 LinearLayout l=new LinearLayout(this);l.setOrientation(1);l.setPadding(12,12,12,12);l.setBackgroundColor(Color.rgb(243,248,244));
 TextView title=label(l,"AVA Avatar Lab V1.6.2");title.setTextSize(20);title.setOnLongClickListener(v->{new android.app.AlertDialog.Builder(this).setTitle("Source figure and textures").setMessage("Antonia Polygon 1.3: Olaf Delgado-Friedrichs and contributors (CC BY 3.0). Toni textures: SaintFox and Digital-Lion, private local rendering only. Original Poser files and license notices retained separately.").setPositiveButton("OK",null).show();return true;});
 status=label(l,"Stage a verified original GLB via ADB");status.setTextSize(12);
 assets=new Spinner(this);l.addView(assets);
 LinearLayout actions=new LinearLayout(this);l.addView(actions);button(actions,"Compare",()->startActivity(new Intent(this,CompareActivity.class)));button(actions,"Refresh",()->refresh(activeSha));button(actions,"Load / reload",()->{Object a=assets.getSelectedItem();if(a!=null)load(a.toString(),"Neutral");});
 android.widget.FrameLayout pane=new android.widget.FrameLayout(this);GradientDrawable bg=new GradientDrawable();bg.setGradientType(GradientDrawable.RADIAL_GRADIENT);bg.setColors(new int[]{Color.rgb(243,248,244),Color.rgb(220,235,224)});bg.setGradientRadius(440);pane.setBackground(bg);l.addView(pane,new LinearLayout.LayoutParams(-1,0,1));
 surface=new TextureView(this);surface.setOpaque(false);preview=new ImageView(this);preview.setScaleType(ImageView.ScaleType.FIT_CENTER);pane.addView(offscreen?preview:surface,new android.widget.FrameLayout.LayoutParams(-1,-1));
 LinearLayout controls=new LinearLayout(this);l.addView(controls);
 button(controls,"Materials",()->{if(portrait==null)return;LabPortrait p=portrait;String[] a=p.materialVariants();if(a.length>0)new android.app.AlertDialog.Builder(this).setTitle("Material preset").setSingleChoiceItems(a,p.currentVariant(),(d,i)->{d.dismiss();if(p==portrait)p.applyVariant(i);}).setNegativeButton("Cancel",null).show();});
 button(controls,"Joints",()->{if(portrait==null)return;LabPortrait p=portrait;String[] a=p.jointNames();new android.app.AlertDialog.Builder(this).setTitle("Source joint").setItems(a,(d,i)->{LinearLayout panel=new LinearLayout(this);panel.setOrientation(1);Spinner axis=new Spinner(this);axis.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"Local X","Local Y","Local Z"}));panel.addView(axis);SeekBar angle=new SeekBar(this);angle.setMax(180);angle.setProgress(90);panel.addView(angle);angle.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){public void onStartTrackingTouch(SeekBar s){}public void onStopTrackingTouch(SeekBar s){}public void onProgressChanged(SeekBar s,int v,boolean user){if(user&&p==portrait)p.sourceJoint(a[i],axis.getSelectedItemPosition(),v-90);}});new android.app.AlertDialog.Builder(this).setTitle(a[i]+" · ±90°").setView(panel).setNeutralButton("Reset all",(x,y)->p.resetSourceJoints()).setPositiveButton("Done",null).show();}).setNeutralButton("Reset all",(d,i)->p.resetSourceJoints()).setNegativeButton("Cancel",null).show();});
 button(controls,"Frame",()->{fullBody=!fullBody;if(portrait!=null)portrait.setFullBody(fullBody);});
 poses=new Spinner(this);l.addView(poses);poses.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener(){public void onNothingSelected(android.widget.AdapterView<?> p){}public void onItemSelected(android.widget.AdapterView<?> p,android.view.View v,int pos,long id){apply(p.getItemAtPosition(pos).toString());}});
 weight=bar(l,"Morph strength (-100 to +100)",200,200,()->apply(currentPose));
 orbit=bar(l,"Orbit",360,180,()->camera());zoom=bar(l,"Zoom",135,35,()->camera());
 LinearLayout row=new LinearLayout(this);l.addView(row);button(row,"Neutral",()->select("Neutral"));button(row,"Blink",()->select("Blink"));button(row,"Viseme demo",()->select("Demo"));
 setContentView(l);handle(getIntent());
 }
 private void camera(){if(portrait!=null)portrait.orbit(orbit.getProgress()-180,.65+zoom.getProgress()*.01);}
 private void select(String name){for(int i=0;i<poses.getCount();i++)if(name.equals(poses.getItemAtPosition(i))){poses.setSelection(i);apply(name);return;}}
 private void apply(String name){if(!currentPose.equals(name))lastSavedPose="";currentPose=name;if(portrait==null)return;portrait.setDemo("Demo".equals(name));if("Demo".equals(name))return;Map<String,Float> p=new HashMap<>();float w=weight==null?1:(weight.getProgress()-100)/100f;if("Blink".equals(name)){p.put("eyeBlinkLeft",w);p.put("eyeBlinkRight",w);}else if(!"Neutral".equals(name))p.put(name,w);portrait.setPose(p);Log.i(TAG,"POSE "+name+" "+w);}
 private void handle(Intent intent){String sha=intent.getStringExtra("sha");String pose=intent.getStringExtra("pose");refresh(sha==null?activeSha:sha);if(sha!=null)load(sha,pose==null?"Neutral":pose);}
 @Override protected void onNewIntent(Intent i){super.onNewIntent(i);setIntent(i);handle(i);}
 private void load(String sha,String initial){if(!sha.matches("[a-f0-9]{64}")){status("BLOCKED invalid SHA");return;}
  final long g=++generation;lastSavedPose="";if(portrait!=null){portrait.close();portrait=null;}preview.setImageDrawable(null);new File(getFilesDir(),"frame.png").delete();activeSha="";status("Loading "+sha.substring(0,12));
  try{LabPortrait p=new LabPortrait(surface,new LabPortrait.Listener(){public void onReady(String info){if(g==generation)status(info);}public void onError(String error){if(g==generation)status("BLOCKED "+error);}});portrait=p;p.configureStudioLighting(true);
   p.init(this,new File(root(),sha+".glb"),sha,offscreen?bmp->{if(g!=generation)return;preview.setImageBitmap(bmp);if(!lastSavedPose.equals(currentPose)){final String poseName=currentPose;lastSavedPose=poseName;pngWorker.execute(()->{try{File tmp=new File(getFilesDir(),"frame-"+g+".tmp");try(FileOutputStream f=new FileOutputStream(tmp)){bmp.compress(Bitmap.CompressFormat.PNG,100,f);}runOnUiThread(()->{if(g!=generation||!poseName.equals(currentPose)){tmp.delete();return;}if(!tmp.renameTo(new File(getFilesDir(),"frame.png")))Log.e(TAG,"capture rename failed");else Log.i(TAG,"CAPTURE sha="+sha+" pose="+poseName);});}catch(IOException e){Log.e(TAG,"capture",e);}});}}:null,true);
   activeSha=sha;p.setFullBody(fullBody);p.setOnDemand(true);List<String> names=new ArrayList<>(Arrays.asList("Neutral","Blink","Demo"));names.addAll(p.channels());poses.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,names));select(initial);camera();if(resumed)p.start();
  }catch(Exception|LinkageError e){if(portrait!=null){portrait.close();portrait=null;}status("BLOCKED "+e);Log.e(TAG,"load",e);}
 }
 @Override protected void onResume(){super.onResume();resumed=true;if(portrait!=null)portrait.start();}
 @Override protected void onPause(){resumed=false;if(portrait!=null)portrait.stop();super.onPause();}
 @Override protected void onDestroy(){generation++;if(portrait!=null)portrait.close();pngWorker.shutdown();super.onDestroy();}
}
