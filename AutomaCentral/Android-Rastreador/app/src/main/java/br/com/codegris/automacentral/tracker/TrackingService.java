package br.com.codegris.automacentral.tracker;

import android.Manifest;
import android.app.*;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ServiceInfo;
import android.location.*;
import android.os.*;
import org.json.JSONObject;
import org.json.JSONArray;
import java.util.UUID;
import javax.net.ssl.HttpsURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.io.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;

public class TrackingService extends Service implements LocationListener {
    public static final String START="start", STOP="stop", RESUME="resume", SYNC="sync";
    private static final String CHANNEL="visit_tracking";
    private static final int NOTIFICATION_ID=601;
    public static volatile boolean running=false;
    public static volatile String status="Compartilhamento desligado.";
    private final Handler handler=new Handler(Looper.getMainLooper());
    private final ExecutorService network=Executors.newSingleThreadExecutor();
    private final AtomicBoolean busy=new AtomicBoolean(false);
    private volatile boolean stopping=false, authorized=false;
    private volatile Location latest;
    private volatile String server,token;
    private volatile long deadline=0;
    private LocationManager location;
    private NotificationManager notifications;
    private final Runnable ticker=new Runnable(){public void run(){
        if(stopping)return;
        if(deadline!=0&&SystemClock.elapsedRealtime()>=deadline){finish("Tempo máximo da visita atingido.",true);return;}
        if(!notificationAllowed()){finish("Notificações desativadas. Compartilhamento encerrado.",true);return;}
        if(authorized)sendPoint();
        handler.postDelayed(this,30000);
    }};
    @Override public IBinder onBind(Intent i){return null;}
    @Override public void onCreate(){
        super.onCreate();notifications=getSystemService(NotificationManager.class);
        NotificationChannel channel=new NotificationChannel(CHANNEL,"Localização durante visita",NotificationManager.IMPORTANCE_LOW);
        channel.setDescription("Indica quando a localização está sendo compartilhada e permite parar.");
        notifications.createNotificationChannel(channel);
        location=getSystemService(LocationManager.class);
    }
    private boolean notificationAllowed(){NotificationChannel c=notifications.getNotificationChannel(CHANNEL);return notifications.areNotificationsEnabled()&&c!=null&&c.getImportance()!=NotificationManager.IMPORTANCE_NONE;}
    private Notification notification(String text){
        PendingIntent open=PendingIntent.getActivity(this,1,new Intent(this,MainActivity.class),PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT);
        PendingIntent stop=PendingIntent.getService(this,2,new Intent(this,TrackingService.class).setAction(STOP),PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT);
        return new Notification.Builder(this,CHANNEL).setContentTitle("AutomaCentral • visita").setContentText(text)
            .setSmallIcon(R.drawable.ic_tracker).setOngoing(true).setOnlyAlertOnce(true).setContentIntent(open)
            .addAction(new Notification.Action.Builder(R.drawable.ic_tracker,"Parar",stop).build()).build();
    }
    private void state(String s){status=s;if(running&&!stopping)try{notifications.notify(NOTIFICATION_ID,notification(s));}catch(Exception ignored){}}
    @Override public int onStartCommand(Intent i,int flags,int startId){
        if(i==null){stopSelf();return START_NOT_STICKY;}
        if(STOP.equals(i.getAction())){finish("Compartilhamento encerrado.",true);return START_NOT_STICKY;}
        if(running)return START_NOT_STICKY;
        boolean resume=RESUME.equals(i.getAction())||SYNC.equals(i.getAction()), syncOnly=SYNC.equals(i.getAction());
        if(!START.equals(i.getAction())&&!resume)return START_NOT_STICKY;
        try {
          if(resume){JSONObject saved=OfflineStore.read(this);server=saved.optString("server");token=saved.optString("token");if(saved.optLong("expires")<=System.currentTimeMillis())throw new IOException("Sessão expirada");}
          else {if(OfflineStore.read(this).has("token"))throw new IOException("Sincronize ou descarte explicitamente a visita anterior");server=i.getStringExtra("server");token=i.getStringExtra("token");}
        }catch(Exception ex){status=ex.getMessage();stopSelf();return START_NOT_STICKY;}
        if(server==null||!server.startsWith("https://")||token==null||!notificationAllowed()){stopSelf();return START_NOT_STICKY;}
        running=true;stopping=false;status="Conectando à visita…";
        try{
            Notification n=notification(status);
            if(Build.VERSION.SDK_INT>=29)startForeground(NOTIFICATION_ID,n,ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION);
            else startForeground(NOTIFICATION_ID,n);
        }catch(Exception e){running=false;status="Não foi possível iniciar. Verifique as permissões.";stopSelf();return START_NOT_STICKY;}
        network.execute(()->{
            try{
                JSONObject r=post(new JSONObject().put("action",resume?"workspace":"start"));
                if(!r.optBoolean("active"))throw new SecurityException("Visita não autorizada");
                deadline=SystemClock.elapsedRealtime()+Math.max(1,r.optLong("expiresIn",43200))*1000;
                synchronized(OfflineStore.class){
                    JSONObject o=resume?OfflineStore.read(this):new JSONObject();
                    o.put("server",server).put("token",token).put("expires",System.currentTimeMillis()+Math.max(1,r.optLong("expiresIn",43200))*1000);
                    if(r.has("workspace"))o.put("workspace",r.getJSONObject("workspace"));OfflineStore.write(this,o);
                    if(syncOnly||o.optBoolean("stopped")){authorized=true;handler.post(()->finish("Sincronização encerrada.",true));return;}
                }
                authorized=true;handler.post(()->{if(!stopping)startLocation();});
            }catch(Exception e){handler.post(()->finish("Falha na conexão ou autorização. Confira HTTPS, visita e código.",false));}
        });
        return START_NOT_STICKY; // sem reinício invisível após parada ou reinicialização
    }
    private void startLocation(){
        try{
            boolean fine=checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION)==PackageManager.PERMISSION_GRANTED;
            boolean coarse=checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION)==PackageManager.PERMISSION_GRANTED;
            if(!fine&&!coarse)throw new SecurityException();
            boolean any=false;
            if(fine&&location.isProviderEnabled(LocationManager.GPS_PROVIDER)){location.requestLocationUpdates(LocationManager.GPS_PROVIDER,15000,0,this,Looper.getMainLooper());any=true;}
            if(location.isProviderEnabled(LocationManager.NETWORK_PROVIDER)){location.requestLocationUpdates(LocationManager.NETWORK_PROVIDER,15000,0,this,Looper.getMainLooper());any=true;}
            if(!any){finish("Ative a localização do celular e gere novo código.",true);return;}
            state("Ativo • aguardando localização");handler.post(ticker);
        }catch(Exception e){finish("Localização não autorizada ou indisponível.",true);}
    }
    @Override public void onLocationChanged(Location l){if(l!=null&&l.hasAccuracy())latest=new Location(l);}
    @Override public void onProviderDisabled(String provider){if(!location.isProviderEnabled(LocationManager.GPS_PROVIDER)&&!location.isProviderEnabled(LocationManager.NETWORK_PROVIDER))finish("Localização desligada.",true);}
    @Override public void onProviderEnabled(String provider){}
    @Override public void onStatusChanged(String p,int s,Bundle extras){}
    private long lastQueued=0;
    private void capture() throws Exception {
      Location l=latest;
      if(l==null||SystemClock.elapsedRealtimeNanos()-l.getElapsedRealtimeNanos()>=120_000_000_000L||l.getTime()<=lastQueued)return;
      synchronized(OfflineStore.class){
        JSONObject o=OfflineStore.read(this);JSONArray a=OfflineStore.list(o,"points");
        if(a.length()>=1500){state("Fila de GPS cheia • sincronize");return;}
        a.put(new JSONObject().put("eventId",UUID.randomUUID().toString()).put("lat",l.getLatitude()).put("lon",l.getLongitude()).put("accuracy",l.getAccuracy()).put("capturedAt",l.getTime()));
        OfflineStore.write(this,o);lastQueued=l.getTime();
      }
    }
    private void drain()throws Exception{
      while(true){
        JSONArray batch=new JSONArray();
        synchronized(OfflineStore.class){JSONArray pts=OfflineStore.list(OfflineStore.read(this),"points");for(int n=0;n<Math.min(120,pts.length());n++)batch.put(pts.getJSONObject(n));}
        if(batch.length()==0)break;
        post(new JSONObject().put("action","batch").put("points",batch));
        synchronized(OfflineStore.class){JSONObject o=OfflineStore.read(this);JSONArray pts=OfflineStore.list(o,"points");for(int n=0;n<batch.length();n++)pts.remove(0);OfflineStore.write(this,o);}
      }
      while(true){
        JSONObject f;
        synchronized(OfflineStore.class){JSONArray q=OfflineStore.list(OfflineStore.read(this),"fields");if(q.length()==0)break;f=q.getJSONObject(0);}
        JSONObject r=post(f.put("action","field-sync"));
        synchronized(OfflineStore.class){JSONObject o=OfflineStore.read(this);OfflineStore.list(o,"fields").remove(0);if(r.has("workspace"))o.put("workspace",r.getJSONObject("workspace"));OfflineStore.write(this,o);}
      }
    }
    private long lastWorkspace=0;
    private void sendPoint(){
        if(!busy.compareAndSet(false,true))return;
        network.execute(()->{
            try{
                if(stopping)return;
                capture();drain();boolean refreshWorkspace=System.currentTimeMillis()-lastWorkspace>60000;JSONObject r=post(new JSONObject().put("action",refreshWorkspace?"workspace":"heartbeat"));
                if(refreshWorkspace&&r.has("workspace")){synchronized(OfflineStore.class){JSONObject o=OfflineStore.read(this);o.put("workspace",r.getJSONObject("workspace"));OfflineStore.write(this,o);}lastWorkspace=System.currentTimeMillis();}
                if(!r.optBoolean("active"))throw new SecurityException("Encerrado");
                handler.post(()->state("Ativo • sincronizado"));
            }catch(SecurityException e){handler.post(()->finish("Visita ou autorização encerrada pelo servidor.",false));}
            catch(Rejected e){handler.post(()->state("Conferência pendente: "+e.getMessage()+" • dados locais preservados."));}
            catch(Exception e){handler.post(()->state("Fila offline: "+OfflineStore.pending(this)+" • aguardando sincronização"));}
            finally{busy.set(false);}
        });
    }
    private static class Rejected extends IOException {Rejected(String text){super(text);}}
    private JSONObject post(JSONObject data)throws Exception{
        HttpsURLConnection c=(HttpsURLConnection)new URL(server+"/api/visit-mobile").openConnection();
        try{
            c.setConnectTimeout(10000);c.setReadTimeout(10000);c.setInstanceFollowRedirects(false);c.setRequestMethod("POST");c.setDoOutput(true);
            c.setRequestProperty("Authorization","Bearer "+token);c.setRequestProperty("Content-Type","application/json");
            byte[] bytes=data.toString().getBytes(StandardCharsets.UTF_8);c.setFixedLengthStreamingMode(bytes.length);
            try(OutputStream out=c.getOutputStream()){out.write(bytes);}
            int result=c.getResponseCode();if(result==401||result==403)throw new SecurityException("Sem autorização");
            if(result==400||result==409){String msg="Servidor recusou a operação";try(InputStream in=c.getErrorStream();ByteArrayOutputStream out=new ByteArrayOutputStream()){if(in!=null){byte[] buf=new byte[1024];int n;while((n=in.read(buf))!=-1&&out.size()<8192)out.write(buf,0,n);msg=new JSONObject(out.toString("UTF-8")).optString("error",msg);}}catch(Exception ignored){}throw new Rejected(msg);}
            if(result!=200)throw new IOException("HTTP "+result);
            try(InputStream in=c.getInputStream();ByteArrayOutputStream out=new ByteArrayOutputStream()){byte[] buf=new byte[2048];int n;while((n=in.read(buf))!=-1){out.write(buf,0,n);if(out.size()>2_000_000)throw new IOException("Resposta inválida");}return new JSONObject(out.toString("UTF-8"));}
        }finally{c.disconnect();}
    }
    private void finish(String reason,boolean sendStop){
        if(stopping)return;stopping=true;authorized=false;status=reason;
        handler.removeCallbacks(ticker);try{location.removeUpdates(this);}catch(Exception ignored){}
        latest=null;
        if(sendStop&&server!=null&&token!=null){
            network.execute(()->{
                String finalReason=reason;
                try{synchronized(OfflineStore.class){JSONObject o=OfflineStore.read(this);if(o.has("token")){o.put("stopped",true);OfflineStore.write(this,o);}}drain();if(OfflineStore.hasDrafts(this))throw new IOException("Salve os checklists com fotos antes de encerrar");post(new JSONObject().put("action","stop"));OfflineStore.clear(this);}catch(Exception ignored){finalReason=reason+" Pendências mantidas no aparelho; sincronize depois.";}
                final String result=finalReason;handler.post(()->endLocal(result));
            });
        }else {try{synchronized(OfflineStore.class){JSONObject o=OfflineStore.read(this);if(o.has("token")){o.put("stopped",true);OfflineStore.write(this,o);}}}catch(Exception ignored){}endLocal(reason);}
    }
    private void endLocal(String reason){token=null;running=false;status=reason;stopForeground(STOP_FOREGROUND_REMOVE);stopSelf();}
    @Override public void onDestroy(){
        handler.removeCallbacksAndMessages(null);try{location.removeUpdates(this);}catch(Exception ignored){}
        network.shutdownNow();latest=null;token=null;running=false;authorized=false;
        stopForeground(STOP_FOREGROUND_REMOVE);super.onDestroy();
    }
}
