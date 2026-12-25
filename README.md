# YouTube2Post

Turn a YouTube video into text, on your computer, so you can give it to an AI.

You copy the link of a video, you type `yt` (no need to paste the link), and a few minutes
later the transcript is a text file, its path ready to paste. Give it to an AI (Claude,
ChatGPT...) to summarise the video, go further on a tutorial, check what was said, or keep up
with videos you have no time to watch. Playlists, mp3 files, timestamped JSON and a local chat
with Ollama are there too.

- **Private:** the audio is transcribed on your computer.
- **Fast:** with an NVIDIA graphics card, about one minute for half an hour of video.
- **Simple:** one command to install, one command to use, one to keep it working.

To work on the program itself (clone, tests, publishing), see
[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

## Install

### Main dependencies

* YouTube2Post is written in Python. The installation process will install
  [`uv`](https://docs.astral.sh/uv/), an extremely fast Python package and project
  manager, written in Rust.
* YouTube2Post transcribes audio using [Whisper](https://github.com/openai/whisper).

### Windows

In a **PowerShell terminal** (no administrator, no Python or git needed):

```powershell
irm https://raw.githubusercontent.com/fdepierre/YouTube2Post/stable/install.ps1 | iex
```

It installs, skipping what is already there:

1. [uv](https://docs.astral.sh/uv/), which installs Python programs and Python itself;
2. YouTube2Post with its own Python 3.14 (about 150 MB to download) and, if the computer
   has an NVIDIA card, its GPU library (NVIDIA's cuBLAS, about 630 MB more).

You can read [install.ps1](install.ps1) first: it is short.

To [chat about the transcripts](#chat-with-a-local-ai-optional) with Ollama too, use this
command instead (without Ollama, you do not need it):

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/fdepierre/YouTube2Post/stable/install.ps1))) -Chat
```

### Linux, macOS, WSL

In a terminal (no `sudo`, no Python or git needed):

```bash
curl -LsSf https://raw.githubusercontent.com/fdepierre/YouTube2Post/stable/install.sh | sh
```

It installs the same two things as on Windows, with the GPU library if the computer has an
NVIDIA card (Linux and WSL on x86-64). You can read [install.sh](install.sh) first. The
automatic tests cover Windows and Linux, not macOS.

To [chat about the transcripts](#chat-with-a-local-ai-optional) with Ollama too, use this
command instead (without Ollama, you do not need it):

```bash
curl -LsSf https://raw.githubusercontent.com/fdepierre/YouTube2Post/stable/install.sh | sh -s -- --chat
```

If Ubuntu or Debian answers *"Command 'yt' not found, but can be installed with: sudo apt
install python3-yt"*, do not install that package: it is another program. Run the command
above, then open a new terminal.

#### Or step by step

1. Install `uv`, then **open a new terminal** (the current one does not find `uv` yet):
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```
2. Install YouTube2Post:
   * With an NVIDIA card on Linux or WSL:
     ```bash
     uv tool install --python 3.14 "youtube2post[gpu] @ https://github.com/fdepierre/YouTube2Post/archive/refs/heads/stable.zip"
     ```
   * Otherwise:
     ```bash
     uv tool install --python 3.14 "youtube2post @ https://github.com/fdepierre/YouTube2Post/archive/refs/heads/stable.zip"
     ```
   * To [chat about the transcripts](#chat-with-a-local-ai-optional) too, add the chat extra:
     ```bash
     uv tool install --python 3.14 "youtube2post[chat] @ https://github.com/fdepierre/YouTube2Post/archive/refs/heads/stable.zip"
     ```
   * Extras can be combined: `youtube2post[gpu,chat]`.

### Check

Open a **new** terminal, then:

```
yt --doctor
```

Each line is ✓ (fine), ⚠ (works, could be better) or ✖ (something will not work), with the
command that fixes it.

## Use

### To transcribe a video: copy the link from YouTube, go to your terminal and type `yt`

1. **Copy the link from YouTube.** In the browser, on the page of the video: `Ctrl+L` then
   `Ctrl+C` (or the Share button > Copy, or right-click a thumbnail > *Copy link address*).
2. **Go to your terminal** (PowerShell on Windows), in any folder.
3. **Type `yt`** and press Enter. **No need to paste the link:** `yt` reads it from the
   clipboard by itself.

To give the link yourself, type it after `yt`: `yt https://youtu.be/...`. The link alone,
without `yt` in front, is not a command: PowerShell answers *"is not recognized as the name
of a cmdlet"*.

What you type is the first line; the rest is the answer of `yt`:

```
PS C:\Users\you> yt
Using YouTube URL from clipboard: https://youtu.be/...

[1/3] Loading the transcription model
  ✓ large-v3-turbo on CUDA (4s)

[2/3] Downloading the audio from YouTube https://youtu.be/...
  ✓ Video title, 7.1 MB (3s)

[3/3] Transcribing the audio
  Audio prepared in 0:07
  Transcribing 18:17 of audio (language: fr)...
  ✓ 18:17 of audio transcribed (fr) (26s)

Transcript saved to:
  Dir:  C:\Users\you\Documents\YouTube2Post\work\
  File: Video_title_transcript.txt
  ✓ Text file path copied to the clipboard
```

The transcripts are in the **YouTube2Post** folder of your **Documents** (of your home folder
if it has no Documents, as often in WSL), under `work`. The path of the new one is in the
clipboard: paste it, or attach the file, in your AI.

### Every command

| You want to | Type |
|---|---|
| Transcribe the video whose link you copied | `yt` |
| Transcribe a given video, or an mp3 file | `yt <link or file.mp3>` |
| Also save the time of every passage (JSON) | `yt -j <link>` |
| Transcribe a playlist, one file per video | `yt -p separate <playlist link>` |
| Chat about a transcript with a local AI (Ollama) | `yt -c <transcript.txt>` |
| Transcribe, then chat about it | `yt -f <link>` |
| See the details of each step | `yt -v <link>` |
| Check the installation | `yt --doctor` |
| Fix YouTube downloads that fail | `yt --update` |
| See every option | `yt --help` |

If the clipboard holds no YouTube link, `yt` asks for a link or an mp3 file. On a Linux
desktop, the clipboard needs `wl-clipboard` (Wayland), or `xclip` or `xsel` (X11), from your
package manager; Windows, WSL and macOS need nothing more.

### Playlists

When the link contains a playlist (`...&list=...`), `yt` shows its title, number of videos
and total duration, then asks: this video only, or the whole playlist? and for the whole
playlist: one file per video, or one file with all of them? `-p video`, `-p separate` or
`-p combined` answers in advance.

- One file per video: `01_<title>_transcript.txt`, `02_...`, in the playlist's order.
- Each video is saved as soon as it is done: after a `Ctrl+C`, the finished ones are kept.
- A video that cannot be downloaded (private, deleted) is skipped and listed at the end.
- A long playlist takes time: 64 videos (54 hours of audio) is about 5 GB to download and
  over an hour of transcription on a GPU.

With `-j`, a playlist can be done in several runs: `yt -j -p separate -n 10 <link>`
transcribes the next 10 videos not done yet; run it again for the next ones (`--redo` does
them again, e.g. with another model).

### Timestamped transcript (`-j`)

`yt -j <link>` also saves the transcript cut into passages, each with its start and end time,
with the video's title, channel, date and language, in
`work/sources/youtube/<Title>_<video id>/<date>_<model>_<version>.json` (`work/sources/files/`
for an mp3). Use it to quote a passage with its time, link to that moment of the video
(`&t=<seconds>`), make subtitles, or feed other programs: [ArchivTrace](https://github.com/fdepierre/archivtrace) uses these files
to find each claim of a video back at its time. The format is described in
[docs/DATA_LINEAGE.md](docs/DATA_LINEAGE.md).

### Chat with a local AI (optional)

Prerequisites:
1. Install YouTube2Post with the `[chat]` extra, which includes Python [Ollama](https://ollama.com):
   the second command of [Install](#install), also when YouTube2Post is already installed.
2. Install Ollama on your system ([download](https://ollama.com/download)).
3. Install an AI model e.g.: `ollama pull qwen3.5:4b`. Pick a model that fits in your
   graphics card's memory: on 6 GB, `qwen3.5:4b` runs fully on the GPU, larger ones
   will answer several times slower.

YouTube2Post allows you to chat on a transcript with a local AI model. The model is
chosen automatically (the one loaded, or the only one installed); with several installed and
none loaded, `yt` asks. `-m` always lets you choose.
* `yt -c <transcript.txt>` to chat on an existing transcript.
* `yt -f <link>` to transcribe a video, then start the chat.
* Type `exit` at the chat prompt to end it.

## Keep it working

YouTube changes often, and the tool that downloads its videos, yt-dlp, must follow: a new
version comes out about once a month.

- Once a day at most, `yt` checks whether a newer yt-dlp is out and says so in one line.
- If a download fails because of a YouTube change, `yt` offers to update at once.
- `yt --update` updates YouTube2Post to its published version and yt-dlp to its latest one;
  the transcription libraries stay within the tested versions. If YouTube still fails,
  `yt --update --pre` takes yt-dlp's development version.
  On Windows, from version 0.9.1 or 0.9.2, the first update can end with *"used by
  another process"*: YouTube2Post is updated all the same; run `yt --update` once more.
- `yt --doctor` shows what is installed and what to fix.

Installing again keeps the chat option if you have it. To remove it, uninstall YouTube2Post,
then install it without the option.

To remove YouTube2Post: `uv tool uninstall youtube2post`. Your transcripts stay, and so do the
Whisper models (up to 1.6 GB, in `.cache/huggingface` of your home folder, which other
programs may use too).

## Settings

`config.json`, in the YouTube2Post folder of your transcripts, created at the first run:

```json
{
    "tmp_directory": "tmp",
    "work_directory": "work"
}
```

- `work_directory`: where the transcripts go. Relative paths start from the folder of
  `config.json`; an absolute path (`D:/Transcripts`, `~/Notes`) puts them elsewhere.
- `tmp_directory`: the downloaded audio, emptied at each run. As a safety, `yt` refuses a
  folder whose emptying would delete other files (the work folder, your home, a drive root).

Environment variables:

| Variable | Effect |
|---|---|
| `YT2POST_HOME` | another folder than `Documents/YouTube2Post` |
| `YT2POST_DEVICE=cpu` or `cuda` | force the transcription device |
| `YT2POST_NO_UPDATE_CHECK=1` | never check for a newer yt-dlp |
| `OLLAMA_HOST` | the Ollama server for the chat (default `localhost:11434`; from WSL, it also reaches Ollama on Windows) |
| `NO_COLOR=1` | no colours |

**CPU or GPU.** The first time, `yt` tests whether it can use an NVIDIA graphics card and
remembers the answer. On the GPU it uses the `large-v3-turbo` model (very accurate, about 4 GB
of graphics memory, a 1.6 GB download the first time); on the CPU, the smaller `base` model.
If the GPU fails, the transcription is done again on the CPU.

**Language.** For a YouTube video, the language is the one YouTube gives for the audio track;
for an mp3, it is detected on several parts of the audio.

## Security and privacy

- **On your computer:** the audio is transcribed locally; with the chat, the transcript is only
  sent to your Ollama server.
- **Network:** YouTube (through yt-dlp, TLS certificates checked), Hugging Face the first time
  (the Whisper model), and `pypi.org` once a day at most for the yt-dlp version check (nothing
  about you or your videos is sent; `YT2POST_NO_UPDATE_CHECK=1` turns it off). YouTube's
  player script runs in Deno to solve its challenges, as yt-dlp requires; the solver comes
  with yt-dlp, nothing is downloaded from GitHub at run time.
- **Untrusted text:** a video's transcript can contain instructions aimed at an AI (prompt
  injection). The local chat model has no tools and no access to your files; with any AI,
  keep a critical eye on answers about a transcript.
- **The one-command install** trusts this repository's `stable` branch and uv's official
  installer (`astral.sh`): read them first if in doubt, or type their
  commands yourself. Updates bring new versions of yt-dlp and of YouTube2Post; the transcription
  libraries stay within the tested versions.
- **Files:** transcript names are made from the video title reduced to safe characters, and
  external commands run without a shell: a title or a link cannot write elsewhere or run a
  command.

## License

Apache License 2.0, see [LICENSE](LICENSE).

## Acknowledgments

[yt-dlp](https://github.com/yt-dlp/yt-dlp) for downloading from YouTube,
[faster-whisper](https://github.com/SYSTRAN/faster-whisper) and
[Whisper](https://github.com/openai/whisper) for the transcription,
[Ollama](https://ollama.com/) for the local chat,
[uv](https://docs.astral.sh/uv/) for the installation.
