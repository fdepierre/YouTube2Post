#!/bin/sh
# YouTube2Post: installation on Linux, macOS and WSL, in one command (no sudo):
#
#   curl -LsSf https://raw.githubusercontent.com/fdepierre/YouTube2Post/stable/install.sh | sh
#
# With the chat about the transcripts (Ollama), end it with:  | sh -s -- --chat
#
# What it does, step by step (as install.ps1 on Windows):
#   1. uv (https://docs.astral.sh/uv/), which installs Python programs and Python itself;
#      skipped when already there
#   2. YouTube2Post, in its own environment with Python 3.14 (downloaded by uv), from the
#      "stable" branch; with the NVIDIA library if the computer has an NVIDIA card
# Nothing needs git, an existing Python or FFmpeg (the audio is decoded by PyAV).
# To update later: yt --update
# To uninstall: uv tool uninstall youtube2post

set -eu

# In a function called on the last line: a download cut in the middle runs nothing
main() {
    # Where to install YouTube2Post from (the tests give their own copy)
    source=${YT2POST_SOURCE:-https://github.com/fdepierre/YouTube2Post/archive/refs/heads/stable.zip}

    chat=
    for option in "$@"; do
        case $option in
            --chat) chat=yes ;;
            *) echo "Unknown option: $option (the only one is --chat)" >&2; exit 2 ;;
        esac
    done

    printf '\n[1/2] uv\n'
    # uv installs itself and yt in ~/.local/bin. The PATH of this script stays as it is:
    # with that folder in it, uv would not add it to the PATH of the next terminals.
    uv=$(command -v uv) || uv=$HOME/.local/bin/uv
    if [ -x "$uv" ]; then
        echo '  already installed'
    else
        # Downloaded first: a failed download stops here (in a pipe, sh would succeed)
        uv_installer=$(curl -LsSf https://astral.sh/uv/install.sh)
        printf '%s\n' "$uv_installer" | sh
    fi

    printf '\n[2/2] YouTube2Post\n'
    # Installed again without --chat: keep the chat if it is there, as --force replaces all
    for package in "$("$uv" tool dir)"/youtube2post/lib/python*/site-packages/ollama; do
        if [ -d "$package" ]; then chat=yes; fi
    done
    extras=
    if [ "$chat" ]; then
        extras=chat
        echo '  with the chat (it also needs Ollama: https://ollama.com/download)'
    fi
    # The GPU library exists for Linux on x86-64 only; nvidia-smi comes with the driver
    # (in WSL, with the Windows driver, in a folder that is not always on the PATH)
    if [ "$(uname -s)-$(uname -m)" = Linux-x86_64 ]; then
        gpu=$(PATH="$PATH:/usr/lib/wsl/lib" nvidia-smi -L 2> /dev/null | head -n 1) || gpu=
        case $gpu in
            GPU*)
                extras="gpu${extras:+,$extras}"
                echo "  NVIDIA card found (${gpu%% (UUID*}): with the GPU library" ;;
        esac
    fi
    "$uv" tool install --python 3.14 --force "youtube2post${extras:+[$extras]} @ $source"
    # The "yt" command in every new terminal (its "error" when that is already done is hidden)
    "$uv" tool update-shell 2> /dev/null || true

    printf '\nYouTube2Post is installed.\n'
    echo 'Open a NEW terminal, then:'
    echo '  1. in the browser, copy the link of a YouTube video'
    echo '  2. in the terminal, type  yt  and press Enter (or yt followed by the link)'
    echo 'Transcripts go to the YouTube2Post folder in your Documents (or in your home folder).'
}

main "$@"
