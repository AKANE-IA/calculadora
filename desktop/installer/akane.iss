#ifndef AppVersion
  #error AppVersion is required
#endif
#ifndef SourceDir
  #error SourceDir is required
#endif
#ifndef IconFile
  #error IconFile is required
#endif

#define ExeName "AKANE-Calculadora.exe"

#ifdef QA
  #define AppName "AKANE Calculadora QA"
  #define AppGuid "7C0B6E52-3B0E-4E0B-9C57-5E2A41D7F0A9"
  #define OutputName "AKANE-Calculadora-QA-Setup"
  #define UserModelId "AKANE.Calculadora.QA"
#else
  #define AppName "AKANE Calculadora"
  #define AppGuid "B41D2F6A-8E57-4C39-A1F3-0D96C7E8254B"
  #define OutputName "AKANE-Calculadora-Setup-" + AppVersion
  #define UserModelId "AKANE.Calculadora"
#endif

[Setup]
AppId={{{#AppGuid}}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=AKANE & Miquiliztli
AppPublisherURL=https://github.com/AKANE-IA/calculadora
AppSupportURL=https://github.com/AKANE-IA/calculadora
VersionInfoVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\{#AppName}
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile={#SourceDir}\LICENSE.txt
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\{#ExeName}
UninstallDisplayName={#AppName}
OutputBaseFilename={#OutputName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
RestartApplications=no
TouchDate=2027-01-01
TouchTime=00:00
TimeStampsInUTC=yes

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[CustomMessages]
en.CloseApp=The calculator is open. Close it, then select Retry to uninstall it.
es.CloseApp=La calculadora está abierta. Ciérrala y pulsa Reintentar para desinstalarla.

[Files]
Source: "{#SourceDir}\{#ExeName}"; DestDir: "{app}"; Flags: ignoreversion touch
Source: "{#SourceDir}\LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion touch
Source: "{#SourceDir}\third-party-licenses\*"; DestDir: "{app}\third-party-licenses"; Flags: ignoreversion touch
Source: "{#CompilerPath}\license.txt"; DestDir: "{app}\third-party-licenses"; DestName: "InnoSetup-license.txt"; Flags: ignoreversion touch

[Icons]
Name: "{userprograms}\{#AppName}"; Filename: "{app}\{#ExeName}"; WorkingDir: "{app}"; AppUserModelID: "{#UserModelId}"

[Run]
Filename: "{app}\{#ExeName}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[Code]
function IsInUse(const FileName: String): Boolean;
var
  Stream: TFileStream;
begin
  Result := False;
  if not FileExists(FileName) then
    Exit;
  try
    Stream := TFileStream.Create(FileName, $0012);
    Stream.Free;
  except
    Result := True;
  end;
end;

function InitializeUninstall: Boolean;
begin
  Result := True;
  while IsInUse(ExpandConstant('{app}\{#ExeName}')) do
  begin
    if UninstallSilent or
      (MsgBox(CustomMessage('CloseApp'), mbError, MB_RETRYCANCEL) <> IDRETRY) then
    begin
      Result := False;
      Exit;
    end;
  end;
end;
