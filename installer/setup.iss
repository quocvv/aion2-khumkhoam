; FEATURE J: Windows Installer – AION 2 Ultimate Assistant Suite
; File: installer/setup.iss
; Dung Inno Setup 6.x de build: https://jrsoftware.org/isinfo.php
; Chay: iscc setup.iss → ra file dist\AION2Suite_Setup_v1.2.exe

#define AppName    "AION 2 Ultimate Assistant Suite"
#define AppVersion "1.2.0"
#define AppPublisher "AION2 Suite Team"
#define AppURL     "https://github.com/your-username/aion2-assistant-suite"
#define ExeName    "AION2_Suite.exe"

[Setup]
AppId={{A2SUITE-2026-AION2-GLOBAL-VN-TOOL}}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} v{#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}/issues
AppUpdatesURL={#AppURL}/releases

; Cai vao Program Files\AION2Suite
DefaultDirName={autopf}\AION2Suite
DefaultGroupName={#AppName}
AllowNoIcons=yes

; Output
OutputDir=..\dist
OutputBaseFilename=AION2Suite_Setup_v{#AppVersion}
SetupIconFile=..\assets\icon.ico
Compression=lzma2/ultra64
SolidCompression=yes

; Khong can quyen admin
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

; Windows 10 x64 tro len
MinVersion=10.0
ArchitecturesInstallIn64BitMode=x64

; Giao dien dep
WizardStyle=modern
WizardSizePercent=120
WizardResizable=yes

; Cho phep uninstall
Uninstallable=yes
UninstallDisplayName={#AppName}
UninstallDisplayIcon={app}\{#ExeName}

; Tu dong tao shortcut trong Add/Remove Programs
CreateUninstallRegKey=yes

[Languages]
Name: "vietnamese"; MessagesFile: "compiler:Languages\Default.isl"

[Tasks]
; Shortcut Desktop
Name: "desktopicon"; Description: "Tao shortcut tren Desktop"; GroupDescription: "Shortcut:"; Flags: unchecked
; Auto-start
Name: "autostart"; Description: "Tu dong khoi dong cung Windows"; GroupDescription: "Tuy chon:"; Flags: unchecked

[Files]
; File exe chinh
Source: "..\dist\{#ExeName}"; DestDir: "{app}"; Flags: ignoreversion

; Thu muc backend (neu dung one-folder thay vi one-file)
; Source: "..\dist\AION2_Suite\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs

; Thu muc assets
; Source: "..\assets\*"; DestDir: "{app}\assets"; Flags: ignoreversion recursesubdirs

; File README
; Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; Start Menu
Name: "{group}\{#AppName}";         Filename: "{app}\{#ExeName}"
Name: "{group}\Gỡ cài đặt";         Filename: "{uninstallexe}"

; Desktop shortcut (neu chon trong Tasks)
Name: "{autodesktop}\{#AppName}";   Filename: "{app}\{#ExeName}"; Tasks: desktopicon

[Registry]
; Auto-start khi khoi dong Windows (neu chon trong Tasks)
Root: HKCU; Subkey: "SOFTWARE\Microsoft\Windows\CurrentVersion\Run";
  ValueType: string; ValueName: "AION2Suite";
  ValueData: """{app}\{#ExeName}""";
  Flags: uninsdeletevalue; Tasks: autostart

; Ghi version vao Registry
Root: HKCU; Subkey: "SOFTWARE\AION2Suite";
  ValueType: string; ValueName: "InstallPath"; ValueData: "{app}"
Root: HKCU; Subkey: "SOFTWARE\AION2Suite";
  ValueType: string; ValueName: "Version";     ValueData: "{#AppVersion}"

[Run]
; Mo app ngay sau khi cai xong
Filename: "{app}\{#ExeName}"; Description: "Mo AION 2 Suite ngay bay gio"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; Xoa shortcut Registry khi gỡ
Filename: "reg"; Parameters: "delete ""HKCU\SOFTWARE\AION2Suite"" /f"; Flags: runhidden

[Code]
// ─── Kiem tra .NET / Visual C++ Runtime (tuy chon) ───────────────────────────
procedure InitializeWizard();
begin
  WizardForm.WelcomeLabel2.Caption :=
    'Cam on ban da tin dung AION 2 Ultimate Assistant Suite!' + #13#10 +
    #13#10 +
    'Cong cu ho tro game AION 2 Global voi cac tinh nang:' + #13#10 +
    '  - Viet Hoa Native 100% (UE5 LocRes)' + #13#10 +
    '  - Quan Ly Multi-Tab (WTS Sessions)' + #13#10 +
    '  - Auto-Potion Pixel (Win32 Safe)' + #13#10 +
    '  - DPS Meter & Kina Calculator' + #13#10 +
    '  - Ban Quyen HWID KeyAuth' + #13#10 +
    #13#10 +
    'Nhan Tiep tuc de bat dau cai dat.';
end;

function GetUninstallString(): String;
var
  sUnInstPath: String;
  sUnInstallString: String;
begin
  sUnInstPath := ExpandConstant('Software\Microsoft\Windows\CurrentVersion\Uninstall\{#emit SetupSetting("AppId")}_is1');
  sUnInstallString := '';
  if not RegQueryStringValue(HKLM, sUnInstPath, 'UninstallString', sUnInstallString) then
    RegQueryStringValue(HKCU, sUnInstPath, 'UninstallString', sUnInstallString);
  Result := sUnInstallString;
end;

// Canh bao neu da cai phien ban cu
function InitializeSetup(): Boolean;
var
  V: Integer;
  iResultCode: Integer;
  sUnInstallString: String;
begin
  Result := True;
  sUnInstallString := GetUninstallString();
  if sUnInstallString <> '' then begin
    V := MsgBox(
      'Phat hien ban cu AION 2 Suite da duoc cai dat.' + #13#10 +
      'Ban co muon go cai dat phien ban cu truoc khong?',
      mbConfirmation, MB_YESNO);
    if V = IDYES then begin
      sUnInstallString := RemoveQuotes(sUnInstallString);
      Exec(sUnInstallString, '/SILENT /NORESTART /SUPPRESSMSGBOXES', '',
           SW_HIDE, ewWaitUntilTerminated, iResultCode);
    end;
  end;
end;
