; Makes dist\ADA-Setup.exe from dist\ADA. scripts\build.bat runs it.
; It installs for one person, so it never asks for administrator rights.
#ifndef Name
  #define Name "ADA"
  #define Id "{{6E1B0B7C-5B0E-4C57-9C0B-ADA0ADA0ADA0}"
  #define Mutex "ADA-Anti-Doom-App"
  #define RunName "ADA Anti Doom App"
#endif

[Setup]
AppId={#Id}
AppName={#Name}
AppVersion=1.1.0
AppPublisher=ADA: Anti Doom App
AppPublisherURL=https://github.com/yashvardhan-unlimited/ADA-Anti-Doom-App
DefaultDirName={localappdata}\Programs\{#Name}
PrivilegesRequired=lowest
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
; Installing over a running ADA: quit it from its icon next to the clock first. During a lock that takes 2 minutes, here too.
; Uninstalling stops it by itself, see [Code].
AppMutex={#Mutex}
CloseApplications=no
ArchitecturesAllowed=x64compatible
MinVersion=10.0.22000
OutputDir=..\dist
OutputBaseFilename={#Name}-Setup
SetupIconFile=..\assets\ada.ico
UninstallDisplayName={#Name}
UninstallDisplayIcon={app}\ADA.exe
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes

[Tasks]
Name: desktop; Description: "Put ADA on the desktop"

[InstallDelete]
; Parts of an older version
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\ADA\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{userprograms}\{#Name}"; Filename: "{app}\ADA.exe"; AppUserModelID: "ADA.AntiDoomApp"
Name: "{userdesktop}\{#Name}"; Filename: "{app}\ADA.exe"; AppUserModelID: "ADA.AntiDoomApp"; Tasks: desktop

[Registry]
; Starting with Windows is turned on in ADA's Settings. Removing ADA turns it off.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "{#RunName}"; ValueType: none; Flags: uninsdeletevalue dontcreatekey

[Run]
Filename: "{app}\ADA.exe"; Description: "Open ADA"; Flags: postinstall nowait skipifsilent

[Code]
{ ADA.exe does both itself, because it knows where its data and its key are }
procedure AskAda(What: String);
var Code: Integer;
begin
  Exec(ExpandConstant('{app}\ADA.exe'), What, '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
begin
  if Step = usAppMutexCheck then
    AskAda('--stop');
  if Step = usUninstall then
    if SuppressibleMsgBox('Do you also want to delete your ADA data?' + #13#10#13#10 +
        'That is your timetable, alarms, goals, screen time, settings and Sarvam key on this laptop. It cannot be undone.' + #13#10#13#10 +
        'Choose No to keep it for the next time you install ADA.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
      AskAda('--delete-data');
end;
