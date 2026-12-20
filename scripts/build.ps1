param(
    [ValidateSet('onefile','onedir')][string]$Mode = 'onefile',
    [string]$OutputDirectory = 'dist',
    [string]$WorkDirectory = 'build'
)
$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path $PSScriptRoot -Parent
Push-Location $ProjectRoot
try {
    $BuildArgs = @('-m', 'PyInstaller', '--noconfirm', '--windowed',
        "--$Mode", '--name', 'TGProxy', '--paths', "$ProjectRoot\src",
        '--distpath', $OutputDirectory, '--workpath', $WorkDirectory, '--specpath', $WorkDirectory,
        '--icon', "$ProjectRoot\assets\icon.ico", '--add-data', "$ProjectRoot\assets;assets",
        '--add-data', "$ProjectRoot\third_party;third_party", '--add-data', "$ProjectRoot\LICENSE;third_party",
        '--add-data', "$ProjectRoot\THIRD_PARTY_NOTICES.md;third_party", '--hidden-import', 'PySide6.QtSvg',
        '--exclude-module', 'tkinter', '--exclude-module', 'unittest', "$ProjectRoot\run.py")
    & python @BuildArgs
    if ($LASTEXITCODE -ne 0) { throw 'Executable build failed.' }
    Write-Host "Build complete. Output is in $OutputDirectory."
} finally {
    Pop-Location
}

if ($env:GITHUB_ACTIONS -eq 'true') {
    python scripts/verify_windows.py "$OutputDirectory/TGProxy.exe"
    if ($LASTEXITCODE -ne 0) { throw 'Packaged Windows verification failed' }
}
