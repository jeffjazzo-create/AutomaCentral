Unicode true
Name "AutomaCentral"
OutFile "../AutomaCentral-Setup-0.6.22-x64.exe"
InstallDir "$LOCALAPPDATA\Codegris\AutomaCentral"
InstallDirRegKey HKCU "Software\Codegris\AutomaCentral" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma
Icon "payload/automacentral.ico"
UninstallIcon "payload/automacentral.ico"
VIProductVersion "0.6.22.0"
VIAddVersionKey "ProductName" "AutomaCentral"
VIAddVersionKey "FileDescription" "Instalador completo do servidor AutomaCentral"
VIAddVersionKey "FileVersion" "0.6.22.0"
VIAddVersionKey "LegalCopyright" "AutomaCentral"
!include "MUI2.nsh"
!include "x64.nsh"
!include "Sections.nsh"
Var ExistingInstall
Var BackupDir
Var BackupReason
Var RoboCopyPath
Var BackupCode
!define MUI_ABORTWARNING
!define MUI_ICON "payload/automacentral.ico"
!define MUI_UNICON "payload/automacentral.ico"
!define MUI_WELCOMEPAGE_TITLE "AutomaCentral"
!define MUI_WELCOMEPAGE_TEXT "Instalação do sistema de gestão 0.6.22 para Windows 64 bits.$\r$\n$\r$\nInclui Python, servidor local e controle pela bandeja. Detecta instalações anteriores automaticamente, encerra o servidor gerenciado e tenta criar uma cópia de segurança antes de atualizar. Se falhar, você pode continuar sem a cópia, mediante confirmação. A pasta dados nunca é substituída. Se você instalou manualmente, encerre o servidor e selecione a pasta anterior."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_COMPONENTS
!define MUI_PAGE_CUSTOMFUNCTION_PRE DirectoryPre
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\AutomaCentral.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Iniciar o sistema e abrir o painel"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "PortugueseBR"
Section "Sistema de gestão + Python integrado (obrigatório)" Main
  SectionIn RO
  SetShellVarContext current
  InitPluginsDir
  File /oname=$PLUGINSDIR\Preflight.ps1 "Preflight.ps1"
  DetailPrint "Verificando servidor anterior..."
  nsExec::ExecToStack /TIMEOUT=85000 '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "$PLUGINSDIR\Preflight.ps1" -Target "$INSTDIR"'
  Pop $0
  Pop $1
  StrCmp $0 "0" preflight_ok
  MessageBox MB_OK|MB_ICONSTOP "Não foi possível confirmar a parada do servidor anterior. Encerre-o pela bandeja (ou console), aguarde o backup e tente novamente. $1"
  Abort
  preflight_ok:
  IfFileExists "$INSTDIR\dados\*.*" 0 no_data_backup
  backup_retry:
    StrCpy $BackupDir ""
    StrCpy $BackupReason "Não foi possível criar a pasta de destino."
    DetailPrint "Dados existentes detectados. Criando cópia de segurança antes de atualizar..."
    ClearErrors
    CreateDirectory "$INSTDIR\backup-atualizacao"
    IfErrors backup_failed
    ClearErrors
    GetTempFileName $BackupDir "$INSTDIR\backup-atualizacao"
    IfErrors backup_failed
    StrCmp $BackupDir "" backup_failed
    ClearErrors
    Delete "$BackupDir"
    IfErrors backup_failed
    CreateDirectory "$BackupDir\dados"
    IfErrors backup_failed
    StrCpy $RoboCopyPath "$WINDIR\Sysnative\robocopy.exe"
    IfFileExists "$RoboCopyPath" robocopy_found
    StrCpy $RoboCopyPath "$SYSDIR\robocopy.exe"
    IfFileExists "$RoboCopyPath" robocopy_found
    StrCpy $BackupReason "O utilitário Robocopy do Windows não foi encontrado."
    Goto backup_failed
  robocopy_found:
    DetailPrint "Cópia de segurança: $BackupDir"
    ; Robocopy codes 0–7 are copy outcomes, 8+ are failures. Run a read-only comparison too.
    nsExec::ExecToLog '"$RoboCopyPath" "$INSTDIR\dados" "$BackupDir\dados" /E /COPY:DAT /DCOPY:DAT /R:2 /W:1 /XJ /NP /UNILOG:"$BackupDir\copia.log"'
    Pop $BackupCode
    StrCpy $BackupReason "Falha ao copiar arquivos (código $BackupCode)."
    StrCmp $BackupCode "error" backup_failed
    StrCmp $BackupCode "timeout" backup_failed
    IntCmp $BackupCode 8 backup_failed backup_verify backup_failed
  backup_verify:
    DetailPrint "Conferindo os arquivos copiados..."
    nsExec::ExecToLog '"$RoboCopyPath" "$INSTDIR\dados" "$BackupDir\dados" /L /E /COPY:DAT /DCOPY:DAT /R:0 /W:0 /XJ /NP /UNILOG:"$BackupDir\verificacao.log"'
    Pop $BackupCode
    StrCpy $BackupReason "A conferência encontrou diferenças ou falhas (código $BackupCode)."
    StrCmp $BackupCode "0" backup_success backup_failed
  backup_success:
    FileOpen $0 "$BackupDir\OK.txt" w
    IfErrors backup_success_notice
    FileWrite $0 "Copia conferida antes da atualizacao.$\r$\n"
    FileClose $0
  backup_success_notice:
    DetailPrint "Cópia de segurança conferida: $BackupDir\dados"
    Goto no_data_backup
  backup_failed:
    DetailPrint "AVISO: $BackupReason"
    StrCmp $BackupDir "" backup_prompt
    FileOpen $0 "$BackupDir\INCOMPLETO.txt" w
    IfErrors backup_prompt
    FileWrite $0 "Copia nao confirmada. Consulte copia.log e verificacao.log.$\r$\n"
    FileClose $0
  backup_prompt:
    MessageBox MB_ABORTRETRYIGNORE|MB_ICONEXCLAMATION|MB_DEFBUTTON2 "Não foi possível confirmar uma nova cópia de segurança.$\r$\n$BackupReason$\r$\n$\r$\nA pasta dados NÃO será apagada nem substituída.$\r$\n$\r$\nRepetir: tentar o backup novamente.$\r$\nIgnorar: continuar a atualização SEM uma nova cópia confirmada (recomendamos ter um backup anterior).$\r$\nAbortar: cancelar a atualização.$\r$\n$\r$\nDetalhes: $BackupDir" IDRETRY backup_retry IDIGNORE backup_skipped
    Abort
  backup_skipped:
    DetailPrint "Usuário autorizou continuar sem uma nova cópia de segurança confirmada. Os dados originais serão mantidos."
  no_data_backup:
  DetailPrint "Atualizando arquivos do programa em $INSTDIR; mantendo dados e configurações."
  SetOutPath "$INSTDIR"
  SetOverwrite on
  File /r "payload\*"
  CreateDirectory "$INSTDIR\dados"
  Delete "$SMSTARTUP\AutomaCentral.lnk"
  WriteRegStr HKCU "Software\Codegris\AutomaCentral" "InstallDir" "$INSTDIR"
  WriteUninstaller "$INSTDIR\Desinstalar.exe"
  CreateDirectory "$SMPROGRAMS\AutomaCentral"
  CreateShortCut "$SMPROGRAMS\AutomaCentral\Gestão.lnk" "$INSTDIR\AutomaCentral.exe" "" "$INSTDIR\automacentral.ico"
  CreateShortCut "$SMPROGRAMS\AutomaCentral\Desinstalar.lnk" "$INSTDIR\Desinstalar.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AutomaCentral" "DisplayName" "AutomaCentral"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AutomaCentral" "DisplayVersion" "0.6.22"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AutomaCentral" "Publisher" "AutomaCentral"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AutomaCentral" "DisplayIcon" "$INSTDIR\automacentral.ico"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AutomaCentral" "UninstallString" '$\"$INSTDIR\Desinstalar.exe$\"'
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AutomaCentral" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AutomaCentral" "NoRepair" 1
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "AutomaCentral"
SectionEnd
Section "Iniciar com o Windows (minimizado na bandeja)" AutoStart
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "AutomaCentral" '$\"$INSTDIR\AutomaCentral.exe$\" /tray'
SectionEnd
Section "Atalho na área de trabalho" Desktop
  CreateShortCut "$DESKTOP\AutomaCentral.lnk" "$INSTDIR\AutomaCentral.exe" "" "$INSTDIR\automacentral.ico"
SectionEnd
Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK|MB_ICONSTOP "Este instalador requer Windows 10/11 de 64 bits (x64)."
    Abort
  ${EndIf}
  StrCpy $ExistingInstall "0"
  ReadRegStr $0 HKCU "Software\Codegris\AutomaCentral" "InstallDir"
  StrCmp $0 "" no_registered
  IfFileExists "$0\server.py" 0 no_registered
  StrCpy $INSTDIR $0
  StrCpy $ExistingInstall "1"
  MessageBox MB_OK|MB_ICONINFORMATION "Instalação existente encontrada em:$\r$\n$INSTDIR$\r$\n$\r$\nO sistema será atualizado nesta pasta, preservando todos os dados."
  IfFileExists "$DESKTOP\AutomaCentral.lnk" existing_options 0
  !insertmacro UnselectSection ${Desktop}
  Goto existing_options
  no_registered:
  Goto done
  existing_options:
  ReadRegStr $1 HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "AutomaCentral"
  StrCmp $1 "" 0 done
  !insertmacro UnselectSection ${AutoStart}
  done:
FunctionEnd
Function DirectoryPre
  StrCmp $ExistingInstall "1" 0 +2
  Abort
FunctionEnd
!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${Main} "Instala todos os arquivos e o Python oficial de 64 bits, sem download durante a instalação."
  !insertmacro MUI_DESCRIPTION_TEXT ${AutoStart} "Inicia o servidor quando sua conta entra no Windows, sem abrir o navegador."
  !insertmacro MUI_DESCRIPTION_TEXT ${Desktop} "Cria um atalho para iniciar e abrir o painel."
!insertmacro MUI_FUNCTION_DESCRIPTION_END
Section "Uninstall"
  SetShellVarContext current
  nsExec::ExecToStack /TIMEOUT=75000 '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "$INSTDIR\Tray.ps1" -StopForUpdate'
  Pop $0
  Pop $1
  StrCmp $0 "0" +3
  MessageBox MB_OK|MB_ICONSTOP "Encerre o servidor pela bandeja antes de desinstalar."
  Abort
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "AutomaCentral"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AutomaCentral"
  DeleteRegKey HKCU "Software\Codegris\AutomaCentral"
  Delete "$DESKTOP\AutomaCentral.lnk"
  Delete "$SMPROGRAMS\AutomaCentral\Gestão.lnk"
  Delete "$SMPROGRAMS\AutomaCentral\Desinstalar.lnk"
  RMDir "$SMPROGRAMS\AutomaCentral"
  Delete "$INSTDIR\Instalar-Agent.ps1"
  Delete "$INSTDIR\Instalar-Atualizar-Windows.cmd"
  Delete "$INSTDIR\Instalar.cmd"
  Delete "$INSTDIR\Iniciar-Rede-HTTPS.cmd"
  Delete "$INSTDIR\server.py"
  Delete "$INSTDIR\point_grid.py"
  Delete "$INSTDIR\point-grid.js"
  Delete "$INSTDIR\finance_tools.py"
  Delete "$INSTDIR\access_local.py"
  Delete "$INSTDIR\requirements.txt"
  Delete "$INSTDIR\drive_backup.py"
  Delete "$INSTDIR\bulk_tools.py"
  Delete "$INSTDIR\agent.ps1"
  Delete "$INSTDIR\Tray.ps1"
  Delete "$INSTDIR\monitoring_tools.py"
  Delete "$INSTDIR\Iniciar.cmd"
  Delete "$INSTDIR\AutomaCentral-Rastreador-0.6.2-teste.apk"
  Delete "$INSTDIR\commercial_tools.py"
  Delete "$INSTDIR\import_schema.json"
  Delete "$INSTDIR\v60.js"
  Delete "$INSTDIR\label_tools.py"
  Delete "$INSTDIR\app.js"
  Delete "$INSTDIR\style.css"
  Delete "$INSTDIR\portal.html"
  Delete "$INSTDIR\point_tools.py"
  Delete "$INSTDIR\certificate_share.py"
  Delete "$INSTDIR\automacentral.ico"
  Delete "$INSTDIR\sw.js"
  Delete "$INSTDIR\upgrade.js"
  Delete "$INSTDIR\index.html"
  Delete "$INSTDIR\tracking_tools.py"
  Delete "$INSTDIR\qrencoder_local.py"
  Delete "$INSTDIR\stock_tools.py"
  Delete "$INSTDIR\backup_local.py"
  Delete "$INSTDIR\certificates_local.py"
  Delete "$INSTDIR\license_tool.py"
  Delete "$INSTDIR\os_tools.py"
  Delete "$INSTDIR\schema.js"
  Delete "$INSTDIR\checklist_tools.py"
  Delete "$INSTDIR\Instalar-Atualizar-Windows.ps1"
  Delete "$INSTDIR\Iniciar-Bandeja.cmd"
  Delete "$INSTDIR\manifest.webmanifest"
  Delete "$INSTDIR\README.md"
  Delete "$INSTDIR\AutomaCentral.exe"
  RMDir /r "$INSTDIR\python"
  RMDir /r "$INSTDIR\__pycache__"
  RMDir /r "$INSTDIR\public"
  Delete "$SMSTARTUP\AutomaCentral.lnk"
  Delete "$INSTDIR\Desinstalar.exe"
  RMDir "$INSTDIR"
  MessageBox MB_OK "O programa foi removido. A pasta dados foi preservada para uma reinstalação."
SectionEnd
