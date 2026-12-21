<#
Agent AutomaCentral. Executar somente em equipamento autorizado.
Requer Windows PowerShell 5.1+, HTTPS confiável e token individual.
Não captura tela, teclado, arquivos ou senhas.
#>
param([Parameter(Mandatory=$true)][string]$Server,[Parameter(Mandatory=$true)][string]$Machine,[Parameter(Mandatory=$true)][string]$Token,[int]$Interval=120,[switch]$Once,[switch]$AllowRemoteUpdate,[string[]]$MonitorServices=@(),[string[]]$BackupPaths=@())
if ($Server -notmatch '^https://') { throw 'A conexão do Agent exige HTTPS.' }
if ($Interval -lt 60) { throw 'Intervalo mínimo: 60 segundos.' }
$targets=@();$inventory=$false
$version=(Get-Content -LiteralPath (Join-Path $PSScriptRoot 'version.txt') -Raw).Trim()
. (Join-Path $PSScriptRoot 'StageUpdate.ps1')
function Get-Telemetry {

 $cs=Get-CimInstance Win32_ComputerSystem
 $os=Get-CimInstance Win32_OperatingSystem
 $cpu=Get-CimInstance Win32_Processor | Select-Object -First 1
 $disks=@()
 try {
   foreach($d in Get-PhysicalDisk -ErrorAction Stop) {
     $type=switch ([string]$d.MediaType) {'SSD' {'SSD'} 'HDD' {'HD'} 'SCM' {'SCM'} default {'Não identificado'}}
     $health=[string]$d.HealthStatus
     $wear=$null;$temperature=$null;$errors=$null;$hours=$null
     try {$rel=$d | Get-StorageReliabilityCounter -ErrorAction Stop; $wear=$rel.Wear; $temperature=$rel.Temperature; $errors=$rel.ReadErrorsTotal; $hours=$rel.PowerOnHours} catch {}
     $disks+=@{model=[string]$d.FriendlyName;type=$type;sizeGB=[math]::Round($d.Size/1GB,1);health=$health;operational=($d.OperationalStatus -join ', ');wearPercent=$wear;temperatureC=$temperature;readErrors=$errors;powerOnHours=$hours}
   }
 } catch {
   foreach($d in Get-CimInstance Win32_DiskDrive) {
     $disks+=@{model=$d.Model;type='Não identificado';sizeGB=[math]::Round($d.Size/1GB,1);health='Não disponível';operational=$d.Status}
   }
 }
 $ip=@(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object {$_.IPAddress -ne '127.0.0.1'} | Select-Object -ExpandProperty IPAddress)
 $volumes=@(Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" -ErrorAction SilentlyContinue | Where-Object {$_.Size -gt 0} | ForEach-Object {@{name=$_.DeviceID;freePercent=[math]::Round(100*$_.FreeSpace/$_.Size,1);freeGB=[math]::Round($_.FreeSpace/1GB,1)}})
 $services=@(foreach($n in $MonitorServices){$svc=Get-Service -Name $n -ErrorAction SilentlyContinue; @{name=$n;status=$(if($svc){[string]$svc.Status}else{'NotFound'})}})
 $backups=@(for($i=0;$i -lt $BackupPaths.Count;$i++){ $age=$null;try{$f=Get-Item -LiteralPath $BackupPaths[$i] -ErrorAction Stop;if($f.PSIsContainer){$f=Get-ChildItem -LiteralPath $f.FullName -File -ErrorAction Stop | Sort-Object LastWriteTime -Descending | Select-Object -First 1};if($f){$age=[math]::Round(((Get-Date)-$f.LastWriteTime).TotalHours,1)}}catch{};@{label="Backup $($i+1)";ageHours=$age}})
 $network=@(foreach($t in $targets){
   $ok=$false;$ms=$null;$ipaddr=$null
   if([Net.IPAddress]::TryParse([string]$t.ip,[ref]$ipaddr) -and $ipaddr.AddressFamily -eq [Net.Sockets.AddressFamily]::InterNetwork){
    $b=$ipaddr.GetAddressBytes()
    if($b[0] -eq 10 -or ($b[0] -eq 172 -and $b[1] -ge 16 -and $b[1] -le 31) -or ($b[0] -eq 192 -and $b[1] -eq 168)){
     try {
      if([int]$t.port -eq 0){$ping=New-Object Net.NetworkInformation.Ping;try{$reply=$ping.Send($ipaddr,800);$ok=$reply.Status -eq 'Success';if($ok){$ms=$reply.RoundtripTime}}finally{$ping.Dispose()}}
      else {$tcp=New-Object Net.Sockets.TcpClient;try{$ar=$tcp.BeginConnect($ipaddr,[int]$t.port,$null,$null);if($ar.AsyncWaitHandle.WaitOne(800)){$tcp.EndConnect($ar);$ok=$tcp.Connected}}finally{$tcp.Close()}}
     }catch{}
     @{name=[string]$t.name;ip=[string]$t.ip;port=[int]$t.port;status=$(if($ok){'Online'}else{'Offline'});latencyMs=$ms}
    }
   }
 })
 $software=@()
 if($inventory){$software=@(Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*','HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue | Where-Object {$_.DisplayName} | Sort-Object DisplayName -Unique | Select-Object -First 100 | ForEach-Object {@{name=[string]$_.DisplayName;version=[string]$_.DisplayVersion}})}
 $free=if($os.TotalVisibleMemorySize -gt 0){[math]::Round(100*$os.FreePhysicalMemory/$os.TotalVisibleMemorySize,1)}else{$null}
 return @{agentVersion=$version;remoteUpdate=[bool]$AllowRemoteUpdate;network=$network;software=$software;ramFreePercent=$free;uptimeHours=[math]::Round(((Get-Date)-$os.LastBootUpTime).TotalHours,1);volumes=$volumes;services=$services;backups=$backups;hostname=$env:COMPUTERNAME;os=$os.Caption;cpu=$cpu.Name;ram=[math]::Round($cs.TotalPhysicalMemory/1GB,1);disks=$disks;ip=$ip}
}
do {
 try {
   $resultPath=Join-Path $env:ProgramData 'Codegris\AutomaCentralAgent\update-result.json'
   $updateResult=$null;if(Test-Path -LiteralPath $resultPath){try{$updateResult=Get-Content -LiteralPath $resultPath -Raw|ConvertFrom-Json}catch{}}
   $payload=@{machine=$Machine;telemetry=(Get-Telemetry);updateResult=$updateResult} | ConvertTo-Json -Depth 8 -Compress
   $response=Invoke-RestMethod -Uri ($Server.TrimEnd('/')+'/api/agent') -Method Post -Headers @{Authorization=('Bearer '+$Token)} -ContentType 'application/json' -Body ([Text.Encoding]::UTF8.GetBytes($payload)) -TimeoutSec 30 -MaximumRedirection 0
   if($AllowRemoteUpdate -and $response.release){Start-AgentUpdate $response.release $version}
   $targets=@($response.targets | Select-Object -First 20);$inventory=$response.inventory -eq $true
   try { [IO.File]::WriteAllText((Join-Path $env:ProgramData 'Codegris\AutomaCentralAgent\last-success.txt'),[DateTime]::UtcNow.ToString('o')) } catch {}
 } catch {try { [IO.File]::WriteAllText((Join-Path $env:ProgramData 'Codegris\AutomaCentralAgent\last-error.txt'),[DateTime]::UtcNow.ToString('o')+' - '+$_.Exception.GetType().Name) } catch {}}
 if (!$Once) {Start-Sleep -Seconds $Interval}
} while (!$Once)
