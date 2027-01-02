param([string]$Python = "")

$ErrorActionPreference = "Stop"
$Desktop = Split-Path $PSScriptRoot -Parent
$Dist = Join-Path $Desktop "dist"
$Output = Join-Path $Dist "store"
$Work = Join-Path $Desktop "build\store"
$Package = Join-Path $Work "package"
$Index = Join-Path $Work "index"
$Unpacked = Join-Path $Work "unpacked"
$Msix = Join-Path $Output "AKANE-Calculator-1.1.0.0-x64.msix"
if (-not $Python) { $Python = Join-Path $Desktop ".venv-build\Scripts\python.exe" }

function Assert-Exit([string]$Step) {
    if ($LASTEXITCODE -ne 0) { throw "$Step failed with exit code $LASTEXITCODE" }
}

& (Join-Path $PSScriptRoot "prepare-sdk.ps1")
$Tools = Get-ChildItem (Join-Path $Desktop "build\store-sdk") -Recurse -Filter "makeappx.exe" |
    Where-Object { $_.Directory.Name -eq "x64" } | Select-Object -First 1
$MakeAppx = $Tools.FullName
$MakePri = Join-Path $Tools.DirectoryName "makepri.exe"

if (Test-Path $Work) { Remove-Item $Work -Recurse -Force }
New-Item -ItemType Directory -Force $Package, $Index, $Output | Out-Null
& $Python (Join-Path $PSScriptRoot "recursos.py") (Join-Path $Index "Assets") (Join-Path $Output "store-logo-300.png")
Assert-Exit "Assets"
$Manifest = Join-Path $PSScriptRoot "AppxManifest.xml"
& $MakePri new /pr $Index /cf (Join-Path $PSScriptRoot "priconfig.xml") /mn $Manifest /of (Join-Path $Package "resources.pri") /o
Assert-Exit "MakePri"

Copy-Item (Join-Path $Index "Assets") $Package -Recurse
Copy-Item $Manifest $Package
Copy-Item (Join-Path $Dist "AKANE-Calculadora.exe") $Package
Copy-Item (Join-Path (Split-Path $Desktop -Parent) "LICENSE") (Join-Path $Package "LICENSE.txt")
Copy-Item (Join-Path $Dist "third-party-licenses") $Package -Recurse
& $MakeAppx pack /o /h SHA256 /d $Package /p $Msix
Assert-Exit "MakeAppx pack"
& $MakeAppx unpack /o /p $Msix /d $Unpacked
Assert-Exit "MakeAppx unpack"
& $Python (Join-Path $PSScriptRoot "verificar.py") $Msix $Dist $Unpacked
Assert-Exit "Package verification"

$Hash = (Get-FileHash $Msix -Algorithm SHA256).Hash.ToLower()
"$Hash  $(Split-Path $Msix -Leaf)" | Set-Content (Join-Path $Output "SHA256SUMS.txt") -Encoding ascii
Write-Host "Built $Msix"
