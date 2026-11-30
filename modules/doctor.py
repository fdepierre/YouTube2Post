"""
--doctor: check the installation
--------------------------------
Each check prints ✓ (fine), ⚠ (works, but should be fixed) or ✖ (a feature
will not work), with the command that fixes it. Nothing is changed. The
heavy libraries are imported one by one, so a broken one does not hide the
others. Exit code 1 if a required part is missing.
"""

import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request
from importlib import metadata

from . import ui, updates
from .clipboard import environment
from .js_runtime import detect_js_runtimes

def _python_command():
    """The Python running the program, as typed in a terminal (PowerShell needs & before
    a quoted path)."""
    exe = sys.executable
    if ' ' not in exe:
        return exe
    return f'& "{exe}"' if os.name == 'nt' else f'"{exe}"'


PIP = f'{_python_command()} -m pip install -U'


class _Report:
    def __init__(self):
        self.problems = 0

    def ok(self, text):
        print(f"  {ui.style('✓', 'green')} {text}")

    def warn(self, text, fix=None):
        print(f"  {ui.style('⚠', 'yellow')} {ui.style(text, 'yellow')}")
        if fix:
            print(f"      → {fix}")

    def fail(self, text, fix=None):
        self.problems += 1
        print(f"  {ui.style('✖', 'red')} {ui.style(text, 'red')}")
        if fix:
            print(f"      → {fix}")

    @staticmethod
    def section(title):
        print(f"\n{ui.style(title, 'bold')}")


def _version(package):
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return None


def _run_version(path):
    """First line of '<program> --version', or ''."""
    try:
        result = subprocess.run([path, '--version'], capture_output=True, text=True, timeout=15)
        return (result.stdout or result.stderr).strip().splitlines()[0]
    except (OSError, subprocess.SubprocessError, IndexError):
        return ''


def _ffmpeg_fix():
    if os.name == 'nt':
        return 'winget install --id Gyan.FFmpeg.Essentials -e   (then reopen the terminal)'
    if sys.platform == 'darwin':
        return 'brew install ffmpeg'
    return 'sudo apt install ffmpeg   (or your distribution\'s package)'


def check_python(r):
    r.section("Python")
    version = platform.python_version()
    text = f"Python {version} ({sys.executable})"
    if sys.version_info < (3, 11):
        r.fail(text + ": 3.11 or newer is needed (yt-dlp requires it since its 2026.10.26 version)")
    else:
        r.ok(text)


def check_youtube(r, base_dir):
    r.section("YouTube download")
    installed = _version('yt-dlp')
    if not installed:
        r.fail("yt-dlp is not installed", f'{PIP} "yt-dlp[default]"')
    else:
        latest = updates.latest_version(timeout=5)  # always asked: the user wants to know
        message = updates.outdated_message(installed, latest)
        known = f", latest on PyPI: {latest}" if latest else ", PyPI not reachable"
        if message:
            r.warn(f"yt-dlp {installed}{known}", "run the program with --update")
        else:
            r.ok(f"yt-dlp {installed}{known}")
        ejs = _version('yt-dlp-ejs')
        if ejs:
            r.ok(f"yt-dlp-ejs {ejs} (YouTube challenge solver)")
        else:
            r.fail("yt-dlp-ejs is missing: YouTube's challenges cannot be solved",
                   f'{PIP} "yt-dlp[default]"')
        try:
            import yt_dlp  # noqa: F401
        except Exception as e:
            r.fail(f"yt-dlp does not load: {e}", f'{PIP} "yt-dlp[default]"')

    runtimes = detect_js_runtimes()
    if not runtimes:
        r.fail("No JavaScript runtime: YouTube downloads will often fail",
               f"{PIP} deno   (or install Deno: https://deno.com)")
    else:
        for name, config in runtimes.items():
            r.ok(f"{name} {_run_version(config['path'])} ({config['path']})")
        if 'deno' not in runtimes:
            r.warn("Deno not found: yt-dlp is tested with Deno first, other runtimes may fail",
                   f"{PIP} deno")

    ffmpeg = shutil.which('ffmpeg')
    if ffmpeg:
        r.ok(f"{_run_version(ffmpeg).split(' Copyright')[0]} ({ffmpeg})")
    else:
        r.fail("FFmpeg is not on PATH: YouTube downloads will not start", _ffmpeg_fix())

    mode = updates.install_mode(base_dir)
    r.ok({'uv-tool': "Installed with uv: --update updates the program and yt-dlp",
          'clone': "Git clone: --update updates yt-dlp; \"git pull\" updates the program",
          'pip': "--update updates yt-dlp with pip"}[mode])


def check_transcription(r):
    r.section("Transcription")
    from .device_selector import (CUDA_LIBRARY_PACKAGES, _fingerprint, _read_cache,
                                  add_cuda_library_dirs)
    for package in ('faster-whisper', 'ctranslate2', 'av'):
        version = _version(package)
        if version:
            r.ok(f"{package} {version}")
        else:
            r.fail(f"{package} is not installed", f"{PIP} -r requirements.txt")
    try:
        add_cuda_library_dirs()
        import ctranslate2
        gpus = ctranslate2.get_cuda_device_count()
    except Exception as e:
        r.fail(f"CTranslate2 does not load: {e}", f"{PIP} -r requirements.txt")
        return
    cuda = {p: _version(p) for p in CUDA_LIBRARY_PACKAGES}
    if gpus:
        missing = [p for p, v in cuda.items() if not v]
        if missing:
            r.warn(f"{gpus} NVIDIA GPU(s), but {', '.join(missing)} missing: transcription "
                   "on the CPU (slower)",
                   f'{PIP} nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"')
        else:
            r.ok(f"{gpus} NVIDIA GPU(s), CUDA libraries "
                 + ", ".join(f"{p} {v}" for p, v in cuda.items()))
    else:
        r.ok("No NVIDIA GPU seen: transcription on the CPU")
    cached = _read_cache()
    if cached and cached.get('device') and all(
            cached.get(k) == v for k, v in _fingerprint().items()):
        r.ok(f"Device chosen for this Python: {cached['device'].upper()} "
             "(YT2POST_DEVICE=cpu or cuda to force it)")
    else:
        # The GPU test result is kept for one Python environment: another one tests again
        r.ok("GPU not tested yet with this Python: tested at the first transcription")


def _ollama_url():
    host = os.environ.get('OLLAMA_HOST', '').strip() or 'localhost:11434'
    if '://' not in host:
        host = 'http://' + host
    if host.count(':') < 2:  # no port
        host += ':11434'
    return host.replace('0.0.0.0', 'localhost')  # nosec B104 (a listen address, not a target)


def check_ollama(r):
    r.section("Chat with Ollama (optional: -c and -f)")
    version = _version('ollama')
    if not version:
        r.warn("The ollama Python package is not installed", f"{PIP} ollama")
    else:
        r.ok(f"ollama (Python) {version}")
    url = _ollama_url()
    try:
        with urllib.request.urlopen(url + '/api/version', timeout=3) as response:  # nosec B310
            server = json.load(response).get('version', '?')
        with urllib.request.urlopen(url + '/api/tags', timeout=3) as response:  # nosec B310
            models = [m.get('name') for m in json.load(response).get('models', [])]
    except Exception:
        r.warn(f"No Ollama server at {url}",
               "install Ollama (https://ollama.com/download); on WSL, Ollama for Windows "
               "is reached through localhost")
        return
    r.ok(f"Ollama server {server} at {url}")
    if models:
        r.ok(f"{len(models)} model(s): {', '.join(models[:5])}" + (" ..." if len(models) > 5 else ""))
    else:
        r.warn("Ollama has no model", "ollama pull qwen3.5:4b")


def check_folders(r, base_dir, data_dir):
    r.section("Folders")
    r.ok(f"Program: {base_dir}")
    r.ok(f"Transcripts and settings: {data_dir or base_dir} (config.json, work/)")


def run(base_dir, data_dir=None):
    """Check everything; return 0 if every required part is there, else 1."""
    print(ui.style("YouTube2Post installation check", 'bold')
          + f" ({platform.system()}{', WSL' if environment() == 'wsl' else ''})")
    r = _Report()
    check_python(r)
    check_folders(r, base_dir, data_dir)
    check_youtube(r, base_dir)
    try:
        check_transcription(r)
    except Exception as e:  # never let one check hide the others
        r.fail(f"Transcription check failed: {e}")
    check_ollama(r)
    print()
    if r.problems:
        ui.error(f"✖ {r.problems} problem(s): see the → lines above.")
        return 1
    ui.success("✓ Ready to transcribe.")
    return 0
