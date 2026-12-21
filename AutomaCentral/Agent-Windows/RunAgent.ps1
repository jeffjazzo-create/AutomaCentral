$ErrorActionPreference='Stop'
[void][Reflection.Assembly]::LoadWithPartialName('System.Security')
$dir=Join-Path $env:ProgramData 'Codegris\AutomaCentralAgent'
$c=[xml](Get-Content (Join-Path $dir 'config.xml') -Raw)
$token=[Text.Encoding]::UTF8.GetString([Security.Cryptography.ProtectedData]::Unprotect([Convert]::FromBase64String($c.Config.Token),$null,[Security.Cryptography.DataProtectionScope]::LocalMachine))
[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
& (Join-Path $PSScriptRoot 'agent.ps1') -AllowRemoteUpdate:($c.Config.AllowRemoteUpdate -eq "true") -Server $c.Config.Server -Machine $c.Config.Machine -Token $token -Interval ([int]$c.Config.Interval) -MonitorServices @($c.Config.Services -split ',' | ForEach-Object {$_.Trim()} | Where-Object {$_}) -BackupPaths @($c.Config.Backups -split ';' | ForEach-Object {$_.Trim()} | Where-Object {$_})
