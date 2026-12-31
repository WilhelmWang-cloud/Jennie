[Setup]
AppId={{853DAFA2-4BA1-4795-8DD4-A2F166C44EB9}
AppName=Jennie
AppVersion={#AppVersion}
AppPublisher=WilhelmWang-cloud
AppPublisherURL=https://github.com/WilhelmWang-cloud/Jennie
AppSupportURL=https://github.com/WilhelmWang-cloud/Jennie/issues
AppUpdatesURL=https://github.com/WilhelmWang-cloud/Jennie/releases
VersionInfoVersion={#AppVersion}.0
VersionInfoProductName=Jennie
SetupIconFile={#AppIcon}
DefaultDirName={localappdata}\Programs\Jennie
DefaultGroupName=Jennie
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\Jennie.exe
OutputDir=..\release
OutputBaseFilename={#OutputName}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
PrivilegesRequired=lowest
Compression=lzma2
SolidCompression=yes
WizardStyle=modern dynamic
CloseApplications=yes
ChangesAssociations=no
UsePreviousLanguage=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
#if FileExists(SourcePath + "..\build\ChineseSimplified.isl")
Name: "chinesesimplified"; MessagesFile: "..\build\ChineseSimplified.isl"
#endif

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\Jennie\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Jennie"; Filename: "{app}\Jennie.exe"; WorkingDir: "{app}"; AppUserModelID: "{#AppUserModelID}"
Name: "{autodesktop}\Jennie"; Filename: "{app}\Jennie.exe"; WorkingDir: "{app}"; AppUserModelID: "{#AppUserModelID}"; Tasks: desktopicon

[Run]
Filename: "{app}\Jennie.exe"; Description: "{cm:LaunchProgram,Jennie}"; Flags: nowait postinstall skipifsilent
