$ErrorActionPreference='Stop'
$default=Join-Path $env:LOCALAPPDATA 'Codegris\AutomaCentral'
Write-Host 'Escolha a pasta atual do AutomaCentral para atualizar. NAO escolha uma nova pasta se ja possui dados.'
$target=Read-Host "Pasta de instalacao [Enter = $default]"
if ([string]::IsNullOrWhiteSpace($target)) {$target=$default}
$target=[IO.Path]::GetFullPath($target.Trim('"'))
$src=[IO.Path]::GetFullPath($PSScriptRoot)
if (Get-NetTCPConnection -LocalPort 8093 -State Listen -ErrorAction SilentlyContinue) {throw 'Encerre o servidor que utiliza a porta 8093 antes de continuar.'}
Get-Command py.exe -ErrorAction Stop | Out-Null
& py -3 -c "import sys; assert sys.version_info >= (3,10), 'Python 3.10+ necessario'"
if ($LASTEXITCODE -ne 0){throw 'Instale Python 3.10+ com Python Launcher.'}
New-Item -ItemType Directory -Force -Path $target | Out-Null
if (Test-Path (Join-Path $target 'dados')) {
 $stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
 $rootBackup=Join-Path (Split-Path $target -Parent) ('AutomaCentral-backup-'+$stamp)
 New-Item -ItemType Directory -Path $rootBackup | Out-Null
 Copy-Item (Join-Path $target 'dados') (Join-Path $rootBackup 'dados') -Recurse
 Write-Host "Backup dos dados: $rootBackup"
}
if ($src -ne $target) {
 Get-ChildItem -LiteralPath $src -File | Where-Object {$_.Extension -in '.py','.js','.html','.css','.cmd','.ps1','.json','.webmanifest','.iss','.txt','.md'} | Copy-Item -Destination $target -Force
 Copy-Item (Join-Path $src 'public') $target -Recurse -Force
 Copy-Item (Join-Path $src 'Android-Rastreador') $target -Recurse -Force
}
Push-Location $target
try {
 if (!(Test-Path '.venv\Scripts\python.exe')) {& py -3 -m venv .venv;if($LASTEXITCODE -ne 0){throw 'Falha ao criar ambiente Python'}}
 & '.venv\Scripts\python.exe' -m pip install -r requirements.txt
 if ($LASTEXITCODE -ne 0){throw 'Falha ao instalar dependencias. Verifique internet e Python.'}
 & '.venv\Scripts\python.exe' -c "import server; server.init(); print('Banco atualizado')"
 if ($LASTEXITCODE -ne 0){throw 'Falha na migracao; preserve o backup.'}
 $shell=New-Object -ComObject WScript.Shell
 $link=$shell.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'AutomaCentral.lnk'))
 $link.TargetPath=Join-Path $target 'Iniciar-Bandeja.cmd';$link.WorkingDirectory=$target;$link.IconLocation=Join-Path $target 'public\icon.ico';$link.Save()
 Write-Host "Instalacao concluida em $target. Use o atalho AutomaCentral ou Iniciar-Rede-HTTPS.cmd para celular."
} finally {Pop-Location}
