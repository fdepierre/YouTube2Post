# YouTube2Post: installation on Windows, in one command, typed in a PowerShell terminal (no administrator):
#
#   irm https://raw.githubusercontent.com/fdepierre/YouTube2Post/stable/install.ps1 | iex
#
# With the chat about the transcripts (Ollama), the option -Chat:
#
#   & ([scriptblock]::Create((irm https://raw.githubusercontent.com/fdepierre/YouTube2Post/stable/install.ps1))) -Chat
#
# Not inside powershell -c "...": on 23 December 2026, Microsoft Defender blocked that command
# line as Trojan:Win32/Commando.B!ml, a false alarm on its form (download, then run).
#
# What it does, step by step (each one is skipped when already done):
#   1. uv (https://docs.astral.sh/uv/), which installs Python programs and Python itself
#   2. YouTube2Post, in its own environment with Python 3.14 (downloaded by uv), from the
#      "stable" branch; with the NVIDIA libraries if the computer has an NVIDIA card
# Nothing needs git, an existing Python or FFmpeg (the audio is decoded by PyAV).
# To update later: yt --update
# To uninstall: uv tool uninstall youtube2post

[CmdletBinding()]  # an unknown option is an error
param([switch]$Chat)

# In a function called on the last line: its settings do not stay in the user's terminal
function Install-YouTube2Post([switch]$Chat) {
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
        # As a file, which the antivirus can check; ByPass, as uv's installer refuses to run
        # under the default execution policy of Windows
        $uvInstaller = Join-Path ([IO.Path]::GetTempPath()) "uv-install-$PID.ps1"
        Invoke-RestMethod https://astral.sh/uv/install.ps1 -OutFile $uvInstaller
        powershell -NoProfile -ExecutionPolicy ByPass -File $uvInstaller
        $code = $LASTEXITCODE
        Remove-Item $uvInstaller -ErrorAction SilentlyContinue
        if ($code -ne 0) { throw "The installation of uv failed (exit code $code)." }
        $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"  # for this window
    }

    Step '[2/2] YouTube2Post'
    $extras = @()
    $nvidia = Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -like '*NVIDIA*' }
    if ($nvidia) {
        $extras += 'gpu'
        Write-Host "  NVIDIA card found ($(@($nvidia)[0].Name)): with the GPU library"
    }
    # Installed again without -Chat: keep the chat if it is there, as --force replaces all
    if ($Chat -or (Test-Path "$(uv tool dir)\youtube2post\Lib\site-packages\ollama")) {
        $extras += 'chat'
        Write-Host '  with the chat (it also needs Ollama: https://ollama.com/download)'
    }
    $package = if ($extras) { "youtube2post[$($extras -join ',')]" } else { 'youtube2post' }
    uv tool install --python 3.14 --force "$package @ $source"
    if ($LASTEXITCODE -ne 0) { throw "The installation of YouTube2Post failed (uv exit code $LASTEXITCODE)." }
    uv tool update-shell  # the "yt" command in every new terminal

    Write-Host "`nYouTube2Post is installed." -ForegroundColor Green
    Write-Host 'Open a NEW terminal, then:'
    Write-Host '  1. in the browser, copy the link of a YouTube video'
    Write-Host '  2. in the terminal, type  yt  and press Enter (do not paste the link alone:'
    Write-Host '     the terminal would take it for a command; yt followed by the link also works)'
    Write-Host 'Transcripts go to the YouTube2Post folder in your Documents.'
}

Install-YouTube2Post -Chat:$Chat
