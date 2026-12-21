[Setup]
AppId=Codegris.AutomaCentral
AppName=AutomaCentral
AppVersion=0.6.5
DefaultDirName={localappdata}\Codegris\AutomaCentral
DefaultGroupName=AutomaCentral
PrivilegesRequired=lowest
OutputBaseFilename=AutomaCentral-Setup-0.6.5
SetupIconFile=public\icon.ico
Compression=lzma
SolidCompression=yes
[Files]
Source: "*.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "*.js"; DestDir: "{app}"; Flags: ignoreversion
Source: "*.html"; DestDir: "{app}"; Flags: ignoreversion
Source: "*.css"; DestDir: "{app}"; Flags: ignoreversion
Source: "*.cmd"; DestDir: "{app}"; Flags: ignoreversion
Source: "*.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "requirements.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "public\*"; DestDir: "{app}\public"; Flags: ignoreversion recursesubdirs
Source: "manifest.webmanifest"; DestDir: "{app}"; Flags: ignoreversion
Source: "import_schema.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "Android-Rastreador\*"; DestDir: "{app}\Android-Rastreador"; Flags: ignoreversion recursesubdirs
[Icons]
Name: "{group}\AutomaCentral"; Filename: "{app}\Iniciar.cmd"
Name: "{group}\Preparar ambiente Python"; Filename: "{app}\Instalar.cmd"
[Run]
Filename: "{app}\Instalar.cmd"; Description: "Preparar dependências Python"; Flags: postinstall shellexec waituntilterminated
