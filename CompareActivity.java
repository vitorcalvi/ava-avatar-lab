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
    private Pane left,right; private boolean resumed; private double sharedYaw=0,sharedZoom=1;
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
        final Spinner picker; final TextView status; final ImageView image; final String side;
        String[] shas={}; String active=""; LabPortrait renderer; long generation; boolean demo;
        Pane(LinearLayout parent,String name){
            side=name;
            LinearLayout col=new LinearLayout(CompareActivity.this);col.setOrientation(1);col.setPadding(5,0,5,0);
            parent.addView(col,new LinearLayout.LayoutParams(0,-1,1));
            TextView title=new TextView(CompareActivity.this);title.setText(name);title.setTypeface(null,Typeface.BOLD);col.addView(title);
            picker=new Spinner(CompareActivity.this);col.addView(picker,new LinearLayout.LayoutParams(-1,-2));
            Button load=new Button(CompareActivity.this);load.setText("Load");col.addView(load);load.setOnClickListener(v->{int i=picker.getSelectedItemPosition();if(i>=0&&i<shas.length)load(shas[i]);});
            image=new ImageView(CompareActivity.this);image.setScaleType(ImageView.ScaleType.FIT_CENTER);image.setBackgroundColor(Color.rgb(224,236,227));col.addView(image,new LinearLayout.LayoutParams(-1,0,1));
            status=new TextView(CompareActivity.this);status.setTextSize(11);status.setText("Choose a GLB");col.addView(status);
        }
        void refresh(String preferred){
            File[] files=models().listFiles((dir,n)->n.matches("[a-f0-9]{64}\\.glb"));
            if(files==null)files=new File[0];Arrays.sort(files,Comparator.comparing(File::getName));
            shas=new String[files.length];String[] labels=new String[files.length];int chosen=0;
            for(int i=0;i<files.length;i++){shas[i]=files[i].getName().substring(0,64);labels[i]=label(shas[i]);if(shas[i].equals(preferred))chosen=i;}
            picker.setAdapter(new ArrayAdapter<String>(CompareActivity.this,android.R.layout.simple_spinner_dropdown_item,labels));
            if(files.length>0)picker.setSelection(chosen);
        }
        void load(String sha){
            if(!sha.matches("[a-f0-9]{64}"))return;
            close();final long g=++generation;active=sha;image.setImageDrawable(null);status.setText("Loading "+label(sha));
            try{
                LabPortrait p=new LabPortrait(image,new LabPortrait.Listener(){
                    public void onReady(String info){if(g==generation){status.setText(label(sha)+"\n"+(renderer.isStaticReference()?"Static reference":"Rigged · "+renderer.channels().size()+" morphs"));android.util.Log.i(TAG,side+" READY "+info);}}
                    public void onError(String reason){if(g==generation)status.setText("BLOCKED: "+reason);}
                });
                renderer=p;p.init(CompareActivity.this,new File(models(),sha+".glb"),sha,bmp->{if(g==generation)image.setImageBitmap(bmp);},true);
                p.setOnDemand(true);p.setDemo(demo&&!p.isStaticReference());p.orbit(sharedYaw,sharedZoom);getPreferences(MODE_PRIVATE).edit().putString(side,sha).apply();if(resumed)p.start();
            }catch(Exception|LinkageError e){close();status.setText("BLOCKED: "+e.getMessage());android.util.Log.e(TAG,side+" load",e);}
        }
        void setDemo(boolean v){demo=v;if(renderer!=null){renderer.setDemo(v&&!renderer.isStaticReference());if(!v)renderer.setPose(Collections.emptyMap());}}
        void camera(double degrees,double z){if(renderer!=null)renderer.orbit(degrees,z);}
        void close(){generation++;if(renderer!=null){renderer.close();renderer=null;}}
    }
    @Override public void onCreate(Bundle b){
        super.onCreate(b);models().mkdirs();
        LinearLayout root=new LinearLayout(this);root.setOrientation(1);root.setPadding(12,12,12,12);root.setBackgroundColor(Color.rgb(243,248,244));
        TextView title=new TextView(this);title.setText("AVA Avatar Lab · Compare");title.setTextSize(20);title.setTypeface(null,Typeface.BOLD);root.addView(title);
        TextView note=new TextView(this);note.setText("Select each model independently · synchronized camera");root.addView(note);
        LinearLayout buttons=new LinearLayout(this);root.addView(buttons);
        Button refresh=new Button(this);refresh.setText("Refresh");buttons.addView(refresh,new LinearLayout.LayoutParams(0,-2,1));
        Button swap=new Button(this);swap.setText("Swap");buttons.addView(swap,new LinearLayout.LayoutParams(0,-2,1));
        Switch animate=new Switch(this);animate.setText("Demo");buttons.addView(animate,new LinearLayout.LayoutParams(0,-2,1));
        LinearLayout row=new LinearLayout(this);root.addView(row,new LinearLayout.LayoutParams(-1,0,1));
        left=new Pane(row,"LEFT");right=new Pane(row,"RIGHT");
        refresh.setOnClickListener(v->{left.refresh(left.active);right.refresh(right.active);});
        swap.setOnClickListener(v->{String a=left.active,bh=right.active;if(!a.isEmpty()&&!bh.isEmpty()){left.refresh(bh);right.refresh(a);left.load(bh);right.load(a);}});
        animate.setOnCheckedChangeListener((v,on)->{left.setDemo(on);right.setDemo(on);});
        TextView cameraLabel=new TextView(this);cameraLabel.setText("Shared orbit");root.addView(cameraLabel);
        SeekBar angle=new SeekBar(this);angle.setMax(360);angle.setProgress(180);root.addView(angle);
        TextView zoomLabel=new TextView(this);zoomLabel.setText("Shared zoom");root.addView(zoomLabel);
        SeekBar zoom=new SeekBar(this);zoom.setMax(135);zoom.setProgress(35);root.addView(zoom);
        SeekBar.OnSeekBarChangeListener change=new SeekBar.OnSeekBarChangeListener(){public void onStartTrackingTouch(SeekBar s){}public void onStopTrackingTouch(SeekBar s){}public void onProgressChanged(SeekBar s,int p,boolean u){if(u){double a=angle.getProgress()-180,z=.65+zoom.getProgress()*.01;sharedYaw=a;sharedZoom=z;left.camera(a,z);right.camera(a,z);}}};
        angle.setOnSeekBarChangeListener(change);zoom.setOnSeekBarChangeListener(change);
        setContentView(root);
        String l=getIntent().getStringExtra("left"),r=getIntent().getStringExtra("right");
        if(l==null)l=getPreferences(MODE_PRIVATE).getString("LEFT",null);if(r==null)r=getPreferences(MODE_PRIVATE).getString("RIGHT",null);left.refresh(l);right.refresh(r);if(l!=null&&new File(models(),l+".glb").isFile())left.load(l);if(r!=null&&new File(models(),r+".glb").isFile())right.load(r);
    }
    @Override protected void onResume(){super.onResume();resumed=true;if(left!=null&&left.renderer!=null)left.renderer.start();if(right!=null&&right.renderer!=null)right.renderer.start();}
    @Override protected void onPause(){resumed=false;if(left.renderer!=null)left.renderer.stop();if(right.renderer!=null)right.renderer.stop();super.onPause();}
    @Override protected void onDestroy(){left.close();right.close();super.onDestroy();}
}
