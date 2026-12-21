Unicode true
Name "AutomaCentral Licenciador"
OutFile "../AutomaCentral-Licenciador-Setup-0.6.8.exe"
InstallDir "$LOCALAPPDATA\Codegris\AutomaCentralLicenciador"
RequestExecutionLevel user
SetCompressor /SOLID lzma
Icon "payload/automacentral.ico"
!include "MUI2.nsh"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "PortugueseBR"
Section
 SetOutPath "$INSTDIR"
 File /r "licpayload\*"
 CreateDirectory "$SMPROGRAMS\AutomaCentral Licenciador"
 CreateShortCut "$SMPROGRAMS\AutomaCentral Licenciador\Licenciador.lnk" "$INSTDIR\Licenciador.cmd"
 CreateShortCut "$DESKTOP\AutomaCentral Licenciador.lnk" "$INSTDIR\Licenciador.cmd"
SectionEnd
