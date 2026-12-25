# YouTube2Post: development

How to work on the program: run it from a clone, test it, publish a version. To install and
use it, see the [README](../README.md).

## Run from a clone

Python 3.11 or newer (yt-dlp requires it since October 2026), 3.14 recommended. No FFmpeg
program: the audio is downloaded as YouTube serves it and decoded by PyAV.

### Windows

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.14 -e
winget install --id Ollama.Ollama -e        # only for the chat (-c, -f)
```

Close and reopen PowerShell, then:

```powershell
git clone https://github.com/fdepierre/YouTube2Post.git
cd YouTube2Post
py -3.14 -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[chat,test]"
.\.venv\Scripts\yt --doctor
```

### Linux, macOS, WSL

```bash
git clone https://github.com/fdepierre/YouTube2Post.git
cd YouTube2Post
python3.14 -m venv .venv            # or a conda environment
.venv/bin/python -m pip install -e ".[chat,test]"
.venv/bin/yt --doctor
```

`pip install -e` (editable) installs the `yt` command from the clone itself: a change in the
code is used at the next run. Run from a clone, `yt` keeps `config.json`, `tmp/` and `work/`
in the clone (because `config.json` is there), not in `Documents/YouTube2Post`.
`python yt2post.py ...` works the same, with `pip install -r requirements.txt`.

With an NVIDIA card (Windows or Linux on x86-64), add cuBLAS for CUDA 12, the only CUDA
library CTranslate2 loads (about 630 MB with the NVRTC it requires): `pip install -e ".[chat,gpu,test]"`, or
`pip install nvidia-cublas-cu12`. cuDNN is not needed since CTranslate2 4.6.3 (its
convolutions in pure CUDA), and CTranslate2 runs on the CPU on Linux ARM and macOS.
The program finds them in site-packages (no PATH or `LD_LIBRARY_PATH` to set) and tests the
GPU again at the next run (result in `~/.cache/yt2post/device.json`, per Python environment;
delete it to test again).

### A `yt` command from a conda environment

Without activating the environment each time, in `~/.bashrc` (Linux, WSL):

```bash
alias yt='conda run --no-capture-output -n p3.14 yt'               # after pip install -e .
alias yt='conda run --no-capture-output -n p3.14 python /path/to/YouTube2Post/yt2post.py'
```

Each Python environment has its own yt-dlp: `yt --update` in each. Deno on the PATH is
shared by all of them; without one, the `deno` package installed with the program is used.
Under WSL, the Deno installed by winget on Windows is not seen.

## Tests

```bash
pytest                                  # everything (a few tests use YouTube, the GPU, Ollama)
pytest tests/test_cli.py                # end to end: the program run as a user does
pytest --cov=modules --cov-report=html  # coverage, in htmlcov/index.html
```

The end-to-end tests run a copy of the program in a temporary folder (`-h`, `-t` on an mp3 and
a YouTube video, `-v`, the input prompt, `-c` and `-f` with answers typed to the chat). The
Ollama tests are skipped when Ollama is not running; `YT2POST_SKIP_YOUTUBE=1` skips the
YouTube ones.

### On GitHub

`.github/workflows/tests.yml` runs on every push and pull request, and every Monday:

- **Tests**: Linux and Windows, Python 3.11, 3.12 and 3.14 (required); 3.15 on Mondays
  only, for information: it waits for onnxruntime, used by faster-whisper (December
  2026). When it passes, add it to every run;
- **Install with uv**: what a user does on a new computer: `install.ps1` on Windows (run as
  text, as the README's command does), `install.sh` on Linux, then `yt` on the test mp3 from
  another folder; the transcript must be in `Documents/YouTube2Post/work` (or
  `~/YouTube2Post/work` without Documents). Then the install again with the chat option;
- **Update with yt --update**: what a user's `yt --update` does when this commit is
  published: the current `stable` installed (`install.ps1` on Windows) and used on the test
  mp3, this commit put in its place, the installed version's own `yt --update`, then `yt` on
  the mp3 again. `.github/scripts/check_update.py` checks that the code was replaced, that
  the function of every launcher ever published on `stable` still exists (whatever uv does
  with the launchers), and warns when the program changed without a new version;
- **YouTube download**: a real download; YouTube often blocks GitHub's servers ("Sign in to
  confirm you're not a bot"), so it may fail without failing the run.

The weekly run catches a new version of a dependency that breaks the program, before users
do. Dependabot (`.github/dependabot.yml`) proposes new versions of the GitHub Actions every
month, as pull requests with their tests: merge them when green (`gh pr merge <n> --squash`).

## Publish a version

Users install and update from the **`stable`** branch (`install.ps1`, `install.sh`, the
README's commands, `yt --update`). Work on `main`; when a version is ready (tests
green on GitHub, tried on your computer):

```bash
git fetch origin
git push origin origin/main:refs/heads/stable    # main as it is on GitHub, not your local copy
```

Without `--force`, git refuses to overwrite anything on `stable`.

`yt --update` brings it to users (`uv tool upgrade youtube2post --reinstall-package
youtube2post`, which downloads the branch's archive again).

Two rules, learnt on 30 November 2026 (an update broke the installed `yt`):

- **Bump `version` in `pyproject.toml` for every published change.**
- **Never remove or rename a function an installed launcher uses.** uv writes the `yt`
  launcher at install time (`from yt2post import <function>`), and an update replaces the
  code but not the launcher: `yt2post.yt_command` stays as an alias of `main` for the
  launchers of version 0.9.0. To repair a broken launcher:
  `uv tool install --force --python 3.14 "youtube2post[gpu] @ <the stable.zip URL>"`.

The **Update** job on GitHub checks both before you publish: an error when a launcher's
function is missing, a warning when the program changed and the version did not (bump it
once per published version, not at every commit).

To try the installers before publishing, install from the clone (add `-Chat` or `--chat` for
the chat option):

```powershell
$env:YT2POST_SOURCE = "file:///C:/path/to/YouTube2Post"
powershell -ExecutionPolicy ByPass -File .\install.ps1
```

```bash
YT2POST_SOURCE=file:///path/to/YouTube2Post sh ./install.sh
```

The README's Windows command must stay typed directly in PowerShell: written as
`powershell -ExecutionPolicy ByPass -c "irm ... | iex"`, Microsoft Defender blocked it as a
Trojan on 23 December 2026 (a false alarm on that command line).

Not yet on PyPI: first, the generic `modules` package should be renamed (`youtube2post/`),
and a few people should have used the `stable` version for some weeks.

## Versions

- **Python:** minimum 3.11 (yt-dlp), recommended 3.14. Each October, the new Python enters the
  tests for information, becomes required when everything passes, recommended a year after
  its release; the version reaching its end of life leaves the tests and the minimum goes up.
- **Dependencies** (`pyproject.toml`): yt-dlp has only a minimum, it must follow YouTube;
  faster-whisper (1.2.x) and CTranslate2 (4.x) are bounded and raised after the tests. The
  audio is decoded by the program with PyAV (`transcriber.load_audio`), so any PyAV version
  works (faster-whisper 1.2.1 fails with PyAV 19 on its own).
- **CUDA:** CTranslate2 (>= 4.6.3) loads only cuBLAS for CUDA 12 (`nvidia-cublas-cu12`);
  the CUDA runtime is inside its wheel, cuDNN is not used. Check again when raising its
  bound: `grep -a -c -i cudnn` on its library in the wheel must stay 0.
  When it moves to CUDA 13, change `CUDA_LIBRARY_PACKAGES` in `device_selector.py` and the
  `[gpu]` option.
- **Line endings:** `.gitattributes` keeps LF everywhere, for the same files under Windows
  and WSL.

## How it works

- **Where the files go** (`modules/paths.py`): run from a clone (a `config.json` next to
  `yt2post.py`), in the clone; installed, in `Documents/YouTube2Post` (the real Documents
  folder on Windows, even moved to OneDrive; the home folder if there is no Documents),
  created at the first run; `YT2POST_HOME` wins.
- **Imports:** yt-dlp, faster-whisper and ollama are imported only when a step needs them, so
  `--help`, `--doctor` and `--update` work even when one is missing or broken.
- **YouTube:** yt-dlp solves YouTube's JavaScript challenges with Deno (first), or Node, Bun,
  QuickJS if found (`modules/js_runtime.py`). Failing clients are retried with others; a
  challenge failure is shown in one line, with the update hint.
- **Updates** (`modules/updates.py`): at most one PyPI request a day for yt-dlp's latest
  version (kept in `tmp/`), the version's age without network (warning after 30 days),
  `--update` with pip in the running Python, or with uv when installed with uv. On Windows,
  the running `yt.exe` cannot be overwritten: `--update` tries to move it to
  `yt.exe.<n>.old` before calling uv (put back if uv fails, deleted at the next update;
  why it could not be moved: with `-v`). If uv updated the program and only failed to
  copy the launcher in use (os error 32), the update is done: the launcher kept starts
  the tool's Python with the same command, so the new version.
- **Transcription:** the language given by YouTube for the audio track is used (Whisper's own
  detection only listens to the beginning); batched transcription with voice detection.
- **Chat:** the whole transcript is sent; the context size (`num_ctx`) is computed from it;
  the hidden reasoning of thinking models is turned off (about 5 times slower, without better
  summaries). With `-f`, the Whisper model is freed from GPU memory before the chat.
- **`-v`:** the computer (OS, WSL, Python, CPU, RAM, GPU), the load of each heavy step
  (sampled with `nvidia-smi`), the transcription and download details, and for the chat the
  Ollama server, the request, the model and its speed. Without `-v`, none of these
  measurements runs.
- **Windows output:** redirected to a file or a pipe, the output is written in UTF-8 (the
  default code page, cp1252, has no ✓).
- **Playlists with `-j`:** the state of each video (`transcribed`, `failed`, `pending`) is
  kept in `work/sources/youtube/playlists/<title>_<id>.json`, written after each video, so a
  long playlist is done in several runs (`-n`, `--redo`). See
  [DATA_LINEAGE.md](DATA_LINEAGE.md).

## Security checks

With `pip install pip-audit bandit ruff` and [gitleaks](https://github.com/gitleaks/gitleaks/releases):

```bash
pip-audit -r requirements.txt                                    # known vulnerabilities
bandit -r yt2post.py modules                                     # risky code patterns
ruff check --isolated --select F,E9,B yt2post.py modules tests   # errors and likely bugs
gitleaks git .                                                   # secrets in the git history
```

bandit's remaining notes (B404, B603) are about `subprocess`: every command runs with a fixed
argument list and no shell.

## Project structure

```
YouTube2Post/
├── modules/
│   ├── clipboard.py            # Read the YouTube URL from the clipboard, copy the result
│   ├── config_manager.py       # config.json
│   ├── device_selector.py      # CPU/GPU test for the transcription
│   ├── directory_manager.py    # tmp/ and work/
│   ├── doctor.py               # --doctor
│   ├── js_runtime.py           # JavaScript runtimes for yt-dlp (Deno first)
│   ├── ollama_manager.py       # Chat with Ollama
│   ├── paths.py                # Where config.json, tmp/ and work/ go
│   ├── progress.py             # Spinner and live progress line
│   ├── source_export.py        # Timestamped JSON (-j)
│   ├── sysinfo.py              # Hardware and load details (-v)
│   ├── transcriber.py          # Transcription (faster-whisper), audio decoding (PyAV)
│   ├── ui.py                   # Colours, numbered steps, UTF-8 output
│   ├── updates.py              # yt-dlp version check, --update
│   ├── youtube_downloader.py   # Download from YouTube (yt-dlp)
│   └── youtube_urls.py         # What a YouTube link points to (video, playlist)
├── tests/
├── docs/                       # This guide, DATA_LINEAGE.md (the JSON format)
├── .github/                    # Tests on GitHub (scripts/check_update.py), Dependabot
├── config.json                 # Settings when run from the clone
├── install.ps1                 # Installation on Windows in one command
├── install.sh                  # Installation on Linux, macOS and WSL in one command
├── pyproject.toml              # The package: dependencies, the "yt" command
├── requirements.txt            # Dependencies for "python yt2post.py"
└── yt2post.py                  # The program
```

## Contributing

Fork, make a branch, add tests for what you change, check that `pytest` passes, then open a
pull request.
