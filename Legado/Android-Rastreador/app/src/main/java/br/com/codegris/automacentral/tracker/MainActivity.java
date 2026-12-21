package br.com.codegris.automacentral.tracker;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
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

public class MainActivity extends Activity {
    private EditText server, code;
    private TextView status;
    private Button start, stop;
    private final Handler handler=new Handler(Looper.getMainLooper());
    private final Runnable refresh=new Runnable(){public void run(){
        if(status!=null){status.setText(TrackingService.status);start.setEnabled(!TrackingService.running);stop.setEnabled(TrackingService.running);}
        handler.postDelayed(this,1000);
    }};
    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    private TextView txt(String text,int size){TextView t=new TextView(this);t.setText(text);t.setTextSize(size);t.setTextColor(Color.rgb(32,43,65));t.setPadding(0,dp(6),0,dp(6));return t;}
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        ScrollView scroll=new ScrollView(this); LinearLayout col=new LinearLayout(this);col.setOrientation(LinearLayout.VERTICAL);col.setPadding(dp(24),dp(26),dp(24),dp(20));scroll.addView(col);
        TextView title=txt("AutomaCentral • Visita",26);title.setTypeface(null,android.graphics.Typeface.BOLD);col.addView(title);
        col.addView(txt("Compartilhamento de localização somente durante a visita autorizada. Pode continuar com a tela bloqueada. Uma notificação mostra quando está ativo.",15));
        col.addView(txt("Endereço HTTPS do servidor",14));server=new EditText(this);server.setSingleLine(true);server.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);server.setHint("https://servidor:8093");server.setText(getPreferences(MODE_PRIVATE).getString("server",""));col.addView(server);
        col.addView(txt("Código de pareamento (gerado na visita)",14));code=new EditText(this);code.setSingleLine(true);code.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);code.setHint("Cole o código temporário");code.setSaveEnabled(false);col.addView(code);
        start=new Button(this);start.setText("Iniciar compartilhamento");col.addView(start);stop=new Button(this);stop.setText("Parar compartilhamento");col.addView(stop);
        status=txt("",16);status.setPadding(dp(10),dp(16),dp(10),dp(16));status.setBackgroundColor(Color.rgb(235,241,250));col.addView(status);
        col.addView(txt("Se o Android encerrar o aplicativo, a localização estiver desligada ou a rede cair, a transmissão pode parar. Reabra o app e gere outro código se necessário. Não há rastreamento após a visita ou fora do expediente por padrão.",14));
        start.setOnClickListener(v->begin());stop.setOnClickListener(v->startService(new Intent(this,TrackingService.class).setAction(TrackingService.STOP)));
        setContentView(scroll);
        if(Build.VERSION.SDK_INT>=30)scroll.setOnApplyWindowInsetsListener((v,insets)->{android.graphics.Insets bars=insets.getInsets(android.view.WindowInsets.Type.systemBars());v.setPadding(bars.left,bars.top,bars.right,bars.bottom);return insets;});
    }
    @Override protected void onResume(){super.onResume();handler.removeCallbacks(refresh);handler.post(refresh);}
    @Override protected void onPause(){handler.removeCallbacks(refresh);super.onPause();}
    private void message(String s){new AlertDialog.Builder(this).setMessage(s).setPositiveButton("OK",null).show();}
    private boolean allowed(){
        return (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION)==PackageManager.PERMISSION_GRANTED||checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION)==PackageManager.PERMISSION_GRANTED)
          && (Build.VERSION.SDK_INT<33||checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)==PackageManager.PERMISSION_GRANTED);
    }
    private void begin(){
        if(TrackingService.running)return;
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
