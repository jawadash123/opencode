; GameCode v2 NSIS installer script, Jawad variant
; Built with NSIS 3.09 on Linux (makensis). Per-user install, Zen key page
; with blank allowed, config in the user profile, fresh 2 day license stamp
; at the end (via the hidden gamecode.exe --gamecode-write-stamp mode), and
; a working uninstaller that removes the app, config, and app data.
; v2 differences from the v1 script: the TUI keybinds config cli.json is
; also copied to the GameCode config folder, and the bundled opencode.json
; is the v2 config (stock OpenCode v2 format, same 13 agents).
!include "MUI2.nsh"
!include "nsDialogs.nsh"
!include "LogicLib.nsh"

Name "GameCode"
OutFile "GameCode-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\GameCode"
RequestExecutionLevel user
ShowInstDetails show
ShowUninstDetails show

Var ZenKey
Var ZenKeyText

!insertmacro MUI_PAGE_WELCOME
Page custom ZenKeyPage ZenKeyPageLeave
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function ZenKeyPage
  nsDialogs::Create 1018
  Pop $0
  ${NSD_CreateLabel} 0 0 100% 24u "OpenCode Zen key"
  ${NSD_CreateLabel} 0 28u 100% 48u "GameCode uses a dedicated OpenCode Zen workspace key. Enter the key here, or leave it blank to use only Build and Plan. You can add a key later by saving it to the GameCode config folder. Never share your key with anyone."
  ${NSD_CreateText} 0 84u 100% 12u ""
  Pop $ZenKeyText
  nsDialogs::Show
FunctionEnd

Function ZenKeyPageLeave
  ${NSD_GetText} $ZenKeyText $ZenKey
FunctionEnd

Section "GameCode" SecGameCode
  SetOutPath "$INSTDIR"
  File "gamecode.exe"
  File "CREDITS.md"
  File "GAMECODE-DOCUMENTATION-GUIDE.md"
  SetOutPath "$PROFILE\.gamecode"
  File "prompts.enc"
  File "prompts.key"
  File "opencode.json"
  File "cli.json"
  SetOutPath "$PROFILE\.gamecode\skills"
  File /r "skills\*.*"
  ${If} $ZenKey != ""
    FileOpen $0 "$PROFILE\.gamecode\zen-key.txt" w
    FileWrite $0 $ZenKey
    FileClose $0
  ${EndIf}
  CreateDirectory "$SMPROGRAMS\GameCode"
  CreateShortcut "$SMPROGRAMS\GameCode\GameCode.lnk" "$INSTDIR\gamecode.exe"
  CreateShortcut "$SMPROGRAMS\GameCode\Uninstall GameCode.lnk" "$INSTDIR\uninstall.exe"
  WriteUninstaller "$INSTDIR\uninstall.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\GameCode" "DisplayName" "GameCode"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\GameCode" "UninstallString" "$INSTDIR\uninstall.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\GameCode" "Publisher" "Muhammad Jawad Ali"
  ExecWait '"$INSTDIR\gamecode.exe" --gamecode-write-stamp'
SectionEnd

Section "Uninstall"
  Delete "$INSTDIR\gamecode.exe"
  Delete "$INSTDIR\CREDITS.md"
  Delete "$INSTDIR\GAMECODE-DOCUMENTATION-GUIDE.md"
  Delete "$INSTDIR\uninstall.exe"
  RMDir /r "$INSTDIR"
  RMDir /r "$PROFILE\.gamecode"
  RMDir /r "$APPDATA\GameCode"
  Delete "$SMPROGRAMS\GameCode\GameCode.lnk"
  Delete "$SMPROGRAMS\GameCode\Uninstall GameCode.lnk"
  RMDir "$SMPROGRAMS\GameCode"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\GameCode"
SectionEnd
