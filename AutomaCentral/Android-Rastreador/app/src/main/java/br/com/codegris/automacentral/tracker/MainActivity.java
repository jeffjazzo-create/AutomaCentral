package br.com.codegris.automacentral.tracker;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.provider.MediaStore;
import android.util.Base64;
import java.io.InputStream;
import java.io.ByteArrayOutputStream;

import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.net.URI;
import java.util.ArrayList;
import java.util.UUID;
import org.json.*;
import android.widget.Spinner;
import android.widget.ArrayAdapter;

public class MainActivity extends Activity {
    private EditText server, code;
    private String photoRun, photoItem; private int photoExisting; private TextView photoCount;

    private TextView status;
    private Button start, stop;
    private final Handler handler=new Handler(Looper.getMainLooper());
    private final Runnable refresh=new Runnable(){public void run(){
        if(status!=null){status.setText(TrackingService.status+"\nPendências locais: "+OfflineStore.pending(MainActivity.this));start.setEnabled(!TrackingService.running);stop.setEnabled(TrackingService.running);}
        handler.postDelayed(this,1000);
    }};
    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    private TextView txt(String text,int size){TextView t=new TextView(this);t.setText(text);t.setTextSize(size);t.setTextColor(Color.rgb(32,43,65));t.setPadding(0,dp(6),0,dp(6));return t;}
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        if(state!=null){photoRun=state.getString("photoRun");photoItem=state.getString("photoItem");photoExisting=state.getInt("photoExisting");}

        ScrollView scroll=new ScrollView(this); LinearLayout col=new LinearLayout(this);col.setOrientation(LinearLayout.VERTICAL);col.setPadding(dp(24),dp(26),dp(24),dp(20));scroll.addView(col);
        TextView title=txt("AutomaCentral • Técnico",26);title.setTypeface(null,android.graphics.Typeface.BOLD);col.addView(title);
        col.addView(txt("Compartilhamento de localização somente durante a visita autorizada. Pode continuar com a tela bloqueada. Uma notificação mostra quando está ativo.",15));
        col.addView(txt("Endereço HTTPS do servidor",14));server=new EditText(this);server.setSingleLine(true);server.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);server.setHint("https://servidor:8093");server.setText(getPreferences(MODE_PRIVATE).getString("server",""));col.addView(server);
        col.addView(txt("Código de pareamento (gerado na visita)",14));code=new EditText(this);code.setSingleLine(true);code.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);code.setHint("Cole o código temporário");code.setSaveEnabled(false);col.addView(code);
        start=new Button(this);start.setText("Iniciar compartilhamento");col.addView(start);stop=new Button(this);stop.setText("Parar compartilhamento");col.addView(stop);
        status=txt("",16);status.setPadding(dp(10),dp(16),dp(10),dp(16));status.setBackgroundColor(Color.rgb(235,241,250));col.addView(status);
        Button work=new Button(this);work.setText("Meu serviço • OS e checklists offline");col.addView(work);work.setOnClickListener(v->workspace());
        Button kit=new Button(this);kit.setText("Kit Técnico de Peças");col.addView(kit);kit.setOnClickListener(v->kit());
        Button exp=new Button(this);exp.setText("Gastos do serviço");col.addView(exp);exp.setOnClickListener(v->expenses());
        Button resume=new Button(this);resume.setText("Retomar visita ativa");col.addView(resume);resume.setOnClickListener(v->resume(false));
        Button sync=new Button(this);sync.setText("Sincronizar e encerrar pendências");col.addView(sync);sync.setOnClickListener(v->resume(true));
        Button discard=new Button(this);discard.setText("Descartar sessão local");col.addView(discard);discard.setOnClickListener(v->{if(TrackingService.running){message("Pare primeiro o rastreamento.");return;}new AlertDialog.Builder(this).setMessage("Descartar a fila local não enviada? Isso não encerra automaticamente a visita no servidor.").setNegativeButton("Cancelar",null).setPositiveButton("Descartar",(a,b)->{OfflineStore.clear(this);message("Sessão local removida.");}).show();});
        col.addView(txt("Se o Android encerrar o aplicativo, a localização estiver desligada ou a rede cair, a transmissão pode parar. Reabra o app e gere outro código se necessário. Não há rastreamento após a visita ou fora do expediente por padrão.",14));
        start.setOnClickListener(v->begin());stop.setOnClickListener(v->startService(new Intent(this,TrackingService.class).setAction(TrackingService.STOP)));
        setContentView(scroll);
        if(Build.VERSION.SDK_INT>=30)scroll.setOnApplyWindowInsetsListener((v,insets)->{android.graphics.Insets bars=insets.getInsets(android.view.WindowInsets.Type.systemBars());v.setPadding(bars.left,bars.top,bars.right,bars.bottom);return insets;});
    }
    @Override protected void onResume(){super.onResume();handler.removeCallbacks(refresh);handler.post(refresh);}
    @Override protected void onPause(){handler.removeCallbacks(refresh);super.onPause();}
    private void resume(boolean sync){
      if(TrackingService.running){message("Rastreamento em andamento. A fila sincroniza automaticamente.");return;}
      if(!allowed()){message("Conceda localização e notificações antes de retomar.");return;}
      try{JSONObject o=OfflineStore.read(this);if(!o.has("token"))throw new Exception("Sem sessão local");if(!sync&&o.optBoolean("stopped"))throw new Exception("Visita parada. Use sincronizar e encerrar.");startForegroundService(new Intent(this,TrackingService.class).setAction(sync?TrackingService.SYNC:TrackingService.RESUME));}catch(Exception e){message(e.getMessage());}
    }
    private void workspace(){
      try{
        JSONObject o=OfflineStore.read(this),w=o.optJSONObject("workspace");
        if(w==null){message("Pareie uma visita com conexão para carregar a OS e os checklists.");return;}
        ScrollView sv=new ScrollView(this);LinearLayout col=new LinearLayout(this);col.setOrientation(LinearLayout.VERTICAL);col.setPadding(dp(20),dp(12),dp(20),dp(12));sv.addView(col);
        col.addView(txt(w.optString("name")+" • "+w.optString("client"),20));col.addView(txt(w.optString("address"),14));Button route=new Button(this);route.setText("Abrir rota no mapa");col.addView(route);route.setOnClickListener(v->{try{startActivity(new Intent(Intent.ACTION_VIEW,android.net.Uri.parse("geo:0,0?q="+android.net.Uri.encode(w.optString("address")))));}catch(Exception ex){message("Nenhum aplicativo de mapas disponível.");}});
        JSONObject os=w.optJSONObject("os");if(os!=null)col.addView(txt("OS "+os.optString("number","")+"\n"+os.optString("title","")+"\n"+os.optString("description",""),16));
        EditText note=new EditText(this);note.setHint("Observação de campo");col.addView(note);Button save=new Button(this);save.setText("Salvar observação na fila");col.addView(save);save.setOnClickListener(v->{try{String n=note.getText().toString().trim();if(n.isEmpty())throw new Exception("Informe observação");OfflineStore.enqueue(this,new JSONObject().put("eventId",UUID.randomUUID().toString()).put("kind","note").put("note",n));note.setText("");message("Salvo localmente. Será enviado quando houver conexão.");}catch(Exception x){message(x.getMessage());}});
        JSONArray runs=w.optJSONArray("checklists");if(runs!=null)for(int i=0;i<runs.length();i++){JSONObject r=runs.getJSONObject(i);Button b=new Button(this);b.setText(r.optString("name")+" • "+r.optString("status"));col.addView(b);b.setOnClickListener(v->check(r));}
        new AlertDialog.Builder(this).setTitle("Serviço em campo").setView(sv).setPositiveButton("Fechar",null).show();
      }catch(Exception e){message("Não foi possível carregar a visita: "+e.getMessage());}
    }
    private void expenses(){
      try{
        JSONObject o=OfflineStore.read(this),w=o.optJSONObject("workspace");if(w==null){message("Pareie a visita primeiro.");return;}
        ScrollView sv=new ScrollView(this);LinearLayout col=new LinearLayout(this);col.setOrientation(LinearLayout.VERTICAL);col.setPadding(dp(20),dp(12),dp(20),dp(12));sv.addView(col);
        col.addView(txt("Gastos vinculados à visita e OS. O administrador deverá aprovar antes de gerar contas a pagar.",15));
        Spinner sp=new Spinner(this);sp.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"Estacionamento","Almoço","Pedágio","Combustível","Transporte","Outros"}));col.addView(sp);
        EditText name=new EditText(this);name.setHint("Descrição");col.addView(name);EditText amount=new EditText(this);amount.setHint("Valor R$");amount.setInputType(InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_FLAG_DECIMAL);col.addView(amount);EditText notes=new EditText(this);notes.setHint("Observações");col.addView(notes);
        JSONArray old=w.optJSONArray("expenses");if(old!=null)for(int j=0;j<old.length();j++){JSONObject x=old.getJSONObject(j);col.addView(txt(x.optString("name")+" • R$ "+x.optString("amount")+" • "+x.optString("status"),14));}
        AlertDialog dialog=new AlertDialog.Builder(this).setTitle("Gastos de campo").setView(sv).setNegativeButton("Fechar",null).setPositiveButton("Salvar na fila",null).create();
        dialog.setOnShowListener(z->dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{try{String title=name.getText().toString().trim();java.math.BigDecimal n=new java.math.BigDecimal(amount.getText().toString().replace(',','.'));if(title.isEmpty()||n.signum()<=0)throw new Exception("Informe descrição e valor positivo");OfflineStore.enqueue(this,new JSONObject().put("eventId",UUID.randomUUID().toString()).put("kind","expense").put("type",String.valueOf(sp.getSelectedItem())).put("name",title).put("amount",n.toPlainString()).put("notes",notes.getText().toString()));dialog.dismiss();message("Gasto salvo localmente. Será enviado para aprovação.");}catch(Exception ex){message(ex.getMessage());}}));dialog.show();
      }catch(Exception e){message(e.getMessage());}
    }
    private void kit(){
      try{
        JSONObject o=OfflineStore.read(this),w=o.optJSONObject("workspace");
        if(w==null){message("Pareie uma visita para carregar o kit.");return;}
        JSONObject os=w.optJSONObject("os");
        boolean can=os!=null&&!os.optString("id").isEmpty()&&!os.isNull("id")&&!os.optBoolean("posted")&&!"Pronto".equals(os.optString("status"))&&!"Cancelado".equals(os.optString("status"));
        ScrollView sv=new ScrollView(this);LinearLayout col=new LinearLayout(this);col.setOrientation(LinearLayout.VERTICAL);col.setPadding(dp(20),dp(10),dp(20),dp(10));sv.addView(col);
        col.addView(txt("OS "+(can?os.optString("number",os.optString("name")):"não disponível para consumo"),17));
        col.addView(txt("Saldo da última sincronização. Baixas offline serão conferidas pelo servidor antes de vincular à OS.",14));
        JSONArray items=w.optJSONArray("kit"),pending=o.optJSONArray("fields");
        if(items==null||items.length()==0)col.addView(txt("Nenhuma peça no kit.",15));
        if(items!=null)for(int i=0;i<items.length();i++){
          JSONObject b=items.getJSONObject(i);String id=b.getString("id");double queued=0;
          if(pending!=null)for(int j=0;j<pending.length();j++){JSONObject e=pending.getJSONObject(j);if("kit-use".equals(e.optString("kind"))&&id.equals(e.optString("balance")))queued+=e.optDouble("quantity",0);}
          double available=Math.max(0,b.optDouble("quantity")-queued);
          col.addView(txt(b.optString("name")+" • "+b.optString("sku","")+"\n"+(b.isNull("serial")?"":b.optString("serial",""))+"  Lote: "+b.optString("lot","")+"\nDisponível local: "+available+" | Pendente: "+queued,15));
          Button use=new Button(this);use.setText("Usar nesta OS");use.setEnabled(can&&available>0&&!o.optBoolean("stopped"));col.addView(use);
          use.setOnClickListener(v->{
            EditText q=new EditText(this);q.setInputType(InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_FLAG_DECIMAL);q.setText("1");
            AlertDialog dlg=new AlertDialog.Builder(this).setTitle("Baixa • "+b.optString("name")).setView(q).setNegativeButton("Cancelar",null).setPositiveButton("Registrar",null).create();
            dlg.setOnShowListener(z->dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(z2->{try{
              java.math.BigDecimal n=new java.math.BigDecimal(q.getText().toString().replace(',','.'));
              if(n.signum()<=0||n.doubleValue()>available)throw new Exception("Quantidade acima do saldo local ou inválida");
              if(!b.isNull("serial")&&!b.optString("serial").isEmpty()&&n.compareTo(java.math.BigDecimal.ONE)!=0)throw new Exception("Série individual exige uma unidade");
              OfflineStore.enqueue(this,new JSONObject().put("eventId",UUID.randomUUID().toString()).put("kind","kit-use").put("balance",id).put("quantity",n.toPlainString()));
              use.setEnabled(false);dlg.dismiss();message("Baixa enfileirada para a OS. Reabra o kit para conferir o saldo local.");
            }catch(Exception ex){message(ex.getMessage());}}));dlg.show();
          });
        }
        JSONArray uses=w.optJSONArray("kituses");if(uses!=null&&uses.length()>0){col.addView(txt("Consumos sincronizados nesta OS",17));for(int i=0;i<uses.length();i++){JSONObject x=uses.getJSONObject(i);col.addView(txt(x.optString("name")+" • "+x.optString("quantity")+" • "+x.optString("status"),14));}}
        new AlertDialog.Builder(this).setTitle("Kit Técnico de Peças").setView(sv).setPositiveButton("Fechar",null).show();
      }catch(Exception e){message("Kit indisponível: "+e.getMessage());}
    }
    @Override protected void onSaveInstanceState(Bundle b){super.onSaveInstanceState(b);b.putString("photoRun",photoRun);b.putString("photoItem",photoItem);b.putInt("photoExisting",photoExisting);}
    private void pickPhoto(String run,String item,int existing,TextView count,boolean camera){
      photoRun=run;photoItem=item;photoExisting=existing;photoCount=count;
      try{Intent i=camera?new Intent(MediaStore.ACTION_IMAGE_CAPTURE):new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("image/*").addCategory(Intent.CATEGORY_OPENABLE);startActivityForResult(i,camera?70:71);}catch(Exception e){message("Não foi possível abrir a câmera/galeria.");}
    }
    @Override protected void onActivityResult(int req,int result,Intent data){
      super.onActivityResult(req,result,data);if((req!=70&&req!=71)||result!=RESULT_OK||data==null||photoRun==null)return;
      try{
        Bitmap image;
        if(req==70){image=(Bitmap)data.getExtras().get("data");}
        else{BitmapFactory.Options opt=new BitmapFactory.Options();opt.inJustDecodeBounds=true;try(InputStream in=getContentResolver().openInputStream(data.getData())){BitmapFactory.decodeStream(in,null,opt);}opt.inSampleSize=1;while(Math.max(opt.outWidth,opt.outHeight)/opt.inSampleSize>1600)opt.inSampleSize*=2;opt.inJustDecodeBounds=false;try(InputStream in=getContentResolver().openInputStream(data.getData())){image=BitmapFactory.decodeStream(in,null,opt);}}
        if(image==null)throw new Exception("Imagem não disponível");
        float scale=Math.min(1f,1280f/Math.max(image.getWidth(),image.getHeight()));if(scale<1)image=Bitmap.createScaledBitmap(image,Math.max(1,(int)(image.getWidth()*scale)),Math.max(1,(int)(image.getHeight()*scale)),true);
        ByteArrayOutputStream out=new ByteArrayOutputStream();image.compress(Bitmap.CompressFormat.JPEG,76,out);image.recycle();
        OfflineStore.addPhoto(this,photoRun,photoItem,Base64.encodeToString(out.toByteArray(),Base64.NO_WRAP),photoExisting);
        JSONArray a=OfflineStore.draft(this,photoRun).optJSONArray(photoItem);if(photoCount!=null)photoCount.setText("Fotos: "+photoExisting+" enviadas / "+(a==null?0:a.length())+" locais");message("Foto salva de forma criptografada. Salve o checklist para colocá-la na fila.");
      }catch(Exception e){message("Foto não salva: "+e.getMessage());}
    }
    private void check(JSONObject run){
      if("Concluído".equals(run.optString("status"))){message("Checklist concluído.");return;}
      try{
        ScrollView sv=new ScrollView(this);LinearLayout col=new LinearLayout(this);col.setOrientation(LinearLayout.VERTICAL);col.setPadding(dp(20),dp(10),dp(20),dp(10));sv.addView(col);
        java.util.LinkedHashMap<String,android.view.View> vals=new java.util.LinkedHashMap<>();java.util.LinkedHashMap<String,EditText> notes=new java.util.LinkedHashMap<>();JSONObject old=run.optJSONObject("answers");JSONArray sections=run.getJSONArray("sections");
        for(int i=0;i<sections.length();i++){JSONObject sec=sections.getJSONObject(i);col.addView(txt(sec.optString("name"),19));JSONArray items=sec.getJSONArray("items");for(int j=0;j<items.length();j++){JSONObject q=items.getJSONObject(j);String id=q.getString("id"),type=q.optString("type");col.addView(txt(q.optString("name")+(q.optBoolean("required")?" *":""),15));JSONObject prior=old==null?null:old.optJSONObject(id);String value=prior==null?"":prior.optString("value"),n=prior==null?"":prior.optString("note");
          if(type.equals("Conformidade")||type.equals("Escolha única")){ArrayList<String> opts=new ArrayList<>();opts.add("");if(type.equals("Conformidade")){opts.add("Conforme");opts.add("Não conforme");opts.add("Não aplicável");}else{JSONArray x=q.optJSONArray("options");if(x!=null)for(int z=0;z<x.length();z++)opts.add(x.optString(z));}Spinner sp=new Spinner(this);sp.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,opts));sp.setSelection(Math.max(0,opts.indexOf(value)));col.addView(sp);vals.put(id,sp);}
          else{EditText e=new EditText(this);e.setText(value);e.setHint(type.equals("Foto")?"Adicione a foto abaixo":"Resposta ("+type+")");if(type.equals("Foto"))e.setEnabled(false);col.addView(e);vals.put(id,e);}
          int existing=prior==null||prior.optJSONArray("photos")==null?0:prior.optJSONArray("photos").length();JSONArray drafts=OfflineStore.draft(this,run.getString("id")).optJSONArray(id);
          TextView count=txt("Fotos: "+existing+" enviadas / "+(drafts==null?0:drafts.length())+" locais"+(q.optBoolean("photoRequired")?" • obrigatória":""),13);col.addView(count);
          LinearLayout buttons=new LinearLayout(this);Button cam=new Button(this);cam.setText("Câmera");buttons.addView(cam);Button gal=new Button(this);gal.setText("Galeria");buttons.addView(gal);col.addView(buttons);cam.setOnClickListener(v->pickPhoto(run.optString("id"),id,existing,count,true));gal.setOnClickListener(v->pickPhoto(run.optString("id"),id,existing,count,false));
          EditText e=new EditText(this);e.setHint("Observação");e.setText(n);col.addView(e);notes.put(id,e);
        }}
        AlertDialog dialog=new AlertDialog.Builder(this).setTitle(run.optString("name")).setView(sv).setNegativeButton("Fechar",null).setNeutralButton("Salvar rascunho",null).setPositiveButton("Concluir",null).create();dialog.setOnShowListener(x->{for(int which:new int[]{AlertDialog.BUTTON_NEUTRAL,AlertDialog.BUTTON_POSITIVE})dialog.getButton(which).setOnClickListener(v->{try{JSONObject answers=new JSONObject();for(String id:vals.keySet()){android.view.View e=vals.get(id);String value=e instanceof Spinner?String.valueOf(((Spinner)e).getSelectedItem()):((EditText)e).getText().toString();answers.put(id,new JSONObject().put("value",value).put("note",notes.get(id).getText().toString()));}OfflineStore.enqueue(this,new JSONObject().put("eventId",UUID.randomUUID().toString()).put("kind","checklist").put("id",run.getString("id")).put("baseUpdated",run.optString("updated")).put("answers",answers).put("complete",which==AlertDialog.BUTTON_POSITIVE));dialog.dismiss();message("Operação na fila. A conclusão depende da validação do servidor.");}catch(Exception e){message(e.getMessage());}});});dialog.show();
      }catch(Exception e){message(e.getMessage());}
    }
    private void message(String s){new AlertDialog.Builder(this).setMessage(s).setPositiveButton("OK",null).show();}
    private boolean allowed(){
        return (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION)==PackageManager.PERMISSION_GRANTED||checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION)==PackageManager.PERMISSION_GRANTED)
          && (Build.VERSION.SDK_INT<33||checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)==PackageManager.PERMISSION_GRANTED);
    }
    private void begin(){
        if(TrackingService.running)return;
        try{if(OfflineStore.read(this).has("token")){message("Sincronize ou descarte explicitamente a sessão anterior antes de parear.");return;}}catch(Exception e){message("Fila local indisponível.");return;}
        final String origin;
        try {
            URI u=new URI(server.getText().toString().trim());
            if(!"https".equalsIgnoreCase(u.getScheme())||u.getHost()==null||u.getUserInfo()!=null||u.getQuery()!=null||u.getFragment()!=null||!(u.getPath().isEmpty()||u.getPath().equals("/")))throw new Exception();
            origin=new URI("https",null,u.getHost(),u.getPort(),null,null,null).toString();
        } catch(Exception e){message("Informe apenas a origem HTTPS do servidor, com certificado confiável.");return;}
        String token=code.getText().toString().trim();
        if(!token.matches("[A-Za-z0-9_-]{35,100}")){message("Código inválido. Gere o código na visita aberta.");return;}
        if(!allowed()){
            ArrayList<String> permissions=new ArrayList<>();
            if(checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION)!=PackageManager.PERMISSION_GRANTED&&checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION)!=PackageManager.PERMISSION_GRANTED){permissions.add(Manifest.permission.ACCESS_FINE_LOCATION);permissions.add(Manifest.permission.ACCESS_COARSE_LOCATION);}
            if(Build.VERSION.SDK_INT>=33&&checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)permissions.add(Manifest.permission.POST_NOTIFICATIONS);
            requestPermissions(permissions.toArray(new String[0]),42);return;
        }
        android.app.NotificationManager nm=getSystemService(android.app.NotificationManager.class);
        if(!nm.areNotificationsEnabled()){message("Ative as notificações para tornar o rastreamento visível.");return;}
        new AlertDialog.Builder(this).setTitle("Confirmar compartilhamento")
            .setMessage("A localização será transmitida para a empresa durante a visita, inclusive com o celular bloqueado. Você pode interromper a qualquer momento pela notificação. O código expira e a visita encerrada cancela o acesso. Continuar?")
            .setNegativeButton("Cancelar",null).setPositiveButton("Iniciar",(x,y)->{
                try {
                    getPreferences(MODE_PRIVATE).edit().putString("server",origin).apply();
                    Intent i=new Intent(this,TrackingService.class).setAction(TrackingService.START).putExtra("server",origin).putExtra("token",token);
                    startForegroundService(i);code.setText("");start.setEnabled(false);
                }catch(Exception e){message("Não foi possível iniciar o serviço. Mantenha a tela aberta e tente novamente.");}
            }).show();
    }
    @Override public void onRequestPermissionsResult(int request,String[] permissions,int[] results){
        super.onRequestPermissionsResult(request,permissions,results);
        if(request==42){if(allowed())begin();else message("Localização e notificações são necessárias para o compartilhamento visível.");}
    }
}
