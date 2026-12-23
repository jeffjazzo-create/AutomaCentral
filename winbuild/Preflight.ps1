param([Parameter(Mandatory=$true)][string]$Target)
$ErrorActionPreference='Stop'
try {
  $tray=Join-Path $Target 'Tray.ps1'
  if ((Test-Path -LiteralPath $tray) -and ((Get-Content -LiteralPath $tray -Raw) -match '\[switch\]\$StopForUpdate')) {
    & "$PSHOME\powershell.exe" -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File $tray -StopForUpdate
    if ($LASTEXITCODE -ne 0) {throw 'Gerenciador anterior não confirmou encerramento.'}
  }
  # The original manual version used 8093, so refuse updates while it listens.
  $listener=Get-NetTCPConnection -LocalPort 8093 -State Listen -ErrorAction SilentlyContinue
  if ($listener) {throw 'Porta 8093 em uso. Feche o servidor anterior.'}
  exit 0
} catch {Write-Output $_.Exception.Message;exit 1}
