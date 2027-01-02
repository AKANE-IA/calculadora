param([string]$Iscc = "")

$ErrorActionPreference = "Stop"
$Desktop = Split-Path $PSScriptRoot -Parent
$QaRoot = Join-Path $Desktop "build\qa"
$Target = Join-Path $QaRoot ("install-" + [guid]::NewGuid().ToString("N"))
$Setup = Join-Path $QaRoot "AKANE-Calculadora-QA-Setup.exe"
$Dist = Join-Path $Desktop "dist"
$Uninstall = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall"
$QaKey = Join-Path $Uninstall "{7C0B6E52-3B0E-4E0B-9C57-5E2A41D7F0A9}_is1"
$RealKey = Join-Path $Uninstall "{B41D2F6A-8E57-4C39-A1F3-0D96C7E8254B}_is1"
$Programs = [Environment]::GetFolderPath("Programs")
$QaShortcut = Join-Path $Programs "AKANE Calculadora QA.lnk"
$RealShortcut = Join-Path $Programs "AKANE Calculadora.lnk"
$RealTarget = Join-Path $env:LOCALAPPDATA "Programs\AKANE Calculadora"
$DefaultQaTarget = Join-Path $env:LOCALAPPDATA "Programs\AKANE Calculadora QA"
$Preferences = Join-Path $env:LOCALAPPDATA "AKANE Calculadora"
$InstalledExe = Join-Path $Target "AKANE-Calculadora.exe"
$Uninstaller = Join-Path $Target "unins000.exe"

function Assert-True($Condition, [string]$Message) {
    if (-not $Condition) { throw "FAILED: $Message" }
    Write-Host "ok  $Message"
}

function Get-FolderState([string]$Path) {
    if (-not (Test-Path $Path)) { return "absent" }
    (Get-ChildItem $Path -Recurse -File -Force | Sort-Object FullName | ForEach-Object {
        "$($_.FullName)|$((Get-FileHash $_.FullName -Algorithm SHA256).Hash)"
    }) -join "`n"
}

function Get-RealState {
    $Key = if (Test-Path $RealKey) { Get-ItemProperty $RealKey | Out-String } else { "absent" }
    $Link = if (Test-Path $RealShortcut) { (Get-FileHash $RealShortcut).Hash } else { "absent" }
    @($Key, $Link, (Get-FolderState $RealTarget), (Get-FolderState $Preferences)) -join "`n--`n"
}

function Invoke-Checked([string]$File, [string]$Arguments) {
    $Process = Start-Process -FilePath $File -ArgumentList $Arguments -PassThru
    $null = $Process.Handle
    if (-not $Process.WaitForExit(120000)) { throw "$File timed out" }
    $Process.ExitCode
}

function Wait-Gone([string]$Path) {
    $Limit = (Get-Date).AddSeconds(30)
    while ((Test-Path $Path) -and (Get-Date) -lt $Limit) { Start-Sleep -Milliseconds 200 }
    -not (Test-Path $Path)
}

foreach ($Existing in $QaKey, $QaShortcut, $DefaultQaTarget) {
    if (Test-Path $Existing) { throw "$Existing already exists. Remove the previous QA installation first." }
}
& (Join-Path $PSScriptRoot "build-installer.ps1") -Iscc $Iscc -Qa
$Before = Get-RealState
$Silent = "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART"
$Lock = $null
try {
    foreach ($Pass in "install", "reinstall") {
        $Code = Invoke-Checked $Setup "$Silent /CURRENTUSER /DIR=`"$Target`" /LOG=`"$(Join-Path $QaRoot "$Pass.log")`""
        Assert-True ($Code -eq 0) "$Pass exits with code 0"
        Assert-True (Test-Path $QaKey) "$Pass registers the QA uninstaller for the current user"
    }
    $Entry = Get-ItemProperty $QaKey
    Assert-True ($Entry.InstallLocation.TrimEnd("\") -eq $Target) "install location is the isolated folder"
    Assert-True ($Entry.DisplayName -eq "AKANE Calculadora QA") "display name is the QA name"
    Assert-True ($Entry.DisplayIcon -eq $InstalledExe) "display icon is the calculator"
    Assert-True (-not (Test-Path $DefaultQaTarget)) "default folder is not used"

    foreach ($File in Get-ChildItem $Dist -Recurse -File | Where-Object { $_.Name -in "AKANE-Calculadora.exe", "LICENSE.txt" -or $_.Directory.Name -eq "third-party-licenses" }) {
        $Relative = $File.FullName.Substring($Dist.Length + 1)
        $Copy = Join-Path $Target $Relative
        $Same = (Test-Path $Copy) -and (Get-FileHash $Copy).Hash -eq (Get-FileHash $File.FullName).Hash
        Assert-True $Same "$Relative is an exact copy"
    }
    Assert-True (Test-Path (Join-Path $Target "third-party-licenses\InnoSetup-license.txt")) "Inno Setup notice is installed"
    $Shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($QaShortcut)
    Assert-True ($Shortcut.TargetPath -eq $InstalledExe) "Start menu shortcut opens the installed calculator"
    Assert-True ((Invoke-Checked $InstalledExe "--comprobar") -eq 0) "installed calculator starts and calculates"

    $Lock = [IO.File]::Open($InstalledExe, "Open", "Read", "Read")
    $null = Invoke-Checked $Uninstaller $Silent
    Start-Sleep -Seconds 2
    Assert-True ((Test-Path $InstalledExe) -and (Test-Path $QaKey)) "uninstall stops while the calculator is in use"
    $Lock.Dispose()
    $Lock = $null

    $null = Invoke-Checked $Uninstaller $Silent
    Assert-True (Wait-Gone $Target) "uninstall removes the program folder"
    Assert-True (Wait-Gone $QaKey) "uninstall removes the registry entry"
    Assert-True (Wait-Gone $QaShortcut) "uninstall removes the Start menu shortcut"
    Assert-True ((Get-RealState) -ceq $Before) "real installation and preferences are unchanged"
    Write-Host "Installer QA passed"
}
finally {
    if ($Lock) { $Lock.Dispose() }
    if (Test-Path $Uninstaller) {
        $null = Invoke-Checked $Uninstaller $Silent
        $null = Wait-Gone $Target
    }
}
