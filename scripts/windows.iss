[Setup]
AppId={{853DAFA2-4BA1-4795-8DD4-A2F166C44EB9}
AppName=Jennie
AppVersion={#AppVersion}
AppPublisher=WilhelmWang-cloud
AppPublisherURL=https://github.com/WilhelmWang-cloud/Jennie
AppSupportURL=https://github.com/WilhelmWang-cloud/Jennie/issues
DefaultDirName={localappdata}\Programs\Jennie
DefaultGroupName=Jennie
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\Jennie.exe
OutputDir=..\release
OutputBaseFilename={#OutputName}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
PrivilegesRequired=lowest
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\Jennie\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Jennie"; Filename: "{app}\Jennie.exe"
Name: "{autodesktop}\Jennie"; Filename: "{app}\Jennie.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Jennie.exe"; Description: "{cm:LaunchProgram,Jennie}"; Flags: nowait postinstall skipifsilent
