param([switch]$Open, [switch]$StopForUpdate)
$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
$Data = Join-Path $Root 'dados'
$TlsDir = Join-Path $Data 'https'
$Logs = Join-Path $Data 'logs'
$Control = Join-Path $Data 'controle-windows'
$StateFile = Join-Path $Control 'process.json'
$SettingsFile = Join-Path $Data 'windows-settings.json'
$Launcher = Join-Path $Root 'AutomaCentral.exe'
$Python = Join-Path $Root 'python\python.exe'
if (-not (Test-Path -LiteralPath $Python)) { $Python=Join-Path $Root '.venv\Scripts\python.exe' }
$RunKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$RunName = 'AutomaCentral'
$Title = 'AutomaCentral'
$sha = [Security.Cryptography.SHA256]::Create()
$hash = [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($Root.ToLowerInvariant()))).Replace('-','').Substring(0,24)
$sha.Dispose()
$prefix = "Local\AutomaCentral-$hash"
$mutex = New-Object Threading.Mutex($false, "$prefix-mutex")
function Acquire-Mutex([int]$ms) {
    try { return $mutex.WaitOne($ms) } catch [Threading.AbandonedMutexException] { return $true }
}
function Read-Record {
    try {
        $r = Get-Content -LiteralPath $StateFile -Raw | ConvertFrom-Json
        $p = Get-Process -Id ([int]$r.pid) -ErrorAction Stop
        if ([string]$p.StartTime.ToUniversalTime().Ticks -ne [string]$r.started) { return $null }
        if ($p.Path -ine $Python) { return $null }
        if ([IO.Path]::GetDirectoryName([string]$r.stop) -ine $Control) { return $null }
        if ([IO.Path]::GetDirectoryName([string]$r.ready) -ine $Control) { return $null }
        return @{ process=$p; record=$r }
    } catch { return $null }
}
function Signal-Stop($r) { [IO.File]::WriteAllText([string]$r.stop,'stop') }
if ($StopForUpdate) {
    if (Acquire-Mutex 0) {
        try {
            $old = Read-Record
            if ($null -ne $old) {
                Signal-Stop $old.record
                if (-not $old.process.WaitForExit(60000)) { exit 2 }
            }
            exit 0
        } finally { $mutex.ReleaseMutex(); $mutex.Dispose() }
    }
    try {
        $event = [Threading.EventWaitHandle]::OpenExisting("$prefix-stop")
        [void]$event.Set(); $event.Dispose()
        if (Acquire-Mutex 65000) { $mutex.ReleaseMutex(); exit 0 }
        exit 2
    } catch { exit 3 } finally { $mutex.Dispose() }
}
if (-not (Acquire-Mutex 0)) {
    if ($Open) {
        try {
            $event = [Threading.EventWaitHandle]::OpenExisting("$prefix-open")
            [void]$event.Set(); $event.Dispose()
        } catch {}
    }
    $mutex.Dispose(); exit 0
}
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
New-Item -ItemType Directory -Force -Path $Data,$Logs,$Control | Out-Null
$stopEvent = New-Object Threading.EventWaitHandle($false,[Threading.EventResetMode]::AutoReset,"$prefix-stop")
$openEvent = New-Object Threading.EventWaitHandle($false,[Threading.EventResetMode]::AutoReset,"$prefix-open")
$script:config = @{ port=8093; lan=$false; https=$false; tls_cert=''; tls_key=''; tls_ca=''; tls_expires=''; tls_hosts=@(); tls_host='localhost'; tls_extra='' }
try {
    $saved = Get-Content -LiteralPath $SettingsFile -Raw | ConvertFrom-Json
    if ([int]$saved.port -ge 1024 -and [int]$saved.port -le 65535) { $script:config.port = [int]$saved.port }
    $script:config.lan = [bool]$saved.lan
    $script:config.https = [bool]$saved.https
    foreach ($k in @('tls_cert','tls_key','tls_ca','tls_expires','tls_host','tls_extra')) {
        if ($null -ne $saved.$k) { $script:config[$k]=[string]$saved.$k }
    }
    if ($saved.tls_hosts) { $script:config.tls_hosts=@($saved.tls_hosts) }
} catch {}
$script:proc = $null
$script:record = $null
$script:pending = ''
$script:wantOpen = [bool]$Open
$script:startedAt = Get-Date
$script:warned = $false
function Save-Settings {
    $temp = "$SettingsFile.tmp"
    $script:config | ConvertTo-Json | Set-Content -LiteralPath $temp -Encoding UTF8
    Move-Item -LiteralPath $temp -Destination $SettingsFile -Force
}
function Auto-Enabled {
    try { return ((Get-ItemProperty -LiteralPath $RunKey -Name $RunName -ErrorAction Stop).$RunName -eq ('"'+$Launcher+'" /tray')) }
    catch { return $false }
}
function Set-Auto([bool]$enable) {
    if ($enable) {
        if (-not (Test-Path -LiteralPath $RunKey)) { New-Item -Path $RunKey | Out-Null }
        New-ItemProperty -LiteralPath $RunKey -Name $RunName -PropertyType String -Value ('"'+$Launcher+'" /tray') -Force | Out-Null
    } else { Remove-ItemProperty -LiteralPath $RunKey -Name $RunName -ErrorAction SilentlyContinue }
}
function Alive { return ($null -ne $script:proc -and -not $script:proc.HasExited) }
function Ready {
    return ((Alive) -and $null -ne $script:record -and (Test-Path -LiteralPath $script:record.ready))
}
function Notify([string]$msg,[bool]$errorMessage=$false) {
    $kind = [Windows.Forms.ToolTipIcon]::Info
    if ($errorMessage) { $kind = [Windows.Forms.ToolTipIcon]::Warning }
    $tray.ShowBalloonTip(5000,$Title,$msg,$kind)
}
function Ask([string]$message) {
    return ([Windows.Forms.MessageBox]::Show($message,$Title,[Windows.Forms.MessageBoxButtons]::YesNo,[Windows.Forms.MessageBoxIcon]::Warning) -eq [Windows.Forms.DialogResult]::Yes)
}
function Open-Browser { Start-Process (Get-PanelUrl) }
function Start-Server {
    if (Alive) { return }
    $script:warned=$false
    $id = [Guid]::NewGuid().ToString('N')
    $stop = Join-Path $Control "$id.stop"
    $ready = Join-Path $Control "$id.ready"
    $bind = '127.0.0.1'
    if ($script:config.lan) { $bind='0.0.0.0' }
    $env:AC_DATA = $Data
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
    $out = Join-Path $Logs "server-$stamp.out.log"
    $errlog = Join-Path $Logs "server-$stamp.err.log"
    try {
        $par = @('-u', ('"'+(Join-Path $Root 'server.py')+'"'), '--host', $bind, '--port', [string]$script:config.port, '--stop-file', ('"'+$stop+'"'), '--ready-file', ('"'+$ready+'"'))
        if ($script:config.https) {
            $crt=Get-TlsPath $script:config.tls_cert
            $key=Get-TlsPath $script:config.tls_key
            if (-not (Test-Path -LiteralPath $crt -PathType Leaf) -or -not (Test-Path -LiteralPath $key -PathType Leaf)) { throw 'Certificado HTTPS ausente. Abra Configurar HTTPS e certificados.' }
            $par+=@('--cert',(Quote-TlsArg $crt),'--key',(Quote-TlsArg $key))
        }
        $script:proc = Start-Process -FilePath $Python -ArgumentList $par -WorkingDirectory $Root -WindowStyle Hidden -RedirectStandardOutput $out -RedirectStandardError $errlog -PassThru
        $script:startedAt = Get-Date
        $script:record = @{ pid=$script:proc.Id; started=[string]$script:proc.StartTime.ToUniversalTime().Ticks; stop=$stop; ready=$ready; port=[int]$script:config.port; https=[bool]$script:config.https; tls_host=[string]$script:config.tls_host }
        $script:record | ConvertTo-Json | Set-Content -LiteralPath $StateFile -Encoding UTF8
        Get-ChildItem -LiteralPath $Logs -File | Sort-Object LastWriteTime -Descending | Select-Object -Skip 30 | Remove-Item -ErrorAction SilentlyContinue
    } catch { Notify ('Falha ao iniciar. '+$_.Exception.Message) $true; $script:wantOpen=$false }
}
function Clean-Record {
    if ($null -ne $script:record) {
        Remove-Item -LiteralPath $script:record.stop,$script:record.ready -ErrorAction SilentlyContinue
    }
    Remove-Item -LiteralPath $StateFile -ErrorAction SilentlyContinue
    $script:record=$null
    if ($null -ne $script:proc) { $script:proc.Dispose() }
    $script:proc=$null
}
function Request-Stop([string]$next) {
    $script:pending=$next
    $script:wantOpen=$false
    if (Alive) {
        try { Signal-Stop $script:record; Notify 'Aguardando o servidor finalizar com segurança.' }
        catch { $script:pending=''; Notify 'Não foi possível solicitar a parada. Consulte os logs.' $true }
    }
}
function Open-Panel {
    if ($script:pending) { Notify 'Aguarde a operação do servidor.'; return }
    if (Ready) { Open-Browser } else { $script:wantOpen=$true; Start-Server }
}
function Configure {
    if ($script:pending) { return }
    $f=New-Object Windows.Forms.Form
    $f.Text='Configuração do servidor'; $f.Width=455; $f.Height=260
    $f.StartPosition='CenterScreen'; $f.FormBorderStyle='FixedDialog'
    $f.MaximizeBox=$false; $f.MinimizeBox=$false
    $label=New-Object Windows.Forms.Label; $label.Text='Porta do servidor (1024 a 65535):'; $label.SetBounds(20,20,310,24)
    $num=New-Object Windows.Forms.NumericUpDown; $num.Minimum=1024; $num.Maximum=65535; $num.Value=[decimal]$script:config.port; $num.SetBounds(20,48,170,28)
    $lan=New-Object Windows.Forms.CheckBox; $lan.Text='Permitir acesso pela rede local (Wi-Fi)'; $lan.Checked=$script:config.lan; $lan.SetBounds(20,84,390,30)
    $tip=New-Object Windows.Forms.Label; $tip.Text='Mantenha o acesso local se não precisar de outros aparelhos. Na rede, utilize senha fixa forte e firewall privado.'; $tip.SetBounds(20,117,400,47)
    $ok=New-Object Windows.Forms.Button; $ok.Text='Salvar'; $ok.DialogResult=[Windows.Forms.DialogResult]::OK; $ok.SetBounds(260,170,80,30)
    $cancel=New-Object Windows.Forms.Button; $cancel.Text='Cancelar'; $cancel.DialogResult=[Windows.Forms.DialogResult]::Cancel; $cancel.SetBounds(346,170,80,30)
    $f.Controls.AddRange(@($label,$num,$lan,$tip,$ok,$cancel)); $f.AcceptButton=$ok; $f.CancelButton=$cancel
    if ($f.ShowDialog() -eq [Windows.Forms.DialogResult]::OK) {
        if ($lan.Checked -and -not $script:config.https) { [void][Windows.Forms.MessageBox]::Show('Configure HTTPS primeiro; acesso pela rede exige certificado válido.',$Title); $f.Dispose(); return }
        if ($lan.Checked -and -not $script:config.lan) {
            if (-not (Ask 'Permitir acesso de outros aparelhos da rede privada? Altere a senha inicial do usuário Central e autorize somente a rede privada no Firewall do Windows.')) { $f.Dispose(); return }
        }
        $script:config.port=[int]$num.Value; $script:config.lan=$lan.Checked; Save-Settings
        if (Alive) { Request-Stop 'restart' } else { Start-Server }
    }
    $f.Dispose()
}
function Get-LanAddresses {
    try {
        @([Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces() |
            Where-Object { $_.OperationalStatus -eq 'Up' -and $_.NetworkInterfaceType -ne 'Loopback' } |
            ForEach-Object { $_.GetIPProperties().UnicastAddresses } |
            Where-Object {$_.Address.AddressFamily -eq 'InterNetwork' -and -not [Net.IPAddress]::IsLoopback($_.Address)} |
            ForEach-Object {$_.Address.IPAddressToString} | Sort-Object -Unique)
    } catch { @() }
}
function Get-TlsPath([string]$rel) {
    if ([string]::IsNullOrWhiteSpace($rel) -or [IO.Path]::IsPathRooted($rel)) { throw 'Arquivo de certificado não configurado.' }
    $base=[IO.Path]::GetFullPath($TlsDir).TrimEnd('\')+'\'
    $full=[IO.Path]::GetFullPath((Join-Path $TlsDir $rel))
    if (-not $full.StartsWith($base,[StringComparison]::OrdinalIgnoreCase)) { throw 'Caminho de certificado inválido.' }
    return $full
}
function Quote-TlsArg([string]$arg) {
    if ($arg.Contains('"')) { throw 'O caminho ou endereço contém aspas inválidas.' }
    return ('"'+$arg+'"')
}
function Invoke-CertTool([string[]]$argsList) {
    $id=[Guid]::NewGuid().ToString('N')
    $stdout=Join-Path $Control "$id-cert.out"
    $stderr=Join-Path $Control "$id-cert.err"
    try {
        $argv=@( (Quote-TlsArg (Join-Path $Root 'certificates_local.py')), '--base', (Quote-TlsArg $TlsDir) )
        foreach ($a in $argsList) { $argv += (Quote-TlsArg $a) }
        $proc=Start-Process -FilePath $Python -ArgumentList $argv -WorkingDirectory $Root -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -Wait -PassThru
        $raw=Get-Content -LiteralPath $stdout -Raw -Encoding UTF8
        if (-not $raw) { throw ('Falha na ferramenta de certificado. '+(Get-Content -LiteralPath $stderr -Raw -Encoding UTF8)) }
        $result=$raw | ConvertFrom-Json
        if ($proc.ExitCode -ne 0 -or $result.error) { throw ([string]$result.error) }
        return $result
    } finally {
        Remove-Item -LiteralPath $stdout,$stderr -ErrorAction SilentlyContinue
    }
}
function Get-PanelUrl {
    $isHttps=[bool]$script:config.https
    $hostName='localhost'
    if ($isHttps -and $script:config.tls_host) {$hostName=[string]$script:config.tls_host}
    $scheme='http';if($isHttps){$scheme='https'}
    return ([System.UriBuilder]::new($scheme,$hostName,[int]$script:config.port)).Uri.AbsoluteUri
}
function Tls-Info([string]$msg,[bool]$fail=$false) {
    $i=[Windows.Forms.MessageBoxIcon]::Information
    if($fail){$i=[Windows.Forms.MessageBoxIcon]::Warning}
    [void][Windows.Forms.MessageBox]::Show($msg,$Title,[Windows.Forms.MessageBoxButtons]::OK,$i)
}
function Tls-Refresh {
    if ($script:tlsDraft.cert) {
        $hosts = (@($script:tlsDraft.hosts) -join ', ')
        $script:tlsStatus.Text="Certificado selecionado | válido até $($script:tlsDraft.expires)`r`n$hosts"
    } else { $script:tlsStatus.Text='Nenhum certificado selecionado. Gere um local ou importe arquivos PEM.' }
    $hasCa=[bool]$script:tlsDraft.ca
    $script:tlsTrustButton.Enabled=$hasCa
    $script:tlsExportButton.Enabled=$hasCa
    $script:tlsRemoveButton.Enabled=$hasCa
}
function Set-TlsDraft($result) {
    $script:tlsDraft.cert=[string]$result.cert
    $script:tlsDraft.key=[string]$result.key
    $script:tlsDraft.ca=[string]$result.ca
    $script:tlsDraft.expires=[string]$result.expires
    $script:tlsDraft.hosts=@($result.hosts)
    $script:tlsEnable.Checked=$true
    Tls-Refresh
}
function Tls-Generate {
    if($script:pending){return}
    $new=[bool]$script:tlsNewCa.Checked
    if($new -and $script:tlsDraft.ca){
        if(-not(Ask 'Criar uma nova autoridade local? Os aparelhos que confiavam na anterior precisarão confiar na nova. A autoridade anterior não será apagada.')){return}
    }
    try {
        $script:tlsForm.UseWaitCursor=$true
        $names=@(Get-LanAddresses)
        $machine=[Net.Dns]::GetHostName()
        if([Uri]::CheckHostName($machine) -eq [UriHostNameType]::Dns -and $machine -notmatch '_'){$names+=$machine}
        if($script:tlsHost.Text.Trim()){$names+=$script:tlsHost.Text.Trim()}
        if($script:tlsExtra.Text.Trim()){$names+=$script:tlsExtra.Text.Trim()}
        $params=@('generate','--hosts',($names -join ','))
        if($script:tlsDraft.ca -and -not $new){$params+=@('--ca',[string]$script:tlsDraft.ca)}
        $result=Invoke-CertTool $params
        Set-TlsDraft $result
        Tls-Info 'Certificado gerado. Clique em Confiar neste Windows e depois em Salvar para ativar o HTTPS.'
    } catch { Tls-Info ('Não foi possível gerar o certificado: '+$_.Exception.Message) $true }
    finally {$script:tlsForm.UseWaitCursor=$false}
}
function Tls-Import {
    $dlg=New-Object Windows.Forms.OpenFileDialog
    $dlg.Filter='Certificado PEM (*.pem;*.crt)|*.pem;*.crt|Todos os arquivos (*.*)|*.*'
    $dlg.Title='Selecione o certificado PEM (com cadeia, se aplicável)'
    if($dlg.ShowDialog() -ne [Windows.Forms.DialogResult]::OK){$dlg.Dispose();return}
    $certFile=$dlg.FileName
    $dlg.Filter='Chave PEM (*.pem;*.key)|*.pem;*.key|Todos os arquivos (*.*)|*.*'
    $dlg.Title='Selecione a chave privada PEM sem senha'
    $dlg.FileName=''
    if($dlg.ShowDialog() -ne [Windows.Forms.DialogResult]::OK){$dlg.Dispose();return}
    $keyFile=$dlg.FileName;$dlg.Dispose()
    try {
        $r=Invoke-CertTool @('import','--cert',$certFile,'--key',$keyFile)
        Set-TlsDraft $r
        Tls-Info 'Certificado e chave importados. Informe o nome DNS ou IP válido no certificado para abrir o painel, depois clique em Salvar.'
    }catch{Tls-Info ('Falha na importação: '+$_.Exception.Message) $true}
}
function Tls-Trust([bool]$remove=$false) {
    if(-not $script:tlsDraft.ca){return}
    $message='Autorizar a CA local exclusiva desta instalação no repositório de confiança da sua conta Windows? Isso permite ao navegador confiar nos certificados gerados por esta autoridade.'
    if($remove){$message='Remover a confiança desta autoridade local do Windows? O HTTPS poderá mostrar um aviso até que você volte a confiar nela.'}
    if(-not(Ask $message)){return}
    $store=$null;$cert=$null
    try {
        $path=Get-TlsPath ([string]$script:tlsDraft.ca)
        $cert=[System.Security.Cryptography.X509Certificates.X509Certificate2]::new($path)
        $store=[System.Security.Cryptography.X509Certificates.X509Store]::new([System.Security.Cryptography.X509Certificates.StoreName]::Root,[System.Security.Cryptography.X509Certificates.StoreLocation]::CurrentUser)
        $store.Open([System.Security.Cryptography.X509Certificates.OpenFlags]::ReadWrite)
        if($remove){$store.Remove($cert);Tls-Info 'Confiança removida desta conta do Windows.'}
        else{$store.Add($cert);Tls-Info 'Autoridade local instalada na sua conta Windows. Reinicie o navegador, se necessário.'}
    } catch { Tls-Info ('Não foi possível alterar a confiança: '+$_.Exception.Message) $true }
    finally { if($store){$store.Close()};if($cert){$cert.Dispose()} }
}
function Tls-Export {
    if(-not $script:tlsDraft.ca){return}
    $dlg=New-Object Windows.Forms.SaveFileDialog
    $dlg.Filter='Certificado público da autoridade (*.cer)|*.cer'
    $dlg.FileName='AutomaCentral-CA-local.cer'
    if($dlg.ShowDialog() -eq [Windows.Forms.DialogResult]::OK){
        try {Copy-Item -LiteralPath (Get-TlsPath $script:tlsDraft.ca) -Destination $dlg.FileName -Force;Tls-Info 'Certificado público exportado. Instale somente este arquivo nos aparelhos próprios que precisam acessar o servidor. Nunca compartilhe a chave privada.'}
        catch{Tls-Info ('Falha ao exportar: '+$_.Exception.Message) $true}
    }
    $dlg.Dispose()
}
function Tls-Button($form,[string]$text,[int]$x,[int]$y,[int]$width,$action) {
    $b=New-Object Windows.Forms.Button;$b.Text=$text;$b.SetBounds($x,$y,$width,31);$b.add_Click($action);[void]$form.Controls.Add($b);return $b
}
function Configure-Tls {
    if($script:pending){return}
    $script:tlsDraft=@{cert=[string]$script:config.tls_cert;key=[string]$script:config.tls_key;ca=[string]$script:config.tls_ca;expires=[string]$script:config.tls_expires;hosts=@($script:config.tls_hosts)}
    $f=New-Object Windows.Forms.Form
    $script:tlsForm=$f
    $f.Text='HTTPS | AutomaCentral';$f.ClientSize=[Drawing.Size]::new(650,500);$f.StartPosition='CenterScreen';$f.FormBorderStyle='FixedDialog';$f.MaximizeBox=$false;$f.MinimizeBox=$false
    $script:tlsEnable=New-Object Windows.Forms.CheckBox;$script:tlsEnable.Text='Ativar HTTPS no servidor';$script:tlsEnable.Checked=[bool]$script:config.https;$script:tlsEnable.SetBounds(20,16,590,28)
    $label=New-Object Windows.Forms.Label;$label.Text='Endereço usado para abrir o painel (sem https:// nem porta):';$label.SetBounds(20,51,600,22)
    $script:tlsHost=New-Object Windows.Forms.TextBox;$script:tlsHost.Text=[string]$script:config.tls_host;if(-not $script:tlsHost.Text){$script:tlsHost.Text='localhost'};$script:tlsHost.SetBounds(20,76,590,26)
    $extra=New-Object Windows.Forms.Label;$extra.Text='IPs ou nomes adicionais, separados por vírgulas (opcional):';$extra.SetBounds(20,112,590,22)
    $script:tlsExtra=New-Object Windows.Forms.TextBox;$script:tlsExtra.Text=[string]$script:config.tls_extra;$script:tlsExtra.SetBounds(20,136,590,26)
    $autoLabel=New-Object Windows.Forms.Label;$autoLabel.Text='Inclusos ao gerar: localhost, 127.0.0.1 e IPs atuais da rede: '+((Get-LanAddresses)-join ', ');$autoLabel.SetBounds(20,170,590,42)
    $script:tlsNewCa=New-Object Windows.Forms.CheckBox;$script:tlsNewCa.Text='Criar nova autoridade local (somente se necessário)';$script:tlsNewCa.SetBounds(20,213,590,28)
    $script:tlsStatus=New-Object Windows.Forms.Label;$script:tlsStatus.SetBounds(20,285,590,65)
    $notice=New-Object Windows.Forms.Label;$notice.Text='A autoridade local exige confiança explícita em cada aparelho. Exportar compartilha somente o certificado público. Para certificado importado, a confiança depende do emissor.';$notice.SetBounds(20,390,590,45)
    $f.Controls.AddRange(@($script:tlsEnable,$label,$script:tlsHost,$extra,$script:tlsExtra,$autoLabel,$script:tlsNewCa,$script:tlsStatus,$notice))
    [void](Tls-Button $f 'Gerar certificado local' 20 247 285 {Tls-Generate})
    [void](Tls-Button $f 'Importar cert. + chave PEM' 320 247 290 {Tls-Import})
    $script:tlsTrustButton=Tls-Button $f 'Confiar neste Windows' 20 352 195 {Tls-Trust $false}
    $script:tlsExportButton=Tls-Button $f 'Exportar CA pública' 225 352 180 {Tls-Export}
    $script:tlsRemoveButton=Tls-Button $f 'Remover confiança' 415 352 195 {Tls-Trust $true}
    $ok=Tls-Button $f 'Salvar e aplicar' 395 439 120 {
        try {
            $hostname=$script:tlsHost.Text.Trim()
            if($script:tlsEnable.Checked){
                if([string]::IsNullOrWhiteSpace($hostname) -or [Uri]::CheckHostName($hostname) -eq [UriHostNameType]::Unknown -or $hostname -match '[/%\?#@\[\]]'){throw 'Informe somente um nome DNS ou IP válido.'}
                if(-not $script:tlsDraft.cert -or -not $script:tlsDraft.key){throw 'Gere ou importe um certificado primeiro.'}
                $info=Invoke-CertTool @('validate','--cert',$script:tlsDraft.cert,'--key',$script:tlsDraft.key,'--host',$hostname)
                $script:tlsDraft.expires=[string]$info.expires;$script:tlsDraft.hosts=@($info.hosts)
                if($script:config.lan -and -not (Ask 'HTTPS habilitado para a rede local. Utilize senha fixa forte e acesse somente por aparelhos de confiança. Reiniciar e aplicar?')){return}
            }
            if (-not $script:tlsEnable.Checked -and $script:config.lan) { throw 'Desative primeiro o acesso pela rede para desligar HTTPS.' }
            $script:config.https=[bool]$script:tlsEnable.Checked
            $script:config.tls_host=$hostname;$script:config.tls_extra=$script:tlsExtra.Text
            foreach($k in @('cert','key','ca','expires','hosts')){$script:config["tls_$k"]=$script:tlsDraft[$k]}
            Save-Settings
            $script:tlsForm.DialogResult=[Windows.Forms.DialogResult]::OK
            $script:tlsForm.Close()
        } catch {Tls-Info ('Não foi possível aplicar: '+$_.Exception.Message) $true}
    }
    $cancel=Tls-Button $f 'Cancelar' 525 439 85 {$script:tlsForm.DialogResult=[Windows.Forms.DialogResult]::Cancel;$script:tlsForm.Close()}
    $f.CancelButton=$cancel
    Tls-Refresh
    if($f.ShowDialog() -eq [Windows.Forms.DialogResult]::OK){
        if(Alive){Request-Stop 'restart'}else{Start-Server}
    }
    $f.Dispose()
}

function Show-CertificateQR {
    if($script:pending){return}
    if(-not $script:config.https -or -not $script:config.tls_ca){Tls-Info 'Ative o HTTPS com um certificado local e salve primeiro. Certificados importados não possuem CA local para compartilhamento.' $true;return}
    if(-not $script:config.lan){Tls-Info 'Habilite o acesso pela rede local em Configurar porta e rede antes de compartilhar.' $true;return}
    $ips=@(Get-LanAddresses | Where-Object {$_ -match '^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.)' -and $script:config.tls_hosts -contains $_})
    if(-not $ips.Count){Tls-Info 'Nenhum IP privado atual está incluído no certificado. Gere novamente o certificado local usando a mesma autoridade e salve.' $true;return}
    $select=New-Object Windows.Forms.Form
    $select.Text='Compartilhar certificado | AutomaCentral';$select.ClientSize=[Drawing.Size]::new(480,240);$select.StartPosition='CenterScreen';$select.FormBorderStyle='FixedDialog';$select.MaximizeBox=$false;$select.MinimizeBox=$false
    $label=New-Object Windows.Forms.Label;$label.Text='Escolha o IP da mesma rede Wi-Fi do celular:';$label.SetBounds(20,18,440,24)
    $combo=New-Object Windows.Forms.ComboBox;$combo.DropDownStyle='DropDownList';$combo.SetBounds(20,48,440,30)
    foreach($ip in $ips){[void]$combo.Items.Add($ip)}
    $combo.SelectedIndex=0
    $info=New-Object Windows.Forms.Label;$info.Text='O download usa HTTP temporário somente para enviar a CA pública. Confirme a impressão digital no celular antes de confiar. Use uma rede privada que você controla.';$info.SetBounds(20,96,440,75)
    $ok=New-Object Windows.Forms.Button;$ok.Text='Mostrar QR Code';$ok.DialogResult=[Windows.Forms.DialogResult]::OK;$ok.SetBounds(210,184,145,32)
    $cancel=New-Object Windows.Forms.Button;$cancel.Text='Cancelar';$cancel.DialogResult=[Windows.Forms.DialogResult]::Cancel;$cancel.SetBounds(365,184,95,32)
    $select.Controls.AddRange(@($label,$combo,$info,$ok,$cancel));$select.AcceptButton=$ok;$select.CancelButton=$cancel
    $choice=$select.ShowDialog();$ip=[string]$combo.SelectedItem;$select.Dispose()
    if($choice -ne [Windows.Forms.DialogResult]::OK){return}
    $id=[Guid]::NewGuid().ToString('N')
    $ready=Join-Path $Control "$id-ca.json";$stop=Join-Path $Control "$id-ca.stop";$qr=Join-Path $Control "$id-ca.png"
    $shareProc=$null;$image=$null;$form=$null;$countdown=$null
    try{
        $argv=@((Quote-TlsArg (Join-Path $Root 'certificate_share.py')),'--base',(Quote-TlsArg $TlsDir),'--ca',(Quote-TlsArg $script:config.tls_ca),'--ip',$ip,'--panel-port',[string]$script:config.port,'--ready',(Quote-TlsArg $ready),'--stop',(Quote-TlsArg $stop),'--qr',(Quote-TlsArg $qr))
        $shareProc=Start-Process -FilePath $Python -ArgumentList $argv -WorkingDirectory $Root -WindowStyle Hidden -PassThru
        $deadline=(Get-Date).AddSeconds(10);$result=$null
        do{
            if(Test-Path -LiteralPath $ready){
                try{$result=Get-Content -LiteralPath $ready -Raw -Encoding UTF8 | ConvertFrom-Json}catch{}
            }
            if($null -ne $result -or $shareProc.HasExited){break}
            Start-Sleep -Milliseconds 100
        }while((Get-Date) -lt $deadline)
        if($result -and $result.error){throw ([string]$result.error)}
        if(-not $result -or -not (Test-Path -LiteralPath $qr)){throw 'Não foi possível iniciar o compartilhamento temporário.'}
        $form=New-Object Windows.Forms.Form;$form.Text='QR Code do certificado | AutomaCentral';$form.ClientSize=[Drawing.Size]::new(550,655);$form.StartPosition='CenterScreen';$form.FormBorderStyle='FixedDialog';$form.MaximizeBox=$false;$form.MinimizeBox=$false
        $title=New-Object Windows.Forms.Label;$title.Text='Escaneie com a câmera do celular';$title.Font=[Drawing.Font]::new('Segoe UI',14,[Drawing.FontStyle]::Bold);$title.TextAlign='MiddleCenter';$title.SetBounds(15,12,520,35)
        $pic=New-Object Windows.Forms.PictureBox;$pic.SetBounds(105,50,340,340);$pic.SizeMode='CenterImage'
        $source=[Drawing.Image]::FromFile($qr);try{$image=[Drawing.Bitmap]::new($source)}finally{$source.Dispose()}
        $pic.Image=$image
        $url=New-Object Windows.Forms.TextBox;$url.ReadOnly=$true;$url.Text=[string]$result.url;$url.SetBounds(25,398,500,26)
        $fingerLabel=New-Object Windows.Forms.Label;$fingerLabel.Text='Impressão digital SHA-256 da CA (compare antes de confiar):';$fingerLabel.SetBounds(25,430,500,22)
        $finger=New-Object Windows.Forms.TextBox;$finger.ReadOnly=$true;$finger.Multiline=$true;$finger.Font=[Drawing.Font]::new('Consolas',10);$finger.Text=[string]$result.sha256;$finger.SetBounds(25,455,500,54)
        $tip=New-Object Windows.Forms.Label;$tip.Text='Use a mesma rede privada. Se o download não abrir, confira a conexão e o firewall (não o desative). O QR expira ou é encerrado ao fechar esta janela.';$tip.SetBounds(25,518,500,48)
        $clock=New-Object Windows.Forms.Label;$clock.SetBounds(25,575,500,22);$clock.Text='Disponível por até 10 minutos.'
        $close=New-Object Windows.Forms.Button;$close.Text='Encerrar compartilhamento';$close.DialogResult=[Windows.Forms.DialogResult]::Cancel;$close.SetBounds(302,609,223,32)
        $form.Controls.AddRange(@($title,$pic,$url,$fingerLabel,$finger,$tip,$clock,$close));$form.CancelButton=$close
        $script:shareDialog=$form;$script:shareClock=$clock;$script:shareDeadline=(Get-Date).AddSeconds([int]$result.ttl);$script:shareProcess=$shareProc
        $countdown=New-Object Windows.Forms.Timer;$countdown.Interval=500
        $countdown.add_Tick({
            try{
                $left=[int][Math]::Max(0,($script:shareDeadline-(Get-Date)).TotalSeconds)
                $script:shareClock.Text='Disponível por '+[TimeSpan]::FromSeconds($left).ToString('mm\:ss')
                if($left -le 0 -or $script:shareProcess.HasExited -or $script:pending){$script:shareDialog.Close()}
            }catch{$script:shareDialog.Close()}
        })
        $countdown.Start();[void]$form.ShowDialog()
    }catch{Tls-Info ('Falha ao compartilhar a CA: '+$_.Exception.Message) $true}
    finally{
        if($countdown){$countdown.Stop();$countdown.Dispose()}
        if($form){$form.Dispose()};if($image){$image.Dispose()}
        if($shareProc){
            try{[IO.File]::WriteAllText($stop,'stop');if(-not $shareProc.WaitForExit(2500)){$shareProc.Kill()}}catch{}
            $shareProc.Dispose()
        }
        Remove-Item -LiteralPath $ready,$stop,$qr -ErrorAction SilentlyContinue
    }
}

$tray = New-Object Windows.Forms.NotifyIcon
$icon = New-Object Drawing.Icon((Join-Path $Root 'public\icon.ico'))
$tray.Icon=$icon; $tray.Text='AutomaCentral'; $tray.Visible=$true
$menu=New-Object Windows.Forms.ContextMenuStrip
function Add-Menu([string]$label,$action) {
    $item=$menu.Items.Add($label)
    $item.add_Click($action)
    return $item
}
$status=$menu.Items.Add('Servidor: iniciando'); $status.Enabled=$false
[void](Add-Menu 'Abrir painel' { Open-Panel })
[void]$menu.Items.Add((New-Object Windows.Forms.ToolStripSeparator))
$startItem=Add-Menu 'Iniciar servidor' { if (-not $script:pending) { Start-Server } }
$restartItem=Add-Menu 'Reiniciar servidor' { if (-not $script:pending -and (Ask 'Reiniciar o servidor? Os acessos serão interrompidos por alguns instantes.')) { Request-Stop 'restart' } }
$stopItem=Add-Menu 'Parar servidor' { if (-not $script:pending -and (Ask 'Parar o servidor? Nenhum aparelho conseguirá acessar o sistema até iniciá-lo novamente.')) { Request-Stop 'stop' } }
[void]$menu.Items.Add((New-Object Windows.Forms.ToolStripSeparator))
$auto=Add-Menu 'Iniciar com o Windows' {
    try { Set-Auto (-not (Auto-Enabled)); $auto.Checked=Auto-Enabled }
    catch { Notify 'Não foi possível alterar a inicialização automática.' $true }
}
$auto.Checked=Auto-Enabled
[void](Add-Menu 'Configurar porta e rede...' { Configure })
[void](Add-Menu 'Configurar HTTPS e certificados...' { Configure-Tls })
[void](Add-Menu 'QR Code - certificado para celular...' { Show-CertificateQR })
[void](Add-Menu 'Endereços de acesso' {
    $urls=@(Get-PanelUrl)
    $scheme='http'; if($script:config.https){$scheme='https'}
    if ($script:config.lan) {
        foreach($ip in @(Get-LanAddresses)) {
            $url=([UriBuilder]::new($scheme,$ip,[int]$script:config.port)).Uri.AbsoluteUri
            if($script:config.https -and $script:config.tls_hosts -notcontains $ip){$url+='  (IP não incluído no certificado)'}
            $urls+=$url
        }
    }
    $msg = (($urls | Select-Object -Unique) -join [Environment]::NewLine)
    if (-not $script:config.lan) { $msg += "`r`nAcesso pela rede desativado." }
    if ($script:config.https) { $msg += "`r`nUse um endereço incluído no certificado e confie no emissor em cada aparelho." }
    [void][Windows.Forms.MessageBox]::Show($msg,$Title)
})
[void](Add-Menu 'Abrir pasta de dados' { Start-Process explorer.exe -ArgumentList ('"'+$Data+'"') })
[void](Add-Menu 'Abrir pasta de logs' { Start-Process explorer.exe -ArgumentList ('"'+$Logs+'"') })
[void]$menu.Items.Add((New-Object Windows.Forms.ToolStripSeparator))
[void](Add-Menu 'Sair' { if (Ask 'Encerrar o AutomaCentral? O servidor e todos os acessos serão interrompidos.') { Request-Stop 'exit' } })
$tray.ContextMenuStrip=$menu
$tray.add_DoubleClick({Open-Panel})
$old=Read-Record
if ($null -ne $old) {
    $script:proc=$old.process; $script:record=$old.record; $script:config.port=[int]$old.record.port; $script:config.https=[bool]$old.record.https
    if($old.record.tls_host){$script:config.tls_host=[string]$old.record.tls_host}
    if (Test-Path -LiteralPath $old.record.stop) { $script:pending='restart' }
} else { Clean-Record; Start-Server }
$timer=New-Object Windows.Forms.Timer
$timer.Interval=500
$timer.add_Tick({
    try {
        if ($stopEvent.WaitOne(0)) { Request-Stop 'exit' }
        if ($openEvent.WaitOne(0)) { Open-Panel }
        if ($null -ne $script:proc -and -not (Alive)) {
            $wasPending=[bool]$script:pending; Clean-Record
            if (-not $wasPending) { Notify 'O servidor foi encerrado. Consulte os logs ou verifique se a porta está ocupada.' $true; $script:wantOpen=$false }
        }
        if ($script:pending -and -not (Alive)) {
            $next=$script:pending; $script:pending=''
            if ($next -eq 'exit') { $timer.Stop(); [Windows.Forms.Application]::ExitThread(); return }
            if ($next -eq 'restart') { Start-Server }
        }
        $running=Alive
        if ($script:pending) { $status.Text='Servidor: finalizando...' }
        elseif (Ready) {
            $scheme='HTTP';if($script:config.https){$scheme='HTTPS'}
            $status.Text='Servidor: ativo | '+$scheme+' :'+[int]$script:config.port
            if ($script:wantOpen) { $script:wantOpen=$false; Open-Browser }
        } elseif ($running) {
            $status.Text='Servidor: iniciando...'
            if (-not $script:warned -and ((Get-Date)-$script:startedAt).TotalSeconds -gt 30) { $script:warned=$true; Notify 'O servidor ainda está iniciando. Consulte os logs se necessário.' }
        } else { $status.Text='Servidor: parado' }
        $startItem.Enabled=(-not $running -and -not $script:pending)
        $stopItem.Enabled=($running -and -not $script:pending)
        $restartItem.Enabled=($running -and -not $script:pending)
    } catch { $status.Text='Servidor: verifique os logs' }
})
try {
    $timer.Start()
    [Windows.Forms.Application]::Run()
} finally {
    $timer.Dispose(); $tray.Visible=$false; $tray.Dispose(); $icon.Dispose(); $menu.Dispose()
    $stopEvent.Dispose(); $openEvent.Dispose(); $mutex.ReleaseMutex(); $mutex.Dispose()
}
