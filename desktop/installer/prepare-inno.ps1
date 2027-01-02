$ErrorActionPreference = "Stop"
$Version = "6.7.3"
$Url = "https://github.com/jrsoftware/issrc/releases/download/is-6_7_3/innosetup-6.7.3.exe"
$Expected = "9c73c3bae7ed48d44112a0f48e66742c00090bdb5bef71d9d3c056c66e97b732"
$Desktop = Split-Path $PSScriptRoot -Parent
$Target = Join-Path $Desktop ".inno"
$Download = Join-Path $Desktop "build\inno-download"
$File = Join-Path $Download "innosetup-$Version.exe"

if (Test-Path (Join-Path $Target "ISCC.exe")) {
    Write-Host "Inno Setup is already available in $Target"
    exit 0
}
New-Item -ItemType Directory -Force $Download | Out-Null
if (-not (Test-Path $File)) {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $ProgressPreference = "SilentlyContinue"
    Invoke-WebRequest -Uri $Url -OutFile $File -UseBasicParsing
}
$Actual = (Get-FileHash $File -Algorithm SHA256).Hash.ToLower()
if ($Actual -ne $Expected) { throw "Unexpected SHA-256 for ${File}: $Actual" }
$Signature = Get-AuthenticodeSignature $File
if ($Signature.Status -ne "Valid") { throw "Invalid signature: $($Signature.Status)" }
Write-Host "SHA-256 verified. Signed by: $($Signature.SignerCertificate.Subject)"

$Arguments = "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER /PORTABLE=1 /DIR=`"$Target`""
$Process = Start-Process -FilePath $File -ArgumentList $Arguments -PassThru -Wait
if ($Process.ExitCode -ne 0) { throw "Inno Setup extraction failed with exit code $($Process.ExitCode)" }
if (-not (Test-Path (Join-Path $Target "ISCC.exe"))) { throw "ISCC.exe was not created in $Target" }
Write-Host "Inno Setup $Version is ready in $Target"
