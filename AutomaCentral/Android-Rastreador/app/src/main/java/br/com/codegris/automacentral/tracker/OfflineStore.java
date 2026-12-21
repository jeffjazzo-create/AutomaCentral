package br.com.codegris.automacentral.tracker;
import android.content.Context;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.AtomicFile;
import org.json.*;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;
import java.security.KeyStore;
import java.io.*;
import java.nio.charset.StandardCharsets;

final class OfflineStore {
 private static final String ALIAS="ac-field-queue-v65";
 private static AtomicFile file(Context c){return new AtomicFile(new File(c.getFilesDir(),"field-queue65.enc"));}
 private static javax.crypto.SecretKey key() throws Exception {
  KeyStore ks=KeyStore.getInstance("AndroidKeyStore");ks.load(null);
  if(!ks.containsAlias(ALIAS)){KeyGenerator g=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore");g.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT).setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());return g.generateKey();}
  return (javax.crypto.SecretKey)ks.getKey(ALIAS,null);
 }
 static synchronized JSONObject read(Context c)throws Exception{
  AtomicFile f=file(c);if(!f.getBaseFile().exists())return new JSONObject();
  byte[] raw=f.readFully();if(raw.length<29)throw new IOException("Fila inválida");
  Cipher x=Cipher.getInstance("AES/GCM/NoPadding");x.init(Cipher.DECRYPT_MODE,key(),new GCMParameterSpec(128,raw,0,12));
  return new JSONObject(new String(x.doFinal(raw,12,raw.length-12),StandardCharsets.UTF_8));
 }
 static synchronized void write(Context c,JSONObject o)throws Exception{
  Cipher x=Cipher.getInstance("AES/GCM/NoPadding");x.init(Cipher.ENCRYPT_MODE,key());byte[] plain=o.toString().getBytes(StandardCharsets.UTF_8);if(plain.length>40_000_000)throw new IOException("Fila cheia; sincronize antes.");byte[] payload=x.doFinal(plain);
  AtomicFile f=file(c);FileOutputStream out=f.startWrite();try{out.write(x.getIV());out.write(payload);f.finishWrite(out);}catch(Exception e){f.failWrite(out);throw e;}
 }
 static synchronized void clear(Context c){file(c).delete();}
 static JSONArray list(JSONObject o,String k)throws JSONException {JSONArray a=o.optJSONArray(k);if(a==null){a=new JSONArray();o.put(k,a);}return a;}
 static synchronized boolean hasDrafts(Context c)throws Exception{JSONObject d=read(c).optJSONObject("photoDrafts");return d!=null&&d.length()>0;}
 static synchronized int pending(Context c){try{JSONObject o=read(c);return list(o,"points").length()+list(o,"fields").length()+(o.optBoolean("stopped")?1:0)+(hasDrafts(c)?1:0);}catch(Exception ex){return -1;}}
 static synchronized JSONObject draft(Context c,String run)throws Exception{
  JSONObject d=read(c).optJSONObject("photoDrafts");JSONObject r=d==null?null:d.optJSONObject(run);return r==null?new JSONObject():r;
 }
 static synchronized void addPhoto(Context c,String run,String item,String raw,int existing)throws Exception{
  JSONObject o=read(c);if(!o.has("token")||o.optBoolean("stopped")||System.currentTimeMillis()>o.optLong("expires"))throw new IOException("Visita não ativa");
  for(int i=0;i<list(o,"fields").length();i++)if(run.equals(list(o,"fields").getJSONObject(i).optString("id")))throw new IOException("Sincronize o checklist antes de adicionar outras fotos.");
  JSONObject d=o.optJSONObject("photoDrafts");if(d==null){d=new JSONObject();o.put("photoDrafts",d);}
  JSONObject r=d.optJSONObject(run);if(r==null){r=new JSONObject();d.put(run,r);}
  JSONArray a=list(r,item);if(existing+a.length()>=5)throw new IOException("Limite de cinco fotos por item.");a.put(raw);write(c,o);
 }
 static synchronized void enqueue(Context c,JSONObject item)throws Exception{
  JSONObject o=read(c);if(!o.has("token")||System.currentTimeMillis()>o.optLong("expires"))throw new IOException("Visita não está ativa");
  JSONArray a=list(o,"fields");if(a.length()>=100)throw new IOException("Limite da fila. Sincronize antes.");
  if("checklist".equals(item.optString("kind")))for(int i=0;i<a.length();i++)if(item.optString("id").equals(a.getJSONObject(i).optString("id")))throw new IOException("Já existe alteração pendente para este checklist; sincronize primeiro.");
  if("checklist".equals(item.optString("kind"))){JSONObject drafts=o.optJSONObject("photoDrafts");if(drafts!=null){JSONObject photos=drafts.optJSONObject(item.optString("id"));if(photos!=null){int size=photos.toString().length(),count=0;java.util.Iterator<String> keys=photos.keys();while(keys.hasNext())count+=photos.getJSONArray(keys.next()).length();if(size>12_000_000||count>20)throw new IOException("Limite de 20 fotos por envio. Envie rascunho antes.");item.put("photos",photos);drafts.remove(item.optString("id"));}}}
  if("kit-use".equals(item.optString("kind"))){
   if(o.optBoolean("stopped"))throw new IOException("Visita parada");
   JSONObject w=o.optJSONObject("workspace");JSONArray kit=w==null?null:w.optJSONArray("kit");String id=item.getString("balance");java.math.BigDecimal available=java.math.BigDecimal.ZERO;
   if(kit!=null)for(int i=0;i<kit.length();i++){JSONObject b=kit.getJSONObject(i);if(id.equals(b.optString("id")))available=new java.math.BigDecimal(b.getString("quantity"));}
   for(int i=0;i<a.length();i++){JSONObject e=a.getJSONObject(i);if("kit-use".equals(e.optString("kind"))&&id.equals(e.optString("balance")))available=available.subtract(new java.math.BigDecimal(e.getString("quantity")));}
   java.math.BigDecimal n=new java.math.BigDecimal(item.getString("quantity"));if(n.signum()<=0||n.compareTo(available)>0)throw new IOException("Saldo local insuficiente; atualize o kit");
  }
  a.put(item);write(c,o);
 }
}
