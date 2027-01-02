param([string]$Iscc = "", [switch]$Qa)

$ErrorActionPreference = "Stop"
$Desktop = Split-Path $PSScriptRoot -Parent
$Build = Join-Path $Desktop "build"
$Dist = Join-Path $Desktop "dist"
$Icon = Join-Path $Build "akane.ico"
$Exe = Join-Path $Dist "AKANE-Calculadora.exe"
$Zip = Join-Path $Dist "AKANE-Calculadora-windows.zip"
if (-not $Iscc) { $Iscc = Join-Path $Desktop ".inno\ISCC.exe" }

if (-not (Test-Path $Iscc)) { throw "ISCC.exe not found. Run installer\prepare-inno.ps1 or use -Iscc." }
foreach ($Required in $Exe, $Zip, $Icon, (Join-Path $Dist "LICENSE.txt")) {
    if (-not (Test-Path $Required)) { throw "$Required not found. Run build.ps1 first." }
}
foreach ($Notice in "Python-LICENSE.txt", "Tcl-license.terms", "Tk-license.terms", "PyInstaller-COPYING.txt") {
    if (-not (Test-Path (Join-Path $Dist "third-party-licenses\$Notice"))) { throw "$Notice not found. Run build.ps1 first." }
}

$Source = Get-Content (Join-Path $Desktop "akane\__init__.py") -Raw
if ($Source -notmatch 'VERSION = "(\d+\.\d+\.\d+)"') { throw "Application version not found" }
$Version = $Matches[1]
$Output = if ($Qa) { Join-Path $Build "qa" } else { $Dist }
$Arguments = @("/Qp", "/DAppVersion=$Version", "/DSourceDir=$Dist", "/DIconFile=$Icon", "/O$Output")
if ($Qa) { $Arguments += "/DQA" }
& $Iscc @Arguments (Join-Path $PSScriptRoot "akane.iss")
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed with exit code $LASTEXITCODE" }

if ($Qa) {
    Write-Host "Built $(Join-Path $Output 'AKANE-Calculadora-QA-Setup.exe')"
    exit 0
}
$Setup = Join-Path $Dist "AKANE-Calculadora-Setup-$Version.exe"
$Exe, $Zip, $Setup | ForEach-Object {
    $Hash = (Get-FileHash $_ -Algorithm SHA256).Hash.ToLower()
    "$Hash  $(Split-Path $_ -Leaf)"
} | Set-Content (Join-Path $Dist "SHA256SUMS.txt") -Encoding ascii
Write-Host "Built $Setup"
