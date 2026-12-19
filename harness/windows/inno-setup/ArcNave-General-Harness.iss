; Official Inno Setup 6 Script for ArcNave General Harness
; Documentation: https://jrsoftware.org/ishelp/

#define MyAppName "ArcNave General Harness"
#define MyShortName "ArcNave"
#define MyAppVersion "6.0.0"
#define MyAppPublisher "ArcNave"

[Setup]
AppId={{7B2A8D41-3C9E-4F1A-8E55-1D9B7E42A101}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\{#MyShortName}
DefaultGroupName={#MyShortName}
AllowNoIcons=yes
PrivilegesRequired=lowest
OutputDir=output
OutputBaseFilename=ArcNave-General-Harness-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\..\Install-ArcNave-Windows.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\Start-ArcNave-UI.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\Stop-ArcNave-UI.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\README.md"; DestDir: "{app}"; Flags: ignoreversion isreadme
Source: "..\..\config\*"; DestDir: "{app}\config"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\..\plugins\*"; DestDir: "{app}\plugins"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\..\sandbox\*"; DestDir: "{app}\sandbox"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\..\skills\*"; DestDir: "{app}\skills"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\..\specs\*"; DestDir: "{app}\specs"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\install-windows.ps1"; DestDir: "{app}\windows"; Flags: ignoreversion
Source: "..\start-ui.ps1"; DestDir: "{app}\windows"; Flags: ignoreversion
Source: "..\stop-ui.ps1"; DestDir: "{app}\windows"; Flags: ignoreversion
Source: "..\wsl-bootstrap.sh"; DestDir: "{app}\windows"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyShortName}"; Filename: "{app}\Start-ArcNave-UI.bat"; WorkingDir: "{app}"
Name: "{group}\Re-run ArcNave Sandbox & Harness Setup"; Filename: "{app}\Install-ArcNave-Windows.bat"; WorkingDir: "{app}"
Name: "{group}\Stop {#MyShortName}"; Filename: "{app}\Stop-ArcNave-UI.bat"; WorkingDir: "{app}"
Name: "{group}\{cm:UninstallProgram,{#MyShortName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyShortName}"; Filename: "{app}\Start-ArcNave-UI.bat"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\Install-ArcNave-Windows.bat"; Description: "Complete ArcNave Sandbox & Engine setup now"; Flags: postinstall skipifsilent shellexec
