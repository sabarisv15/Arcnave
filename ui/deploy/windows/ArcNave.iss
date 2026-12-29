[Setup]
AppId=ArcNave.Desktop.Win64
AppName=ArcNave
AppPublisher=ArcNave
AppPublisherURL=https://arcnave.in
AppSupportURL=https://github.com/sabarisv15/arcnave
AppVersion=@VERSION@
VersionInfoVersion=@VERSION@.0
DefaultDirName={localappdata}\Programs\ArcNave
DefaultGroupName=ArcNave
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
SetupIconFile=payload\ArcNave.ico
UninstallDisplayIcon={app}\ArcNave.exe
OutputDir=.
OutputBaseFilename=ArcNave-@VERSION@-Windows-x64-Setup
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
CloseApplications=no
[Files]
Source: "payload\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs
[Icons]
Name: "{group}\ArcNave"; Filename: "{app}\ArcNave.exe"; Parameters: "--color-theme arcnave --scheme light --tab-layout vertical --ui-font ""Curious Sans"""; WorkingDir: "{app}"
Name: "{autodesktop}\ArcNave"; Filename: "{app}\ArcNave.exe"; Parameters: "--color-theme arcnave --scheme light --tab-layout vertical --ui-font ""Curious Sans"""; WorkingDir: "{app}"
Name: "{group}\ArcNave GCloud"; Filename: "{app}\Start-ArcNave-GCloud.bat"; IconFilename: "{app}\ArcNave.ico"; WorkingDir: "{app}"
Name: "{group}\ArcNave LAN"; Filename: "{app}\Start-ArcNave-LAN.bat"; IconFilename: "{app}\ArcNave.ico"; WorkingDir: "{app}"
Name: "{group}\Connection guide"; Filename: "{app}\README.txt"
[Run]
Filename: "{app}\ArcNave.exe"; Parameters: "--color-theme arcnave --scheme light --tab-layout vertical --ui-font ""Curious Sans"""; Description: "Open ArcNave locally"; Flags: postinstall nowait skipifsilent unchecked
