; #125: offline, per-user installer. Inputs are generated from a verified manifest.
#include "..\build\windows-installer\inputs.iss"

#ifdef LifecycleTestRevision
  #if (LifecycleTestRevision != "1") && (LifecycleTestRevision != "2")
    #error Unsupported lifecycle test revision
  #endif
  #define InstallVersion ProductVersion + "." + LifecycleTestRevision
  #define DisplayName "Desktop-2FA TEST ONLY"
  #define Identity "{87DD5004-8E0A-4C6E-B725-647D1C1B1101}"
  #define DirectoryName "Desktop-2FA-Installer-Test"
  #define ArtifactName "Desktop2FA-LIFECYCLE-TEST-" + InstallVersion
#else
  #define InstallVersion ProductVersion
  #define DisplayName "Desktop-2FA"
  #define Identity "{4F3540CB-8138-42B9-97D7-74944CC5E858}"
  #define DirectoryName "Desktop-2FA"
  #define ArtifactName "Desktop2FA-" + ProductVersion + "-win11-x64-setup"
#endif

[Setup]
AppId={{#Identity}
AppName={#DisplayName}
AppVersion={#InstallVersion}
AppPublisher=Łukasz Perek
AppPublisherURL=https://desktop-2fa.org
DefaultDirName={localappdata}\Programs\{#DirectoryName}
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.22000
OutputDir=..\dist\windows
OutputBaseFilename={#ArtifactName}
SetupIconFile=..\src\desktop_2fa\app\resources\desktop2fa.ico
UninstallDisplayIcon={app}\versions\{#InstallVersion}\Desktop2FA.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableWelcomePage=no
WizardImageFile=..\build\windows-installer\wizard-logo.png
WizardSmallImageFile=..\build\windows-installer\wizard-small-logo.png
WizardImageBackColor=$000000
WizardSmallImageBackColor=$000000
CloseApplications=no
CloseApplicationsFilter=*.exe,*.dll,*.pyd
RestartApplications=no
SetupLogging=no
VersionInfoVersion={#InstallVersion}

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "pl"; MessagesFile: "compiler:Languages\Polish.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "ja"; MessagesFile: "compiler:Languages\Japanese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
#include "..\build\windows-installer\files.iss"
#ifdef LifecycleTestRevision
  #if LifecycleTestRevision == "1"
Source: "..\build\windows-installer\lifecycle-old-only.txt"; DestDir: "{app}\versions\{#InstallVersion}"; Flags: ignoreversion
  #endif
#endif

[Icons]
Name: "{userprograms}\{#DisplayName}"; Filename: "{app}\versions\{#InstallVersion}\Desktop2FA.exe"; AppUserModelID: "Desktop2FA.Desktop"
Name: "{userdesktop}\{#DisplayName}"; Filename: "{app}\versions\{#InstallVersion}\Desktop2FA.exe"; Check: DesktopShortcutWanted; AppUserModelID: "Desktop2FA.Desktop"

; No wildcard deletion, data migration, network download or automatic app launch.

[CustomMessages]
en.CloseApp=Close Desktop-2FA and try again. No application was closed automatically.
pl.CloseApp=Zamknij Desktop-2FA i spróbuj ponownie. Instalator nie zamknął aplikacji automatycznie.
de.CloseApp=Schließen Sie Desktop-2FA und versuchen Sie es erneut. Die Anwendung wurde nicht automatisch geschlossen.
it.CloseApp=Chiudi Desktop-2FA e riprova. L'applicazione non è stata chiusa automaticamente.
ja.CloseApp=Desktop-2FA を終了して、もう一度お試しください。アプリは自動的に終了されていません。
en.CheckFailed=Could not check running applications or installed version. No changes were made.
pl.CheckFailed=Nie można sprawdzić uruchomionych aplikacji lub zainstalowanej wersji. Nie wprowadzono zmian.
de.CheckFailed=Laufende Anwendungen oder die installierte Version konnten nicht geprüft werden. Keine Änderungen vorgenommen.
it.CheckFailed=Impossibile verificare le applicazioni in esecuzione o la versione installata. Nessuna modifica effettuata.
ja.CheckFailed=実行中のアプリまたはインストール済みバージョンを確認できませんでした。変更は行われていません。
en.NewerVersion=A newer Desktop-2FA version is already installed. This installer cannot replace it.
pl.NewerVersion=Nowsza wersja Desktop-2FA jest już zainstalowana. Ten instalator nie może jej zastąpić.
de.NewerVersion=Eine neuere Desktop-2FA-Version ist bereits installiert. Sie kann nicht durch diese Version ersetzt werden.
it.NewerVersion=È già installata una versione più recente di Desktop-2FA. Questo programma non può sostituirla.
ja.NewerVersion=新しいバージョンの Desktop-2FA が既にインストールされています。このインストーラーでは置き換えられません。

[Code]
var
  InstallationHandle: THandle;

function NativeCreateMutex(Security: NativeUInt; InitialOwner: Integer; Name: String): THandle;
  external 'CreateMutexW@kernel32.dll stdcall';
function NativeOpenMutex(Access: Cardinal; Inherit: Integer; Name: String): THandle;
  external 'OpenMutexW@kernel32.dll stdcall';
function NativeCloseHandle(Handle: THandle): Integer;
  external 'CloseHandle@kernel32.dll stdcall';

function DesktopShortcutWanted(): Boolean;
begin
  Result := WizardIsTaskSelected('desktopicon') or
    FileExists(ExpandConstant('{userdesktop}\{#DisplayName}.lnk'));
end;

function AcquireInstallationGuard(): Boolean;
var
  Prefix: String;
  ActiveHandle: THandle;
  Error: Cardinal;
begin
  Result := False;
  Prefix := 'Global\Desktop2FA.' + Lowercase(GetSHA256OfString(UTF8Encode(ExpandConstant('{localappdata}'))));
  InstallationHandle := NativeCreateMutex(0, 0, Prefix + '.Installer');
  Error := DLLGetLastError;
  if (InstallationHandle = 0) or (Error = 183) then
  begin
    if InstallationHandle <> 0 then NativeCloseHandle(InstallationHandle);
    InstallationHandle := 0;
    SuppressibleMsgBox(CustomMessage('CheckFailed'), mbError, MB_OK, IDOK);
    exit;
  end;
  { Register BEFORE checking the app marker. Keep it until installer exit. }
  ActiveHandle := NativeOpenMutex($00100000, 0, Prefix + '.Application');
  Error := DLLGetLastError;
  if ActiveHandle <> 0 then
  begin
    NativeCloseHandle(ActiveHandle);
    SuppressibleMsgBox(CustomMessage('CloseApp'), mbError, MB_OK, IDOK);
  end
  else if Error = 2 then Result := True
  else SuppressibleMsgBox(CustomMessage('CheckFailed'), mbError, MB_OK, IDOK);
  if not Result then
  begin
    NativeCloseHandle(InstallationHandle);
    InstallationHandle := 0;
  end;
end;

function InitializeSetup(): Boolean;
var
  Installed: String;
  InstalledVersion, IncomingVersion: Int64;
begin
  Result := False;
  if RegQueryStringValue(HKCU64,
    'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#Identity}_is1',
    'DisplayVersion', Installed) then
  begin
    if not StrToVersion(Installed, InstalledVersion) or
       not StrToVersion('{#InstallVersion}', IncomingVersion) then
    begin
      SuppressibleMsgBox(CustomMessage('CheckFailed'), mbError, MB_OK, IDOK);
      exit;
    end;
    if ComparePackedVersion(InstalledVersion, IncomingVersion) > 0 then
    begin
      SuppressibleMsgBox(CustomMessage('NewerVersion'), mbError, MB_OK, IDOK);
      exit;
    end;
  end;
  Result := AcquireInstallationGuard();
end;

procedure DeinitializeSetup();
begin
  if InstallationHandle <> 0 then NativeCloseHandle(InstallationHandle);
end;

function InitializeUninstall(): Boolean;
begin
  Result := AcquireInstallationGuard();
end;

procedure DeinitializeUninstall();
begin
  if InstallationHandle <> 0 then NativeCloseHandle(InstallationHandle);
end;
