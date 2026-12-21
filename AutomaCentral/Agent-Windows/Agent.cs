using System;
using System.IO;
using System.Drawing;
using System.Windows.Forms;
using System.Diagnostics;
using System.Threading;
using System.ServiceProcess;
using System.Security.Cryptography;
using System.Security.AccessControl;
using System.Security.Principal;
using System.Text;
using System.Xml.Serialization;

public class Config {
 public string Server="", Machine="", Token="", Salt="", Hash="", Services="", Backups="";
 public int Interval=120;
 public bool AllowRemoteUpdate=false;
}
static class Core {
 public const string Name="AutomaCentralAgent";
 public static readonly string Dir=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData),"Codegris","AutomaCentralAgent");
 public static string PathConfig {get{return Path.Combine(Dir,"config.xml");}}
 public static string Home {get{return AppDomain.CurrentDomain.BaseDirectory;}}
 public static Config Load(){if(!File.Exists(PathConfig))return null;using(var f=File.OpenRead(PathConfig))return (Config)new XmlSerializer(typeof(Config)).Deserialize(f);}
 public static void Save(Config c){
  Directory.CreateDirectory(Dir);
  var acl=new DirectorySecurity();acl.SetAccessRuleProtection(true,false);
  foreach(string sid in new[]{"S-1-5-18","S-1-5-32-544"})acl.AddAccessRule(new FileSystemAccessRule(new SecurityIdentifier(sid),FileSystemRights.FullControl,InheritanceFlags.ContainerInherit|InheritanceFlags.ObjectInherit,PropagationFlags.None,AccessControlType.Allow));
  Directory.SetAccessControl(Dir,acl);
  string tmp=PathConfig+".new";using(var f=File.Create(tmp))new XmlSerializer(typeof(Config)).Serialize(f,c);
  if(File.Exists(PathConfig))File.Replace(tmp,PathConfig,null);else File.Move(tmp,PathConfig);
 }
 public static bool Verify(Config c,string pwd){
  if(c==null||String.IsNullOrEmpty(c.Hash))return false;
  using(var k=new Rfc2898DeriveBytes(pwd,Convert.FromBase64String(c.Salt),200000)){
   byte[] x=k.GetBytes(32),y=Convert.FromBase64String(c.Hash);if(x.Length!=y.Length)return false;int d=0;for(int i=0;i<x.Length;i++)d|=x[i]^y[i];return d==0;
  }
 }
 public static void Password(Config c,string pwd){
  byte[] salt=new byte[24];using(var rng=RandomNumberGenerator.Create())rng.GetBytes(salt);c.Salt=Convert.ToBase64String(salt);
  using(var k=new Rfc2898DeriveBytes(pwd,salt,200000))c.Hash=Convert.ToBase64String(k.GetBytes(32));
 }
 public static int Run(string file,string args){
  using(var p=Process.Start(new ProcessStartInfo(file,args){UseShellExecute=false,CreateNoWindow=true,WindowStyle=ProcessWindowStyle.Hidden})){p.WaitForExit();return p.ExitCode;}
 }
 public static string Status(){try{using(var s=new ServiceController(Name))return s.Status==ServiceControllerStatus.Running?"Em execução":s.Status==ServiceControllerStatus.Stopped?"Parado":s.Status.ToString();}catch{return "Não vinculado";}}
 public static void Stop(){using(var s=new ServiceController(Name)){if(s.Status!=ServiceControllerStatus.Stopped){s.Stop();s.WaitForStatus(ServiceControllerStatus.Stopped,TimeSpan.FromSeconds(25));}}}
 public static void Start(){using(var s=new ServiceController(Name)){if(s.Status!=ServiceControllerStatus.Running){s.Start();s.WaitForStatus(ServiceControllerStatus.Running,TimeSpan.FromSeconds(25));}}}
 public static void EnsureService(){
  string exe=Process.GetCurrentProcess().MainModule.FileName;
  string sc=Path.Combine(Environment.SystemDirectory,"sc.exe");
  bool existing=Status()!="Não vinculado";
  if(existing)Stop();
  int code=Run(sc,(existing?"config ":"create ")+Name+" binPath= \"\\\""+exe+"\\\" --service\" start= auto obj= LocalSystem DisplayName= \"AutomaCentral Agent\"");
  if(code!=0)throw new Exception("Não foi possível registrar o serviço do Windows ("+code+").");
  if(Run(sc,"failure "+Name+" reset= 86400 actions= restart/60000/restart/60000/restart/60000")!=0)throw new Exception("Não foi possível configurar a recuperação do serviço.");
  Run(sc,"description "+Name+" \"Monitoramento preventivo de terminal autorizado\"");
  Start();
  // Remove tarefa antiga após a migração confirmada.
  Run(Path.Combine(Environment.SystemDirectory,"schtasks.exe"),"/End /TN \"AutomaCentral Agent\"");
  Run(Path.Combine(Environment.SystemDirectory,"schtasks.exe"),"/Delete /TN \"AutomaCentral Agent\" /F");
 }
}
sealed class AgentService:ServiceBase {
 readonly ManualResetEvent stop=new ManualResetEvent(false);
 Thread thread;Process worker;readonly object gate=new object();
 public AgentService(){ServiceName=Core.Name;CanStop=true;CanShutdown=true;AutoLog=false;}
 protected override void OnStart(string[] args){
  if(Core.Load()==null)throw new Exception("Agent não vinculado");stop.Reset();thread=new Thread(Loop){IsBackground=true};thread.Start();
 }
 void Loop(){
  while(!stop.WaitOne(0)){
   try{
    using(var p=new Process()){
     p.StartInfo=new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,@"WindowsPowerShell\v1.0\powershell.exe"),"-NoLogo -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File \""+Path.Combine(Core.Home,"RunAgent.ps1")+"\""){UseShellExecute=false,CreateNoWindow=true,WindowStyle=ProcessWindowStyle.Hidden,WorkingDirectory=Core.Home};
     lock(gate){if(stop.WaitOne(0))return;p.Start();worker=p;}
     while(!p.WaitForExit(1000)&&!stop.WaitOne(0)){}
     lock(gate){if(!p.HasExited)p.Kill();worker=null;}
    }
   }catch{lock(gate){worker=null;}}
   if(stop.WaitOne(15000))break;
  }
 }
 protected override void OnStop(){stop.Set();lock(gate){try{if(worker!=null&&!worker.HasExited)worker.Kill();}catch{}}if(thread!=null)thread.Join(10000);}
 protected override void OnShutdown(){OnStop();}
}
sealed class AgentForm:Form {
 TextBox server=new TextBox(),machine=new TextBox(),token=new TextBox(),services=new TextBox(),backups=new TextBox(),pwd=new TextBox();
 CheckBox updates=new CheckBox{Text="Autorizar atualizações remotas assinadas",AutoSize=true};
 Label status=new Label(),comm=new Label();Config cfg;NotifyIcon tray;bool exit;
 System.Windows.Forms.Timer timer=new System.Windows.Forms.Timer();
 void AddField(TableLayoutPanel host,string title,TextBox b){host.Controls.Add(new Label{Text=title,AutoSize=true,Anchor=AnchorStyles.Left,ForeColor=Color.FromArgb(64,80,105)});b.Dock=DockStyle.Fill;b.Font=new Font("Segoe UI",10);host.Controls.Add(b);}
 Button Btn(string text,EventHandler action,bool primary=false){var b=new Button{Text=text,AutoSize=true,Height=36,FlatStyle=FlatStyle.Flat,Padding=new Padding(8,4,8,4),BackColor=primary?Color.FromArgb(48,112,220):Color.White,ForeColor=primary?Color.White:Color.FromArgb(30,45,65)};b.Click+=action;return b;}
 public AgentForm(){
  Text="AutomaCentral Agent | 0.6.10";Icon=new Icon(Path.Combine(Core.Home,"agent.ico"));Font=new Font("Segoe UI",10);BackColor=Color.White;StartPosition=FormStartPosition.CenterScreen;Size=new Size(700,560);MinimumSize=new Size(620,530);
  var top=new Panel{Dock=DockStyle.Top,Height=88,BackColor=Color.FromArgb(23,36,58),Padding=new Padding(20)};
  var title=new Label{Text="AutomaCentral Agent",Font=new Font("Segoe UI Semibold",19),ForeColor=Color.White,AutoSize=true,Location=new Point(75,13)};top.Controls.Add(title);top.Controls.Add(new PictureBox{Image=Icon.ToBitmap(),SizeMode=PictureBoxSizeMode.Zoom,Location=new Point(18,15),Size=new Size(46,46)});top.Controls.Add(new Label{Text="Monitoramento preventivo • Serviço do Windows",ForeColor=Color.FromArgb(201,217,238),AutoSize=true,Location=new Point(78,48)});
  var body=new TableLayoutPanel{Dock=DockStyle.Fill,Padding=new Padding(20,12,20,10),ColumnCount=2,AutoScroll=true};body.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,190));body.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
  status.Font=new Font("Segoe UI Semibold",12);status.AutoSize=true;body.Controls.Add(new Label{Text="Status do serviço",AutoSize=true});body.Controls.Add(status);
  comm.AutoSize=true;comm.MaximumSize=new Size(440,0);body.Controls.Add(new Label{Text="Última comunicação",AutoSize=true});body.Controls.Add(comm);
  token.UseSystemPasswordChar=true;pwd.UseSystemPasswordChar=true;
  AddField(body,"Servidor HTTPS",server);AddField(body,"Identificador do terminal",machine);AddField(body,"Token individual",token);AddField(body,"Serviços (vírgula)",services);AddField(body,"Pastas de backup (;)",backups);AddField(body,"Nova senha técnica",pwd);
  body.Controls.Add(updates);body.SetColumnSpan(updates,2);
  var hint=new Label{Text="Na primeira vinculação, defina uma senha técnica local (mínimo 8 caracteres). Para alterar ou parar, informe a senha atual. O serviço continua mesmo sem usuário conectado.",AutoSize=true,MaximumSize=new Size(615,0),ForeColor=Color.FromArgb(95,109,125)};body.Controls.Add(hint);body.SetColumnSpan(hint,2);
  var footer=new FlowLayoutPanel{Dock=DockStyle.Bottom,Height=63,Padding=new Padding(15,8,15,8)};footer.Controls.Add(Btn("Salvar e vincular",SaveClick,true));footer.Controls.Add(Btn("Iniciar",(s,e)=>Action(()=>Core.Start())));footer.Controls.Add(Btn("Parar serviço",(s,e)=>Action(()=>{if(Auth())Core.Stop();})));footer.Controls.Add(Btn("Minimizar",(s,e)=>Hide()));footer.Controls.Add(Btn("Sair",(s,e)=>Exit()));
  Controls.Add(body);Controls.Add(footer);Controls.Add(top);
  cfg=Core.Load();if(cfg!=null){server.Text=cfg.Server;machine.Text=cfg.Machine;services.Text=cfg.Services;backups.Text=cfg.Backups;updates.Checked=cfg.AllowRemoteUpdate;}
  tray=new NotifyIcon{Icon=Icon,Text="AutomaCentral Agent",Visible=true};var menu=new ContextMenuStrip();menu.Items.Add("Abrir painel",null,(s,e)=>ShowPanel());menu.Items.Add("Parar serviço",null,(s,e)=>Action(()=>{if(Auth())Core.Stop();}));menu.Items.Add("Sair",null,(s,e)=>Exit());tray.ContextMenuStrip=menu;tray.DoubleClick+=(s,e)=>ShowPanel();
  FormClosing+=(s,e)=>{if(!exit&&e.CloseReason==CloseReason.UserClosing){e.Cancel=true;Hide();}};timer.Interval=3000;timer.Tick+=(s,e)=>UpdateStatus();timer.Start();UpdateStatus();
 }
 void ShowPanel(){Show();WindowState=FormWindowState.Normal;Activate();}
 void UpdateStatus(){status.Text=Core.Status();status.ForeColor=status.Text=="Em execução"?Color.SeaGreen:Color.Firebrick;try{var f=Path.Combine(Core.Dir,"last-success.txt");comm.Text=File.Exists(f)?DateTime.Parse(File.ReadAllText(f)).ToLocalTime().ToString("dd/MM/yyyy HH:mm:ss"):"Aguardando comunicação";}catch{comm.Text="Aguardando comunicação";}}
 void Action(Action a){try{a();UpdateStatus();}catch(Exception ex){MessageBox.Show(this,ex.Message,"AutomaCentral Agent",MessageBoxButtons.OK,MessageBoxIcon.Warning);}}
 bool Auth(){if(cfg==null)return false;using(var f=new Form{Text="Autorização técnica",FormBorderStyle=FormBorderStyle.FixedDialog,StartPosition=FormStartPosition.CenterParent,Size=new Size(350,155),MaximizeBox=false,MinimizeBox=false}){var box=new TextBox{UseSystemPasswordChar=true,Left=18,Top=35,Width=295};var label=new Label{Text="Senha técnica do Agent",Left=18,Top=10,AutoSize=true};var ok=new Button{Text="Confirmar",DialogResult=DialogResult.OK,Left=205,Top=67,Width=108};f.Controls.AddRange(new Control[]{box,label,ok});f.AcceptButton=ok;if(f.ShowDialog(this)!=DialogResult.OK)return false;if(Core.Verify(cfg,box.Text))return true;MessageBox.Show(this,"Senha técnica incorreta.");return false;}}
 void SaveClick(object sender,EventArgs e){Action(()=>{
  if(cfg!=null&&!Auth())return;
  Uri u;if(!Uri.TryCreate(server.Text.Trim(),UriKind.Absolute,out u)||u.Scheme!="https"||!String.IsNullOrEmpty(u.UserInfo)||u.AbsolutePath!="/"||!String.IsNullOrEmpty(u.Query)||!String.IsNullOrEmpty(u.Fragment))throw new Exception("Informe a origem HTTPS do servidor, sem caminho.");
  if(String.IsNullOrWhiteSpace(machine.Text))throw new Exception("Informe o identificador do terminal.");
  if(cfg==null&&String.IsNullOrWhiteSpace(token.Text))throw new Exception("Informe o token individual.");
  if(cfg!=null&&(cfg.Server!=server.Text.Trim().TrimEnd('/')||cfg.Machine!=machine.Text.Trim())&&String.IsNullOrWhiteSpace(token.Text))throw new Exception("Para mudar o vínculo, informe um novo token.");
  if((cfg==null||pwd.Text.Length>0)&&pwd.Text.Length<8)throw new Exception("A senha técnica precisa de 8 caracteres ou mais.");
  var next=cfg??new Config();next.Server=server.Text.Trim().TrimEnd('/');next.Machine=machine.Text.Trim();next.Services=services.Text;next.Backups=backups.Text;next.AllowRemoteUpdate=updates.Checked;
  if(token.Text.Length>0)next.Token=Convert.ToBase64String(ProtectedData.Protect(Encoding.UTF8.GetBytes(token.Text.Trim()),null,DataProtectionScope.LocalMachine));
  if(pwd.Text.Length>0)Core.Password(next,pwd.Text);
  if(Core.Status()!="Não vinculado")Core.Stop();
  Core.Save(next);cfg=next;Core.EnsureService();token.Clear();pwd.Clear();MessageBox.Show(this,"Vínculo salvo. Serviço configurado para iniciar automaticamente com o Windows.");
 });}
 void Exit(){Action(()=>{if(cfg!=null&&!Auth())return;exit=true;tray.Visible=false;Close();});}
}
static class Program {
 [STAThread] static void Main(string[] args){if(args.Length>0&&args[0]=="--service"){ServiceBase.Run(new AgentService());return;}Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);try{Application.Run(new AgentForm());}catch(Exception ex){MessageBox.Show(ex.Message,"AutomaCentral Agent");}}
}
