$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$appName = "YouTubeDownloadMusic"
$distDir = Join-Path $root "dist"
$releaseDir = Join-Path $root "release"
$packageDir = Join-Path $releaseDir $appName

Set-Location $root

py -3 -m pip install -r requirements.txt

$ffmpeg = Get-Command ffmpeg -ErrorAction SilentlyContinue
$ffprobe = Get-Command ffprobe -ErrorAction SilentlyContinue
if (-not $ffmpeg -or -not $ffprobe) {
    throw "ffmpeg/ffprobe not found in PATH. Install ffmpeg before building the portable package."
}

if (Test-Path $distDir) {
    Remove-Item -LiteralPath $distDir -Recurse -Force
}
if (Test-Path $releaseDir) {
    Remove-Item -LiteralPath $releaseDir -Recurse -Force
}

py -3 -m PyInstaller `
    --noconfirm `
    --clean `
    --windowed `
    --name $appName `
    --add-binary "$($ffmpeg.Source);." `
    --add-binary "$($ffprobe.Source);." `
    app.py

New-Item -ItemType Directory -Force -Path $releaseDir | Out-Null
Move-Item -LiteralPath (Join-Path $distDir $appName) -Destination $packageDir

$launcher = @"
@echo off
setlocal
cd /d "%~dp0"
start "" "$appName.exe"
"@
Set-Content -LiteralPath (Join-Path $packageDir "Start GUI.bat") -Value $launcher -Encoding ASCII

$notes = @"
YouTube Download Music Portable

Run:
  Start GUI.bat

Included:
  - YouTubeDownloadMusic.exe
  - ffmpeg.exe
  - ffprobe.exe
  - yt-dlp packaged inside the app

Downloads are saved to the selected output folder in the GUI.
"@
Set-Content -LiteralPath (Join-Path $packageDir "README_PORTABLE.txt") -Value $notes -Encoding ASCII

Write-Host "Portable package created:"
Write-Host $packageDir
