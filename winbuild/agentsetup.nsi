Unicode true
Name "AutomaCentral Agent 0.6.10"
OutFile "../AutomaCentral-Agent-Setup-0.6.10.exe"
InstallDir "$PROGRAMFILES64\Codegris\AutomaCentralAgent"
RequestExecutionLevel admin
SetCompressor /SOLID lzma
Icon "payload/automacentral.ico"
VIProductVersion "0.6.10.0"
VIAddVersionKey "ProductName" "AutomaCentral Agent"
VIAddVersionKey "FileVersion" "0.6.10.0"
VIAddVersionKey "FileDescription" "Agent de monitoramento AutomaCentral"
VIAddVersionKey "LegalCopyright" "Codegris Sistemas"
!include "MUI2.nsh"
!include "x64.nsh"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\AutomaCentralAgent.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Abrir painel e vincular terminal"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "PortugueseBR"
Section
 SetShellVarContext all
 SetOutPath "$INSTDIR"
 nsExec::ExecToLog '"$SYSDIR\sc.exe" stop AutomaCentralAgent'
 Pop $0
 Sleep 2500
 File /r "agentpayload\*"
 StrCpy $1 "$WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
 IfFileExists "$1" +2
 StrCpy $1 "$WINDIR\Microsoft.NET\Framework\v4.0.30319\csc.exe"
 IfFileExists "$1" +3
 MessageBox MB_ICONSTOP "Microsoft .NET Framework 4.x não encontrado. Instale o .NET Framework 4.8 e execute novamente."
 Abort
 nsExec::ExecToLog '"$1" /nologo /target:winexe /optimize+ /out:"$INSTDIR\AutomaCentralAgent.exe" /win32icon:"$INSTDIR\agent.ico" /win32manifest:"$INSTDIR\Agent.manifest" /reference:System.dll /reference:System.Core.dll /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /reference:System.ServiceProcess.dll /reference:System.Security.dll /reference:System.Xml.dll "$INSTDIR\Agent.cs"'
 Pop $0
 StrCmp $0 "0" +3
 MessageBox MB_ICONSTOP "Falha ao compilar o serviço .NET ($0). Consulte os detalhes da instalação."
 Abort
 CreateDirectory "$SMPROGRAMS\AutomaCentral Agent"
 CreateShortCut "$SMPROGRAMS\AutomaCentral Agent\Painel do Agent.lnk" "$INSTDIR\AutomaCentralAgent.exe" "" "$INSTDIR\agent.ico"
 nsExec::ExecToLog '"$SYSDIR\sc.exe" start AutomaCentralAgent'
 Pop $0
SectionEnd
