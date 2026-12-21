function Start-AgentUpdate($Release,$Current){
 $dir=Join-Path $env:ProgramData 'Codegris\AutomaCentralAgent'
 $result=Join-Path $dir 'update-result.json'
 $job=[string]$Release.job
 if($job -notmatch '^[a-f0-9-]{36}$'){throw 'Job invalido'}
 if(Test-Path -LiteralPath $result){$prior=Get-Content -Raw -LiteralPath $result|ConvertFrom-Json;if($prior.job -eq $job){return}}
 if(Get-ScheduledTask -TaskName 'AutomaCentralAgentUpdate' -ErrorAction SilentlyContinue){return}
 $stage=Join-Path $dir ('update-'+$job)
 New-Item -ItemType Directory -Path $stage -Force|Out-Null
 try{
  [IO.File]::WriteAllBytes((Join-Path $stage 'manifest.json'),[Convert]::FromBase64String($Release.manifest))
  [IO.File]::WriteAllBytes((Join-Path $stage 'manifest.sig'),[Convert]::FromBase64String($Release.signature))
  [IO.File]::WriteAllBytes((Join-Path $stage 'release.exe'),[Convert]::FromBase64String($Release.package))
  . (Join-Path $PSScriptRoot 'VerifyUpdate.ps1')
  $null=Confirm-AgentRelease $stage (Join-Path $PSScriptRoot 'update-public.xml') $Current
  Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'ApplyUpdate.ps1'),(Join-Path $PSScriptRoot 'VerifyUpdate.ps1') -Destination $stage -Force
  $arg='-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "'+(Join-Path $stage 'ApplyUpdate.ps1')+'" -HomeDir "'+$PSScriptRoot+'" -Stage "'+$stage+'" -Current '+$Current+' -Job '+$job
  $action=New-ScheduledTaskAction -Execute (Join-Path $env:windir 'System32\WindowsPowerShell\v1.0\powershell.exe') -Argument $arg
  Register-ScheduledTask -TaskName 'AutomaCentralAgentUpdate' -Action $action -User 'SYSTEM' -RunLevel Highest -Force|Out-Null
  @{job=$job;state='installing'}|ConvertTo-Json -Compress|Set-Content -LiteralPath $result -Encoding UTF8
  Start-ScheduledTask -TaskName 'AutomaCentralAgentUpdate'
 }catch{
  @{job=$job;state='failed';detail=$_.Exception.Message}|ConvertTo-Json -Compress|Set-Content -LiteralPath $result -Encoding UTF8
  Unregister-ScheduledTask -TaskName 'AutomaCentralAgentUpdate' -Confirm:$false -ErrorAction SilentlyContinue
 }
}
