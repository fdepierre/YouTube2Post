# YouTube2Post: installation on Windows, in one command (PowerShell, no administrator):
#
#   powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/fdepierre/YouTube2Post/stable/install.ps1 | iex"
#
# What it does, step by step (each one is skipped when already done):
#   1. uv (https://docs.astral.sh/uv/), which installs Python programs and Python itself
#   2. YouTube2Post, in its own environment with Python 3.14 (downloaded by uv), from the
#      "stable" branch; with the NVIDIA libraries if the computer has an NVIDIA card
# Nothing needs git, an existing Python or FFmpeg (the audio is decoded by PyAV).
# To update later: yt --update
# To uninstall: uv tool uninstall youtube2post

$ErrorActionPreference = 'Stop'

# Where to install YouTube2Post from (the tests give their own copy)
$source = if ($env:YT2POST_SOURCE) { $env:YT2POST_SOURCE } else {
    'https://github.com/fdepierre/YouTube2Post/archive/refs/heads/stable.zip'
}

function Step($text) { Write-Host "`n$text" -ForegroundColor Cyan }

Step '[1/2] uv'
if (Get-Command uv -ErrorAction SilentlyContinue) {
    Write-Host '  already installed'
} else {
    powershell -ExecutionPolicy ByPass -c 'irm https://astral.sh/uv/install.ps1 | iex'
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"  # for this window
}

Step '[2/2] YouTube2Post'
$nvidia = Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -like '*NVIDIA*' }
$package = if ($nvidia) { 'youtube2post[gpu]' } else { 'youtube2post' }
if ($nvidia) { Write-Host "  NVIDIA card found ($($nvidia[0].Name)): with the GPU libraries" }
uv tool install --python 3.14 --force "$package @ $source"
if ($LASTEXITCODE -ne 0) { throw "The installation of YouTube2Post failed (uv exit code $LASTEXITCODE)." }
uv tool update-shell  # the "yt" command in every new terminal

Write-Host "`nYouTube2Post is installed." -ForegroundColor Green
Write-Host 'Open a NEW terminal, then:'
Write-Host '  1. in the browser, copy the link of a YouTube video'
Write-Host '  2. in the terminal, type  yt  and press Enter (do not paste the link alone:'
Write-Host '     the terminal would take it for a command; yt followed by the link also works)'
Write-Host 'Transcripts go to the YouTube2Post folder in your Documents.'
