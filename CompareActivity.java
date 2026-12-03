package io.github.vitorcalvi.avaavatarlab;

import android.app.Activity;
import android.os.Bundle;
import android.graphics.Color;
import android.graphics.Typeface;
import android.widget.*;
import android.view.View;
import java.io.*;
import java.util.*;

public final class CompareActivity extends Activity {
    private Pane left,right; private boolean resumed; private double sharedYaw=0,sharedZoom=1; private String sharedPose="Neutral"; private float strength=1; private Spinner posePicker; private SeekBar poseStrength; private Switch animate; private long cycleStart;
    private static final String[] POSES={"Neutral","Blink","Smile","JawOpen","Narrow"};
    private final android.os.Handler clock=new android.os.Handler(android.os.Looper.getMainLooper());
    private final Runnable tick=new Runnable(){public void run(){if(!resumed||animate==null||!animate.isChecked())return;double t=(android.os.SystemClock.uptimeMillis()-cycleStart)/1000.;int i=(int)(t/2)%4;float w=(float)(.85*Math.sin(Math.PI*(t%2)/2));applyShared(POSES[i+1],w);clock.postDelayed(this,67);}};
    private void applyShared(String pose,float w){Map<String,Float> m=new HashMap<>();switch(pose){case "Blink":m.put("eyeBlinkLeft",w);m.put("eyeBlinkRight",w);break;case "Smile":m.put("mouthSmileLeft",w);m.put("mouthSmileRight",w);break;case "JawOpen":m.put("jawOpen",w);break;case "Narrow":m.put("mouthPucker",w);break;}left.apply(m);right.apply(m);}
    private void manual(){if(animate!=null&&animate.isChecked())animate.setChecked(false);applyShared(sharedPose,strength);}
    private static final String TAG="AvaAvatarCompare";
    private File models(){return new File(getFilesDir(),"models");}
    private String label(String sha){
        File f=new File(models(),sha+".label");
        try(BufferedReader r=new BufferedReader(new FileReader(f))){
            String s=r.readLine(); if(s!=null&&!s.trim().isEmpty())return s.substring(0,Math.min(64,s.length()))+" · "+sha.substring(0,8);
        }catch(IOException ignored){}
        return sha.substring(0,12);
    }
    private final class Pane {
        final Button picker; final TextView status; final ImageView image; final String side;
        String[] shas={}; String active=""; LabPortrait renderer; long generation;
        Pane(LinearLayout parent,String name){
            side=name;
            LinearLayout col=new LinearLayout(CompareActivity.this);col.setOrientation(1);col.setPadding(5,0,5,0);
            parent.addView(col,new LinearLayout.LayoutParams(0,-1,1));
            TextView title=new TextView(CompareActivity.this);title.setText(name);title.setTypeface(null,Typeface.BOLD);col.addView(title);
            picker=new Button(CompareActivity.this);picker.setAllCaps(false);picker.setText("Choose model ▾");col.addView(picker,new LinearLayout.LayoutParams(-1,-2));picker.setOnClickListener(v->choose());
            Button load=new Button(CompareActivity.this);load.setText("Reload");col.addView(load);load.setOnClickListener(v->{if(!active.isEmpty())load(active);else choose();});
            image=new ImageView(CompareActivity.this);image.setScaleType(ImageView.ScaleType.FIT_CENTER);image.setBackgroundColor(Color.rgb(224,236,227));col.addView(image,new LinearLayout.LayoutParams(-1,0,1));
            status=new TextView(CompareActivity.this);status.setTextSize(11);status.setText("Choose a GLB");col.addView(status);
        }
        void refresh(String preferred){
            File[] files=models().listFiles((dir,n)->n.matches("[a-f0-9]{64}\\.glb"));
            if(files==null)files=new File[0];Arrays.sort(files,Comparator.comparing(File::getName));
            shas=new String[files.length];
            for(int i=0;i<files.length;i++)shas[i]=files[i].getName().substring(0,64);
            picker.setText(active.isEmpty()?"Choose model ▾":label(active)+" ▾");
        }
        void choose(){
            refresh(active);final String[] snapshot=shas.clone();String[] labels=new String[snapshot.length];int selected=-1;
            for(int i=0;i<snapshot.length;i++){labels[i]=label(snapshot[i]);if(snapshot[i].equals(active))selected=i;}
            new android.app.AlertDialog.Builder(CompareActivity.this).setTitle(side+" model")
                .setSingleChoiceItems(labels,selected,(dialog,i)->{dialog.dismiss();load(snapshot[i]);})
                .setNegativeButton("Cancel",null).show();
        }
        void load(String sha){
            if(!sha.matches("[a-f0-9]{64}"))return;
            if(animate!=null&&animate.isChecked())animate.setChecked(false);close();final long g=++generation;active="";image.setImageDrawable(null);picker.setText("Loading "+label(sha));status.setText("Loading "+label(sha));
            try{
                LabPortrait p=new LabPortrait(image,new LabPortrait.Listener(){
                    public void onReady(String info){if(g==generation){active=sha;picker.setText(label(sha)+" ▾");getPreferences(MODE_PRIVATE).edit().putString(side,sha).apply();status.setText(label(sha)+"\n"+(renderer.isStaticReference()?"Static reference":(renderer.isPartialReference()?"Partial rig · ":"Rigged · ")+renderer.channels().size()+" morphs"));android.util.Log.i(TAG,side+" READY "+info);}}
                    public void onError(String reason){if(g==generation){active="";picker.setText("Choose model ▾");image.setImageDrawable(null);status.setText("BLOCKED: "+reason);}}
                });
                renderer=p;p.configureComparisonPreview();p.init(CompareActivity.this,new File(models(),sha+".glb"),sha,bmp->{if(g==generation)image.setImageBitmap(bmp);},true);
                p.setOnDemand(true);p.setDemo(false);p.orbit(sharedYaw,sharedZoom);if(resumed)p.start();applyShared(sharedPose,strength);
            }catch(Exception|LinkageError e){close();active="";picker.setText("Choose model ▾");status.setText("BLOCKED: "+e.getMessage());android.util.Log.e(TAG,side+" load",e);}
        }
        void apply(Map<String,Float> m){if(renderer!=null&&!renderer.isStaticReference())renderer.setPose(m);}
        void camera(double degrees,double z){if(renderer!=null)renderer.orbit(degrees,z);}
        void close(){generation++;if(renderer!=null){renderer.close();renderer=null;}}
    }
    @Override public void onCreate(Bundle b){
        super.onCreate(b);models().mkdirs();
        LinearLayout root=new LinearLayout(this);root.setOrientation(1);root.setPadding(12,12,12,12);root.setBackgroundColor(Color.rgb(243,248,244));
        TextView title=new TextView(this);title.setText("AVA Avatar Lab · Compare");title.setTextSize(20);title.setTypeface(null,Typeface.BOLD);root.addView(title);
        TextView note=new TextView(this);note.setText("Tap a model to switch instantly · synchronized camera");root.addView(note);
        LinearLayout buttons=new LinearLayout(this);root.addView(buttons);
        Button refresh=new Button(this);refresh.setText("Refresh");buttons.addView(refresh,new LinearLayout.LayoutParams(0,-2,1));
        Button swap=new Button(this);swap.setText("Swap");buttons.addView(swap,new LinearLayout.LayoutParams(0,-2,1));
        animate=new Switch(this);animate.setText("Cycle");buttons.addView(animate,new LinearLayout.LayoutParams(0,-2,1));
        LinearLayout row=new LinearLayout(this);root.addView(row,new LinearLayout.LayoutParams(-1,0,1));
        left=new Pane(row,"LEFT");right=new Pane(row,"RIGHT");
        refresh.setOnClickListener(v->{left.refresh(left.active);right.refresh(right.active);});
        swap.setOnClickListener(v->{String a=left.active,bh=right.active;if(!a.isEmpty()&&!bh.isEmpty()){left.load(bh);right.load(a);}});
        animate.setOnCheckedChangeListener((v,on)->{clock.removeCallbacks(tick);if(on){cycleStart=android.os.SystemClock.uptimeMillis();tick.run();}else applyShared(sharedPose,strength);});
        TextView poseLabel=new TextView(this);poseLabel.setText("Shared expression");root.addView(poseLabel);
        posePicker=new Spinner(this);posePicker.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,POSES));root.addView(posePicker);
        poseStrength=new SeekBar(this);poseStrength.setMax(100);poseStrength.setProgress(100);root.addView(poseStrength);
        posePicker.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener(){public void onNothingSelected(android.widget.AdapterView<?> p){}public void onItemSelected(android.widget.AdapterView<?> p,android.view.View v,int pos,long id){sharedPose=POSES[pos];manual();}});
        poseStrength.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){public void onStartTrackingTouch(SeekBar s){}public void onStopTrackingTouch(SeekBar s){}public void onProgressChanged(SeekBar s,int p,boolean u){if(u){strength=p/100f;manual();}}});
        TextView cameraLabel=new TextView(this);cameraLabel.setText("Shared orbit");root.addView(cameraLabel);
        SeekBar angle=new SeekBar(this);angle.setMax(360);angle.setProgress(180);root.addView(angle);
        TextView zoomLabel=new TextView(this);zoomLabel.setText("Shared zoom");root.addView(zoomLabel);
        SeekBar zoom=new SeekBar(this);zoom.setMax(135);zoom.setProgress(35);root.addView(zoom);
        SeekBar.OnSeekBarChangeListener change=new SeekBar.OnSeekBarChangeListener(){public void onStartTrackingTouch(SeekBar s){}public void onStopTrackingTouch(SeekBar s){}public void onProgressChanged(SeekBar s,int p,boolean u){if(u){double a=angle.getProgress()-180,z=.65+zoom.getProgress()*.01;sharedYaw=a;sharedZoom=z;left.camera(a,z);right.camera(a,z);}}};
        angle.setOnSeekBarChangeListener(change);zoom.setOnSeekBarChangeListener(change);
        setContentView(root);
        String l=getIntent().getStringExtra("left"),r=getIntent().getStringExtra("right");
        String requested=getIntent().getStringExtra("pose");if(requested!=null){int idx=Arrays.asList(POSES).indexOf(requested);if(idx>=0){sharedPose=requested;posePicker.setSelection(idx);}}
        if(l==null)l=getPreferences(MODE_PRIVATE).getString("LEFT",null);if(r==null)r=getPreferences(MODE_PRIVATE).getString("RIGHT",null);left.refresh(l);right.refresh(r);if(l!=null&&l.matches("[a-f0-9]{64}")&&new File(models(),l+".glb").isFile())left.load(l);if(r!=null&&r.matches("[a-f0-9]{64}")&&new File(models(),r+".glb").isFile())right.load(r);
    }
    @Override protected void onResume(){super.onResume();resumed=true;if(left!=null&&left.renderer!=null)left.renderer.start();if(right!=null&&right.renderer!=null)right.renderer.start();}
    @Override protected void onPause(){resumed=false;clock.removeCallbacks(tick);if(animate!=null)animate.setChecked(false);if(left.renderer!=null)left.renderer.stop();if(right.renderer!=null)right.renderer.stop();super.onPause();}
    @Override protected void onDestroy(){clock.removeCallbacks(tick);left.close();right.close();super.onDestroy();}
}
