param([string]$HomeDir,[string]$Stage,[string]$Current,[string]$Job)
$ErrorActionPreference='Stop'
. (Join-Path $Stage 'VerifyUpdate.ps1')
function Write-Result($State,$Detail){
 @{job=$Job;state=$State;detail=$Detail}|ConvertTo-Json -Compress|Set-Content -LiteralPath (Join-Path (Split-Path $Stage) 'update-result.json') -Encoding UTF8
}
$backup=Join-Path $Stage 'previous'
$changed=$false
try {
 $cfg=[xml](Get-Content -LiteralPath (Join-Path (Split-Path $Stage) 'config.xml') -Raw)
 if($cfg.Config.AllowRemoteUpdate -ne 'true'){throw 'Atualizacao nao autorizada localmente'}
 $m=Confirm-AgentRelease $Stage (Join-Path $HomeDir 'update-public.xml') $Current
 if(Get-Process AutomaCentralAgent -ErrorAction SilentlyContinue | Where-Object {$_.SessionId -ne 0}){throw 'Feche o painel do Agent antes da atualizacao'}
 New-Item -ItemType Directory -Path $backup -Force|Out-Null
 Copy-Item -Path (Join-Path $HomeDir '*') -Destination $backup -Recurse -Force
 Stop-Service AutomaCentralAgent -Force
 (Get-Service AutomaCentralAgent).WaitForStatus('Stopped',[TimeSpan]::FromSeconds(40))
 $changed=$true
 $p=Start-Process -FilePath (Join-Path $Stage 'release.exe') -ArgumentList @('/S',('/D='+$HomeDir.TrimEnd('\'))) -PassThru -WindowStyle Hidden
 if(!$p.WaitForExit(180000)){try{$p.Kill()}catch{};throw 'Tempo limite do instalador'}
 if($p.ExitCode -ne 0){throw 'Instalador retornou erro'}
 $installed=Get-Content -LiteralPath (Join-Path $HomeDir 'version.txt') -Raw
 if([version]$installed.Trim() -ne [version]$m.version){throw 'Versao instalada divergente'}
 Start-Service AutomaCentralAgent -ErrorAction SilentlyContinue
 (Get-Service AutomaCentralAgent).WaitForStatus('Running',[TimeSpan]::FromSeconds(40))
 Start-Sleep -Seconds 4
 if((Get-Service AutomaCentralAgent).Status -ne 'Running'){throw 'Servico nao iniciou'}
 Write-Result 'success' ('Instalado '+$m.version)
}catch{
 if($changed){
  try{Stop-Service AutomaCentralAgent -Force -ErrorAction SilentlyContinue;(Get-Service AutomaCentralAgent).WaitForStatus('Stopped',[TimeSpan]::FromSeconds(40));Copy-Item -Path (Join-Path $backup '*') -Destination $HomeDir -Recurse -Force;Start-Service AutomaCentralAgent;Write-Result 'failed' 'Falha; restaurada a versao anterior'}catch{Write-Result 'failed' 'Falha no instalador e na restauracao; requer intervencao local'}
 }else{Write-Result 'failed' $_.Exception.Message}
}finally{Unregister-ScheduledTask -TaskName 'AutomaCentralAgentUpdate' -Confirm:$false -ErrorAction SilentlyContinue}
