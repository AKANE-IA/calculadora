param([string]$Python = "")

$ErrorActionPreference = "Stop"
$Desktop = $PSScriptRoot
$Repo = Split-Path $Desktop -Parent
$Venv = Join-Path $Desktop ".venv-build"
$Build = Join-Path $Desktop "build"
$Dist = Join-Path $Desktop "dist"
$Name = "AKANE-Calculadora"
$Exe = Join-Path $Dist "$Name.exe"
$VenvPython = Join-Path $Venv "Scripts\python.exe"

function Assert-Exit([string]$Step) {
    if ($LASTEXITCODE -ne 0) { throw "$Step failed with exit code $LASTEXITCODE" }
}

Push-Location $Desktop
$PreviousSeed = $env:PYTHONHASHSEED
$PreviousEpoch = $env:SOURCE_DATE_EPOCH
try {
    if (-not (Test-Path $VenvPython)) {
        if ($Python) { & $Python -m venv $Venv } else { & py -3.14 -m venv $Venv }
        Assert-Exit "Virtual environment"
    }
    & $VenvPython -c "import sys; sys.exit(sys.version_info[:2] != (3, 14))"
    Assert-Exit "Python 3.14 check"

    & $VenvPython -m pip install --disable-pip-version-check -r requirements-build.txt
    Assert-Exit "Dependency installation"

    & $VenvPython -m unittest discover -s tests -t .
    Assert-Exit "Tests"

    $Icon = Join-Path $Build "akane.ico"
    & $VenvPython -m akane.icono $Icon
    Assert-Exit "Icon generation"

    if (Test-Path $Exe) { Remove-Item $Exe }
    Remove-Item (Join-Path $Dist "$Name-Setup-*.exe") -ErrorAction SilentlyContinue
    $env:PYTHONHASHSEED = "1"
    $env:SOURCE_DATE_EPOCH = "1798761600"
    & $VenvPython -m PyInstaller --noconfirm --clean --onefile --windowed --noupx `
        --name $Name --icon $Icon --paths $Desktop `
        --add-data "$(Join-Path $Desktop 'akane\assets');akane/assets" `
        --distpath $Dist --workpath (Join-Path $Build "work") --specpath $Build `
        (Join-Path $Desktop "main.py")
    Assert-Exit "PyInstaller"

    $Check = Start-Process -FilePath $Exe -ArgumentList "--comprobar" -PassThru
    $null = $Check.Handle
    if (-not $Check.WaitForExit(60000)) {
        & taskkill /PID $Check.Id /T /F | Out-Null
        throw "Executable smoke test timed out"
    }
    if ($Check.ExitCode -ne 0) { throw "Executable smoke test failed with exit code $($Check.ExitCode)" }

    Copy-Item (Join-Path $Repo "LICENSE") (Join-Path $Dist "LICENSE.txt") -Force
    $Notices = Join-Path $Dist "third-party-licenses"
    & $VenvPython licencias.py $Notices
    Assert-Exit "Third-party licenses"
    & $VenvPython -m pip freeze | Set-Content (Join-Path $Build "build-environment.txt")
    Assert-Exit "Environment record"
    $Zip = Join-Path $Dist "$Name-windows.zip"
    Compress-Archive -Path $Exe, (Join-Path $Dist "LICENSE.txt"), $Notices -DestinationPath $Zip -Force
    $Exe, $Zip | ForEach-Object {
        $Hash = (Get-FileHash $_ -Algorithm SHA256).Hash.ToLower()
        "$Hash  $(Split-Path $_ -Leaf)"
    } | Set-Content (Join-Path $Dist "SHA256SUMS.txt") -Encoding ascii
    Write-Host "Built $Exe and $Zip"
}
finally {
    $env:PYTHONHASHSEED = $PreviousSeed
    $env:SOURCE_DATE_EPOCH = $PreviousEpoch
    Pop-Location
}
