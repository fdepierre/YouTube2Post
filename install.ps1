# YouTube2Post: installation on Windows, in one command (PowerShell, no administrator):
#
#   powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/fdepierre/YouTube2Post/stable/install.ps1 | iex"
#
# What it does, step by step (each one is skipped when already done):
#   1. uv (https://docs.astral.sh/uv/), which installs Python programs and Python itself
#   2. FFmpeg, with winget, for the YouTube downloads
#   3. YouTube2Post, in its own environment with Python 3.14 (downloaded by uv), from the
#      "stable" branch; with the NVIDIA libraries if the computer has an NVIDIA card
# Nothing needs git or an existing Python. To update later: yt --update
# To uninstall: uv tool uninstall youtube2post

$ErrorActionPreference = 'Stop'

# Where to install YouTube2Post from (the tests give their own copy)
$source = if ($env:YT2POST_SOURCE) { $env:YT2POST_SOURCE } else {
    'https://github.com/fdepierre/YouTube2Post/archive/refs/heads/stable.zip'
}

function Step($text) { Write-Host "`n$text" -ForegroundColor Cyan }

Step '[1/3] uv'
if (Get-Command uv -ErrorAction SilentlyContinue) {
    Write-Host '  already installed'
} else {
    powershell -ExecutionPolicy ByPass -c 'irm https://astral.sh/uv/install.ps1 | iex'
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"  # for this window
}

Step '[2/3] FFmpeg (for YouTube downloads)'
if (Get-Command ffmpeg -ErrorAction SilentlyContinue) {
    Write-Host '  already installed'
} elseif (Get-Command winget -ErrorAction SilentlyContinue) {
    winget install --id Gyan.FFmpeg.Essentials -e --accept-source-agreements --accept-package-agreements
} else {
    Write-Host '  winget is missing: install FFmpeg from https://www.gyan.dev/ffmpeg/builds/' -ForegroundColor Yellow
}

Step '[3/3] YouTube2Post'
$nvidia = Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -like '*NVIDIA*' }
$package = if ($nvidia) { 'youtube2post[gpu]' } else { 'youtube2post' }
if ($nvidia) { Write-Host "  NVIDIA card found ($($nvidia[0].Name)): with the GPU libraries" }
uv tool install --python 3.14 --force "$package @ $source"
if ($LASTEXITCODE -ne 0) { throw "The installation of YouTube2Post failed (uv exit code $LASTEXITCODE)." }
uv tool update-shell  # the "yt" command in every new terminal

Write-Host "`nYouTube2Post is installed." -ForegroundColor Green
Write-Host 'Open a NEW terminal, copy a YouTube link in the browser, then type:  yt'
Write-Host 'Transcripts go to the YouTube2Post folder in your Documents.'
