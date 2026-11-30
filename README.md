# YouTube Video Transcription and Chatbot

This project provides a comprehensive tool for processing YouTube videos and engaging in AI-powered discussions about their content. It combines video downloading, audio transcription, and interactive AI chat capabilities using state-of-the-art open-source tools.

## Features

### Core Functionality
- Download the audio of YouTube videos using `yt-dlp` (original language, small download)
- Transcribe audio to text using `faster-whisper` (or process a local .mp3 file directly)
- Use the GPU automatically when one works, the CPU otherwise
- Take the YouTube URL straight from the clipboard: copy the link, run one command
- Engage in interactive chat sessions about video content using `ollama` AI models

### Advanced Features
- Choice of the Ollama model among the installed ones (`-m`)
- Context size computed from the transcript, so the whole video fits in the chat
- Live progress with a pessimistic remaining time, and a detailed mode (`-v`)
- Everything runs on your computer: the transcript is only sent to your Ollama server

## Quick start (to use it, not to develop it)

**Windows**, in PowerShell (no administrator, no Python or git needed):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/fdepierre/YouTube2Post/stable/install.ps1 | iex"
```

It installs [uv](https://docs.astral.sh/uv/) (which installs Python programs and Python
itself), FFmpeg, then YouTube2Post with Python 3.14 and, if the computer has an NVIDIA card,
the GPU libraries. Read [install.ps1](install.ps1) first if you prefer: it is short.

**Linux, macOS, WSL**:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh        # then open a new terminal
uv tool install --python 3.14 "youtube2post @ https://github.com/fdepierre/YouTube2Post/archive/refs/heads/stable.zip"
```

(FFmpeg from your package manager, e.g. `sudo apt install ffmpeg`.)

Then, in a **new** terminal:

| You want to | Type |
|---|---|
| Transcribe a YouTube video | copy its link in the browser, then `yt` |
| Transcribe a given link or an mp3 file | `yt <link or file.mp3>` |
| Check that everything works | `yt --doctor` |
| Fix YouTube downloads that fail | `yt --update` |
| Every other option (playlists, JSON, chat...) | `yt2post --help` |

Transcripts go to the **YouTube2Post** folder in your **Documents**, with its `config.json`;
the path of each transcript is copied to the clipboard, ready to be given to an AI.
`yt --update` updates YouTube2Post and yt-dlp; `uv tool uninstall youtube2post` removes it.
These commands install the `stable` branch, the tested version.

## Installation (from a clone, to develop)

### Windows: everything with winget

In PowerShell, install the tools (each command can be run again safely):

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.14 -e
winget install --id Gyan.FFmpeg.Essentials -e
winget install --id Ollama.Ollama -e    # only for the chat options -c and -f
```

**Close and reopen PowerShell** (so the new commands are on the PATH), then:

```powershell
git clone https://github.com/fdepierre/YouTube2Post.git
cd YouTube2Post
python -m pip install -r requirements.txt
ollama pull qwen3.5:4b                  # only for the chat options -c and -f
python yt2post.py --doctor              # checks the installation, says how to fix each problem
python yt2post.py -t                    # transcribes the YouTube link copied in the browser
```

Deno, the JavaScript runtime `yt-dlp` needs for YouTube, is installed by `pip` with the
program (the `deno` package). A Deno already on the PATH is used first.

Python 3.14 is the recommended version (supported until October 2030); 3.11 is the
minimum. Transcription runs on the CPU with the `base`
model, or on an NVIDIA GPU with `large-v3-turbo` after one more command (see
[Transcription Device](#transcription-device-cpu--gpu)).

### All systems

1. **Clone the repository:**

   ```bash
   git clone https://github.com/fdepierre/YouTube2Post.git
   cd YouTube2Post
   ```

2. **Install the required packages** (Python 3.11 or newer, as yt-dlp requires since
   October 2026; 3.14 recommended):

   ```bash
   pip install -r requirements.txt
   ```

3. **Install the external tools:**

   - [FFmpeg](https://ffmpeg.org/download.html), on your PATH.

   On Windows, see the [winget commands](#windows-everything-with-winget) above.

   The JavaScript runtime that `yt-dlp` needs for YouTube, Deno, comes with the Python
   packages (the `deno` package from PyPI, official Deno binaries). A Deno on the PATH is
   used first; to install one for all your Python environments (Linux, WSL, macOS):

   ```bash
   curl -fsSL https://deno.land/install.sh | sh     # then reopen the terminal
   ```

   Under WSL, the Deno installed by winget on Windows is not seen: install it in WSL as above,
   or rely on the `deno` package. Node.js also works, but `yt-dlp` is tested with Deno first.

4. **Check the installation:**

   ```bash
   python yt2post.py --doctor
   ```

   Each line is ✓ (fine), ⚠ (works, should be fixed) or ✖ (a feature will not work), with
   the command that fixes it.

5. **Optional, NVIDIA GPU:** see [Transcription Device](#transcription-device-cpu--gpu).

6. **Ollama** (only for the chat options `-c` and `-f`):

   [Install Ollama](https://ollama.com/download) (it runs as a background service) and
   download at least one model, for example:

   ```bash
   ollama pull qwen3.5:4b
   ```

   There is no need to start the model with `ollama run`: Ollama loads it on the first question.

## Keeping it working: `--update`

YouTube changes often, and an old `yt-dlp` then stops downloading (for example, in November
2026, *"n challenge solving failed"*). `yt-dlp` publishes a stable version about once a month.

- At most once a day, a YouTube download first asks PyPI for the latest `yt-dlp` (a few
  seconds at most; nothing if offline) and says so in one yellow line if yours is older.
  Without network, a version older than 30 days is reported. Nothing is updated by itself.
  `YT2POST_NO_UPDATE_CHECK=1` turns this check off.
- When a download fails because YouTube's challenge could not be solved, the program offers
  to update `yt-dlp` at once.
- To update by hand:

  ```bash
  python yt2post.py --update          # or: yt --update (with the alias below)
  python yt2post.py --update --pre    # yt-dlp's development version, for a YouTube change
                                      # not yet fixed in the stable version
  ```

  Only `yt-dlp` is updated, in the Python that runs the program (your conda environment, for
  example). The other libraries (faster-whisper, CTranslate2, PyAV) change only when you
  update them, after the tests. From a git clone, `git pull` updates YouTube2Post itself.
- `python yt2post.py --doctor` shows the versions in use and what to fix.

Several Python environments (e.g. conda `p3.12` and `p3.14`) each have their own `yt-dlp`:
update each one. Deno on the PATH is shared by all of them (`deno upgrade` updates it).

## Usage

### Everyday use: copy the link, type `yt`

1. In the browser, copy the YouTube video link with `Ctrl+C`: on the video page press
   `Ctrl+L` then `Ctrl+C` (or use the Share button > Copy), or right-click a video
   thumbnail > *Copy link address*.
2. In the terminal, from any directory, type `yt` (see [the alias](#shortcut-a-yt-command)).
3. The program prints `Using YouTube URL from clipboard: ...`, downloads and transcribes the
   video, and ends with where the transcript was saved (see [Output](#output)); its full
   path is also copied to the clipboard.

With `-t` or `-f` and no URL, the program reads the YouTube URL from the clipboard
(Windows and WSL via PowerShell, macOS `pbpaste`, Linux `wl-paste`/`xclip`/`xsel`).
If the clipboard holds no YouTube URL, it asks for a URL or an mp3 file.

#### Shortcut: a `yt` command

Add an alias to `~/.bashrc` (Linux/WSL) or `~/.zshrc` (macOS), replacing the path with
your clone of the repository:

```bash
echo "alias yt='python /path/to/YouTube2Post/yt2post.py -t'" >> ~/.bashrc
source ~/.bashrc
```

If you use a conda environment, let the alias run in it, so you don't have to activate it
first (replace `myenv` with your environment name):

```bash
echo "alias yt='conda run --no-capture-output -n myenv python /path/to/YouTube2Post/yt2post.py -t'" >> ~/.bashrc
source ~/.bashrc
```

`yt` works from any directory: `config.json`, `tmp/` and `work/` are always taken from the
program's directory.

### Output

Each run shows its main steps numbered, then the result of each one:

```
[1/3] Loading the transcription model
  ✓ large-v3-turbo on CUDA (4s)

[2/3] Downloading the audio from YouTube https://youtu.be/...
  ✓ Video title, 7.1 MB (3s)

[3/3] Transcribing the audio
  Audio prepared in 0:07
  Transcribing 18:17 of audio (language: fr)...
  ✓ 18:17 of audio transcribed (fr) (26s)

Transcript saved to:
  Dir:  /path/to/YouTube2Post/work/
  File: Video_title_transcript.txt
  ✓ Text file path copied to the clipboard
```

The full path of the text transcript is copied to the clipboard, ready to paste, in the format
of where the program runs: `C:\Users\...` in PowerShell/cmd on Windows, `/mnt/c/Users/...`
in WSL (in the Windows clipboard, shared with Windows Terminal), `/home/...` on Linux or
macOS (`pbcopy`, `wl-copy`, `xclip` or `xsel`).

- While a step runs, a spinning line shows its progress: size, speed and remaining time
  while downloading (network retries are shown in yellow), position and remaining time
  while transcribing.
- `-v` / `--verbose` adds the technical details of each step, to understand or investigate:
  - the computer: OS and context (Windows, WSL, Linux), Python, CPU, RAM (in WSL, the VM's
    and the Windows host's), GPU with its memory, driver and temperature;
  - the load during each heavy step: CPU threads busy, GPU usage, memory peak and
    temperature (sampled with `nvidia-smi`, installed with the NVIDIA driver);
  - transcription: where the CPU/GPU choice comes from, model size, files and precision,
    the language (given by YouTube for the audio track, or detected with its confidence),
    speech kept after silence removal, speed;
  - download: yt-dlp's full log and the audio format;
  - chat: the Ollama server (version, address, where it runs: this computer, inside WSL or
    the Windows host), the API request sent (`think=false`, `num_ctx`), the GPU memory free
    for Ollama and the models already loaded, the model (parameters, quantization) and, after
    each answer, whether any reasoning was received, the tokens read and written, the speed,
    how much of the model is on the GPU or in RAM and until when Ollama keeps it loaded.
- Without `-v`, none of these measurements runs (no `nvidia-smi`, no extra Ollama request):
  the normal mode is not slowed down.
- Colours (step numbers, ✓, warnings in yellow, errors in red) and animations are used only
  in a terminal: redirected to a file, the output is plain text. Set the standard
  `NO_COLOR=1` environment variable to turn colours off.

### All options

```bash
# Transcribe the YouTube video whose URL is in the clipboard
python yt2post.py -t

# Transcribe a given YouTube video
python yt2post.py -t <YouTube_URL>

# Transcribe a local mp3 file (no user prompts, metadata auto-extracted)
python yt2post.py -t /path/to/audio.mp3

# Chat about an existing transcript (the file is required)
python yt2post.py -c <transcript_file>

# Full process: download, transcribe, and chat (URL from the clipboard if omitted)
python yt2post.py -f [<YouTube_URL>]

# Any of the above with the detailed log of each step
python yt2post.py -v -t <YouTube_URL>

# A playlist, without being asked what to do (see Playlists below)
python yt2post.py -t -p separate <playlist_URL>

# Check the installation; update yt-dlp (see Keeping it working above)
python yt2post.py --doctor
python yt2post.py --update
```

### Playlists

When the link contains a playlist (`...&list=...` or `/playlist?list=...`), the program reads
it and shows its title, number of videos and total duration, e.g.
`This link is part of the playlist Préhistoire by Musée de l'Homme: 64 videos, 53:48:49 of audio.`
Then it asks:

1. For a link to a video in a playlist: **this video only, or the whole playlist?**
2. For the whole playlist: **one file per video, or one file with all the transcripts?**
   (the default is one file per video with `-t`, one file with `-f`, whose chat reads them all)

Each video is then a numbered step (`[3/66] Video 2/64: ...`):

- one file per video: `01_<title>_transcript.txt`, `02_...`, numbered in the playlist's
  order; the directory path is copied to the clipboard;
- one file: `<playlist title>_playlist_transcript.txt`, each video under a
  `=== Video 2/64 ===` heading;
- files are written as each video is done: after a Ctrl+C, the videos already transcribed
  are kept;
- a video that cannot be downloaded (private, deleted) is skipped, and listed at the end;
- each audio file is deleted once transcribed (a long playlist can be gigabytes).

`-p video|separate|combined` answers these questions in advance (for scripts). Without a
terminal to answer, the defaults are taken. A long playlist takes time: 64 videos (54 h of
audio) is about 5 GB to download and over an hour of transcription on a GPU, and is far too
long for the chat model's context: chat about a few videos at a time.

### Model Selection

```bash
# Choose the Ollama model from the installed ones
python yt2post.py -m -c <transcript_file>
```

Without `-m`, the model is chosen automatically when there is no doubt: the model already
loaded in Ollama, or the only installed one. Otherwise, and always with `-m`, the installed
models are listed (▲ = already loaded) and you type a number; Enter takes the default (the
loaded model, else the most recently installed one).

Type `exit` during the chat to end the session.

### Transcription language

For a YouTube video, the transcription uses the language YouTube gives for the downloaded
audio track (e.g. `fr-FR`). Whisper's own detection only listens to the beginning: an
English word or music at the start of a French video made it transcribe the whole video
translated into English. For a local mp3, the language is detected on several pieces of the
audio.

### Timestamped JSON transcript (`-j`)

With `-j` / `--json`, each transcription is also saved as a timestamped JSON source, the
reference version of the transcript (see [docs/DATA_LINEAGE.md](docs/DATA_LINEAGE.md)):

```bash
python yt2post.py -t -j <YouTube_URL>
```

The end of the transcription then shows both files:

```
Transcript saved to:
  Dir:        /path/to/YouTube2Post/work/
  Text:       Video_title_transcript.txt
  With times: sources/youtube/Video_title_<video_id>/2026-11-14_large-v3-turbo_b7e557.json
```

`Text` is the readable transcript, used by the chat. `With times` is the same transcript cut
into passages, each with its start and end time, stored in:

```
work/sources/youtube/<Title>_<video_id>/<date>_<model>_<version>.json
```

for example `Le_SECRET_le_MIEUX_GARDE_de_nos_ELITES_9ePdrj096XY/2026-11-14_large-v3-turbo_b7e557.json`:
the folder is the video (its title without accents, then its YouTube id), each file one
transcription (its date, the Whisper model, then a short fingerprint of the text). If the
video is renamed on YouTube, its folder is kept, found again by the id.

It holds the video's id, title, channel, publication date, language, playlists (with the
video's position), the transcription model and settings, and every segment with its start
and end time. Transcribing the same video again with the same settings changes nothing;
another model or other settings give a new version next to the previous one. A local mp3 is
saved under `work/sources/files/`, identified by its content.

For a playlist, `-j` also keeps the state of every video in
`work/sources/youtube/playlists/<Playlist_title>_<playlist_id>.json`: `transcribed` (with
its JSON file), `failed` (with the error) or `pending` (not done yet, e.g. after a Ctrl+C).
It is written again after each video and kept from one run to the next, so it tells which
videos of the playlist are still missing.

With this record, a long playlist is done in several runs:

```bash
python yt2post.py -t -j -p separate -n 10 <playlist_URL>   # the next 10 videos not done yet
```

- a video already transcribed (its JSON file is there) is skipped; a video that failed is
  tried again;
- `-n N` stops after N videos; run the same command again for the next ones;
- `--redo` transcribes again the videos already done (e.g. after changing the model);
- with one file for all the transcripts (`-p combined`), the new videos are added to it;
- a video transcribed alone from a playlist link (`-p video`) is recorded as done too.

Other programs can use this file to work with the video's timing: quote a passage with
its time, link to that moment in the video (`&t=<seconds>`), make subtitles, search a
playlist by word and time, or check a quotation against what was actually said. For
example, [ArchivTrace](https://github.com/fdepierre/archivtrace) imports these files to
extract claims from the videos and find each citation back at its time in the video:

```bash
python import_sources.py --input ../YouTube2Post/work/sources/youtube --query "Néandertal"
python import_sources.py --input ../YouTube2Post/work/sources/youtube/playlists/Prehistoire_PL....json
```

What is planned next for the two programs is in ArchivTrace's
[roadmap](https://github.com/fdepierre/archivtrace/blob/main/docs/ROADMAP.md).

## Configuration

The `config.json` file sets where files go. It is in the program's directory when run from
a clone, and in `Documents/YouTube2Post` (created at the first run) when installed with
`uv` or `pip`; `YT2POST_HOME` chooses another folder, and `yt --doctor` shows the one in use:

```json
{
    "tmp_directory": "tmp",
    "work_directory": "work"
}
```

- `tmp_directory`: downloaded audio and metadata, emptied at each run. As a safety, the
  program refuses a directory whose emptying would delete other files: the work directory,
  the home directory, a drive root, or the program's directory.
- `work_directory`: the transcripts (`<video_title>_transcript.txt`, with the title reduced
  to letters, digits, `_` and `-`)

Relative paths are relative to the folder of `config.json`, wherever you start the program from.
Absolute paths (or `~/...`) can be used to put the files elsewhere.

### Ollama Model
- See [Model Selection](#model-selection) for how the model is chosen
- The program uses the Ollama server set by the standard `OLLAMA_HOST` environment
  variable, by default `http://localhost:11434` (in WSL, this also reaches Ollama installed
  on Windows)
- Installed models can be listed using `ollama list`, loaded ones using `ollama ps`
- With `-f`, the Whisper model is freed from GPU memory before the chat starts
- The whole transcript is sent to the model: the context size (`num_ctx`) is computed from
  the transcript length (16k tokens for a ~45 min video), and the program prints it
- The hidden "thinking" of reasoning models (qwen3.5, gemma4...) is turned off: it made
  answers about 5x slower without better summaries
- Choose a model that fits in your GPU memory with that context (`ollama ps` should show
  `100% GPU`). E.g. on a 6 GB GPU, `qwen3.5:4b` runs fully on the GPU with 16k tokens of
  context, while 9B and larger models spill to the CPU and answer several times slower

### Transcription Device (CPU / GPU)
Transcription runs on the CPU by default, which works on any computer. On the first run,
the program tests once whether Faster Whisper can use a CUDA GPU (in a separate process,
so a broken CUDA setup cannot crash it) and remembers the result in
`~/.cache/yt2post/device.json`. The test runs again automatically on another computer or
Python environment, or after the CUDA libraries below are installed. If the GPU later fails
to start, the program falls back to the CPU.

The Whisper model depends on the device: `large-v3-turbo` on GPU (much more accurate,
~30 s for 18 min of audio, ~4 GB of GPU memory, 1.6 GB one-time download) and `base` on
CPU (fast on any computer). If a GPU transcription fails (e.g. not enough GPU memory),
it is retried on the CPU with `base`.

To use an NVIDIA GPU, install the CUDA 12 libraries used by faster-whisper (~1 GB):

In PowerShell on Windows, or in a shell on Linux / WSL (the same `python` that runs yt2post):

```bash
python -m pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"
```

CTranslate2 (used by faster-whisper) is built for CUDA 12 and cuDNN 9: the `cu12` packages
work with recent NVIDIA drivers, and `==9.*` keeps a future cuDNN 10 from being installed.

Nothing else to set up (no PATH or `LD_LIBRARY_PATH`): the program loads them from where pip
installed them (Python's site-packages directories only, never the current directory). The
next run tests the GPU again automatically.

- Force a device: `YT2POST_DEVICE=cpu python yt2post.py ...` (or `cuda`)
- Re-run the test: delete `~/.cache/yt2post/device.json`

## Security and Privacy

- **Local processing:** the audio is transcribed on your computer, and the transcript is
  only sent to your Ollama server (local by default, see `OLLAMA_HOST`).
- **Network:** the program contacts YouTube (through `yt-dlp`, with TLS certificates checked)
  and, the first time, Hugging Face to download the Whisper model. YouTube's player script is
  run in Deno/Node to solve its challenges, as `yt-dlp` requires; the solver comes from the
  `yt-dlp-ejs` package installed by pip, nothing is downloaded from GitHub at run time.
- **Commands:** external tools (`clip.exe`, `xclip`, `nvidia-smi`, `powershell.exe`...) are
  run without a shell, with fixed arguments: a video title or URL cannot inject a command.
- **Files:** the transcript file name is made from the video title reduced to safe characters,
  so a title cannot write outside the work directory; the temporary directory is checked before
  being emptied (see [Configuration](#configuration)).
- **The chat model reads untrusted text:** a video's transcript or description could contain
  instructions aimed at the model (prompt injection). The model has no tools or access to your
  files, so this can only affect its answers: keep a critical eye on them.
- **Dependencies** are installed with minimum versions (`>=`), to get security fixes. Only
  `yt-dlp` is meant to be updated often (`--update`, see
  [Keeping it working](#keeping-it-working---update)); update the others from time to time
  with `pip install -U -r requirements.txt`, then run the tests.
- **Installation in one command:** `install.ps1` is fetched from this repository's `stable`
  branch and runs uv's official installer (`astral.sh`); piping a script into PowerShell
  trusts both, so read them first if in doubt, or type the commands of the Linux/macOS
  section yourself. Installed with uv, the transcription libraries keep the bounds of
  `pyproject.toml` (faster-whisper 1.2.x, CTranslate2 4.x): `yt --update` brings new
  versions of yt-dlp and of YouTube2Post, not untested major versions of the others.
- **Update check:** once a day at most, the program asks `pypi.org` for the latest `yt-dlp`
  version (no data about you or your videos is sent). `YT2POST_NO_UPDATE_CHECK=1` turns it off.

## Development

### Testing

```bash
# Run all tests (a few use the network, YouTube, the GPU or Ollama: the Ollama tests are
# skipped when it is not running)
pytest

# Only the end-to-end tests: yt2post.py run as a user does (-h, -t on an mp3 and on a
# YouTube video, -v, the input prompt, -c and -f with answers typed to the chat), each on
# a copy of the program in a temporary directory
pytest tests/test_cli.py

# Run tests with coverage report
pytest --cov=modules tests/

# Generate HTML coverage report
pytest --cov=modules --cov-report=html tests/
```

View the coverage report at `htmlcov/index.html`

The tests also run on GitHub (`.github/workflows/tests.yml`) on every push and every Monday,
on Linux and Windows with Python 3.11, 3.12 and 3.14, and 3.15 for information (it
waits for onnxruntime, used by faster-whisper): a new version of a dependency that
breaks the program shows up within a week. YouTube often blocks the servers of GitHub, so
the YouTube download is tested in a separate job that may fail without failing the others
(`YT2POST_SKIP_YOUTUBE=1` skips the YouTube tests anywhere).

### Security Checks

With `pip install pip-audit bandit ruff` and [gitleaks](https://github.com/gitleaks/gitleaks/releases):

```bash
pip-audit -r requirements.txt                              # known vulnerabilities in the dependencies
bandit -r yt2post.py modules                               # risky code patterns
ruff check --isolated --select F,E9,B yt2post.py modules tests   # errors and likely bugs
gitleaks git .                                             # secrets in the git history
```

bandit's remaining notes (B404, B603) are about `subprocess`: every command is run with a
fixed argument list and no shell.

### Project Structure

```
YouTube2Post/
├── modules/                    # Core functionality modules
│   ├── clipboard.py            # Read the YouTube URL from the clipboard
│   ├── config_manager.py       # Configuration handling
│   ├── device_selector.py      # CPU/GPU detection for transcription
│   ├── directory_manager.py    # File and directory management
│   ├── doctor.py               # --doctor: installation check
│   ├── js_runtime.py           # JavaScript runtimes for yt-dlp (Deno first)
│   ├── ollama_manager.py       # AI model interaction
│   ├── paths.py                # Where config.json, tmp/ and work/ go (clone or installed)
│   ├── progress.py             # Spinner and live progress line
│   ├── source_export.py        # Timestamped JSON source of each transcription
│   ├── sysinfo.py              # Hardware and load details (verbose mode)
│   ├── transcriber.py          # Audio transcription
│   ├── ui.py                   # Colours and numbered steps
│   ├── updates.py              # yt-dlp: daily check against PyPI, --update
│   ├── youtube_downloader.py   # YouTube video processing
│   └── youtube_urls.py         # What a YouTube link points to (video, playlist)
├── tests/                      # Test suite
├── config.json                 # Configuration file (clone)
├── install.ps1                 # Installation on Windows in one command (uv)
├── pyproject.toml              # The installable package: "yt" and "yt2post" commands
├── requirements.txt            # Python dependencies (clone)
└── yt2post.py                  # Main script
```

### Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

Ensure your code follows the project's style and passes all tests.

## License

This project is licensed under the Apache License 2.0 - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) for downloading YouTube content.
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and [Whisper](https://github.com/openai/whisper) for audio transcription.
- [Ollama](https://ollama.com/) for AI chatbot interactions.
