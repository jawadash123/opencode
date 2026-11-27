; GameCode Inno Setup script, Jawad variant
; Per-user install, asks for the OpenCode Zen key on a custom page, blank allowed.
; Config is installed to the user profile, in .gamecode, and the key is saved there.
; A fresh 2 day license stamp is written at the end of install.
; The uninstaller removes the app, the config in the user profile, and the app data.
#define MyAppName "GameCode"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Muhammad Jawad Ali"
#define MyAppExeName "gamecode.exe"

[Setup]
AppId={{3A7C1F2E-4B5A-4C9D-8E1F-2A6B8C9D0E1F}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\GameCode
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=.
OutputBaseFilename=GameCode-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "gamecode.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "prompts.enc"; DestDir: "{userprofile}\.gamecode"; Flags: ignoreversion
Source: "prompts.key"; DestDir: "{userprofile}\.gamecode"; Flags: ignoreversion
Source: "opencode.json"; DestDir: "{userprofile}\.gamecode"; Flags: ignoreversion
Source: "CREDITS.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "GAMECODE-DOCUMENTATION-GUIDE.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "skills\*"; DestDir: "{userprofile}\.gamecode\skills"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Parameters: "--gamecode-write-stamp"; StatusMsg: "Writing the GameCode license stamp..."; Flags: runhidden waituntilterminated

[Code]
var
  ZenKeyPage: TInputQueryWizardPage;

procedure InitializeWizard;
begin
  ZenKeyPage := CreateInputQueryPage(wpSelectDir, 'OpenCode Zen key', 'Enter your OpenCode Zen workspace key', 'GameCode uses a dedicated OpenCode Zen workspace key. Paste the key here, or leave it blank to use only Build and Plan. You can add a key later by saving it to the GameCode config folder. Never share your key with anyone.');
  ZenKeyPage.Add('Zen key:', False);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Key: String;
begin
  if CurStep = ssPostInstall then
  begin
    Key := Trim(ZenKeyPage.Values[0]);
    if Key <> '' then
      SaveStringToFile(ExpandConstant('{userprofile}\.gamecode\zen-key.txt'), Key, False);
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    DelTree(ExpandConstant('{userprofile}\.gamecode'), True, True, True);
    DelTree(ExpandConstant('{userappdata}\GameCode'), True, True, True);
  end;
end;
