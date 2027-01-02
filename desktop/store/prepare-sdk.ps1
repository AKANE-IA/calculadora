$ErrorActionPreference = "Stop"
$Version = "10.0.26100.9457"
$Url = "https://api.nuget.org/v3-flatcontainer/microsoft.windows.sdk.buildtools/$Version/microsoft.windows.sdk.buildtools.$Version.nupkg"
$Expected = "bVwznDT8AETSle4ePhMLXMFrjvLjHje6AoHzX0cZgJ7nhBfixZID1t5GJvpiNANNbndO58BbLv9VfMHUbQ9mTA=="
$Root = Join-Path (Split-Path $PSScriptRoot -Parent) "build\store-sdk"
$Package = Join-Path $Root "buildtools-$Version.zip"
$Target = Join-Path $Root $Version

New-Item -ItemType Directory -Force $Root | Out-Null
if (-not (Test-Path $Package)) {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $ProgressPreference = "SilentlyContinue"
    Invoke-WebRequest -Uri $Url -OutFile $Package -UseBasicParsing
}
$Hex = (Get-FileHash $Package -Algorithm SHA512).Hash
$Bytes = [byte[]]::new($Hex.Length / 2)
for ($i = 0; $i -lt $Bytes.Length; $i++) { $Bytes[$i] = [Convert]::ToByte($Hex.Substring($i * 2, 2), 16) }
if ([Convert]::ToBase64String($Bytes) -cne $Expected) { throw "Unexpected SHA-512 for $Package" }
if (-not (Test-Path $Target)) { Expand-Archive -Path $Package -DestinationPath $Target }
foreach ($Name in "makeappx.exe", "makepri.exe") {
    $Tool = @(Get-ChildItem (Join-Path $Target "bin") -Recurse -Filter $Name | Where-Object { $_.Directory.Name -eq "x64" })
    if ($Tool.Count -ne 1) { throw "Expected one x64 $Name, found $($Tool.Count)" }
    $Signature = Get-AuthenticodeSignature $Tool[0].FullName
    if ($Signature.Status -ne "Valid" -or $Signature.SignerCertificate.Subject -notmatch "O=Microsoft Corporation,") {
        throw "Invalid signature on ${Name}: $($Signature.Status)"
    }
    Write-Host "$Name verified: $($Signature.SignerCertificate.Subject)"
}
Write-Host "Windows SDK BuildTools $Version verified with the SHA-512 published by nuget.org"
