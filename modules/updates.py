"""
yt-dlp updates
--------------
YouTube changes often, and an old yt-dlp then fails to download (as with
yt-dlp 2026.10.26 in November 2026: "n challenge solving failed"). yt-dlp's
stable versions come out about once a month, and its version is its date.

- At start-up, at most once a day: PyPI is asked for the latest yt-dlp (the
  answer is kept 24 h in tmp/). If it is newer, one yellow line says so.
  Without network nothing is shown and nothing waits more than a few seconds;
  the version's age is used instead (warning after MAX_AGE_DAYS).
- --update updates yt-dlp only (or the whole program when installed with
  `uv tool`), never anything without being asked: the other libraries
  (faster-whisper, CTranslate2, PyAV) change only after the tests.

Set YT2POST_NO_UPDATE_CHECK=1 to never contact PyPI at start-up.
"""

import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from importlib import metadata

from . import ui

PACKAGE = 'yt-dlp'
PYPI_URL = 'https://pypi.org/pypi/yt-dlp/json'
CHECK_EVERY = 24 * 3600  # seconds between two questions to PyPI
MAX_AGE_DAYS = 30        # stable versions come out about once a month
CACHE_FILE = 'yt-dlp-latest.json'
STABLE_URL = 'https://github.com/fdepierre/YouTube2Post/archive/refs/heads/stable.zip'
# The options of pyproject.toml, each with the package that shows it is installed
OPTION_PACKAGES = {'chat': 'ollama', 'gpu': 'nvidia-cublas-cu12'}

UPDATE_HINT = ('yt-dlp is probably out of date: run the program with --update '
               '(e.g. "yt --update"); if it is already the latest, with --update --pre')


def installed_version(package=PACKAGE):
    """The installed version of the package, without importing it, or None."""
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return None


def version_key(version):
    """'2026.11.23' -> (2026, 11, 23), for comparing versions."""
    parts = []
    for part in (version or '').split('.'):
        if not part.isdigit():
            break
        parts.append(int(part))
    return tuple(parts)


def version_date(version):
    """The release date in a yt-dlp version ('2026.11.23' -> 23 Nov 2026), or None."""
    match = re.match(r'(\d{4})\.(\d{1,2})\.(\d{1,2})', version or '')
    if not match:
        return None
    try:
        return datetime.date(*map(int, match.groups()))
    except ValueError:
        return None


def latest_version(cache_file=None, max_age=CHECK_EVERY, timeout=3, now=None):
    """
    The latest stable yt-dlp on PyPI, asked at most once per max_age seconds
    (the answer is kept in cache_file), or None if PyPI cannot be reached.
    """
    now = time.time() if now is None else now
    if cache_file:
        try:
            with open(cache_file, encoding='utf-8') as f:
                cached = json.load(f)
            if 0 <= now - cached['checked_at'] < max_age:
                return cached['latest']
        except (OSError, ValueError, KeyError, TypeError):
            pass
    try:
        with urllib.request.urlopen(PYPI_URL, timeout=timeout) as response:
            latest = json.load(response)['info']['version']
    except Exception:
        return None
    if cache_file:
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump({'checked_at': now, 'latest': latest}, f)
        except OSError:
            pass
    return latest


def outdated_message(installed, latest, today=None):
    """The warning to show, or None: a newer version on PyPI, else an old version."""
    if not installed:
        return None
    if latest:
        if version_key(latest) > version_key(installed):
            return (f"yt-dlp {latest} is out (you have {installed}): "
                    "run the program with --update (e.g. \"yt --update\")")
        return None
    released = version_date(installed)
    today = today or datetime.date.today()
    if released and (today - released).days > MAX_AGE_DAYS:
        return (f"yt-dlp {installed} is {(today - released).days} days old, and YouTube changes "
                "often: run the program with --update (e.g. \"yt --update\")")
    return None


def startup_check(tmp_dir):
    """At most once a day, warn if a newer yt-dlp is out (never blocks, never updates)."""
    if os.environ.get('YT2POST_NO_UPDATE_CHECK'):
        return
    latest = latest_version(os.path.join(tmp_dir, CACHE_FILE))
    message = outdated_message(installed_version(), latest)
    if message:
        ui.warn(message)


def install_mode(base_dir):
    """'uv-tool' (installed with `uv tool install`), 'clone' (a git clone) or 'pip'."""
    parts = os.path.normcase(sys.prefix).replace('\\', '/').split('/')
    if 'uv' in parts and 'tools' in parts:
        return 'uv-tool'
    if os.path.isdir(os.path.join(base_dir, '.git')):
        return 'clone'
    return 'pip'


def reinstall_command(*extras):
    """
    The command that installs the program again with uv, to repair it or to add
    options ('chat', 'gpu'): there is no pip in a uv tool environment. The options
    already installed are kept, as --force replaces the whole environment.
    """
    options = set(extras) | {option for option, package in OPTION_PACKAGES.items()
                             if installed_version(package)}
    name = 'youtube2post' + (f"[{','.join(sorted(options))}]" if options else '')
    return f'uv tool install --python 3.14 --force "{name} @ {STABLE_URL}"'


def update_command(mode, pre=False):
    """
    The command that updates yt-dlp, or None. Installed with uv, the whole
    program: its newest version (of the branch it was installed from) and
    yt-dlp's; there is no pip in a uv tool environment.
    """
    if mode == 'uv-tool':
        uv = shutil.which('uv')
        if not uv:
            return None
        # --reinstall-package: download the branch's archive again (install.ps1
        # installs from https://github.com/.../stable.zip, which uv would keep)
        return ([uv, 'tool', 'upgrade', 'youtube2post', '--reinstall-package', 'youtube2post']
                + (['--prerelease', 'allow'] if pre else []))
    return ([sys.executable, '-m', 'pip', 'install', '-U'] + (['--pre'] if pre else [])
            + ['yt-dlp[default]'])


def _version_now():
    """yt-dlp's version as installed on disk now (asked in a new process)."""
    try:
        result = subprocess.run(
            [sys.executable, '-c', 'import importlib.metadata as m; print(m.version("yt-dlp"))'],
            capture_output=True, text=True, timeout=30)
        return result.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def launchers(uv, package='youtube2post'):
    """
    The program's launchers written by uv (e.g. ~/.local/bin/yt.exe), the ones
    that exist: one per command of the package.
    """
    try:
        names = [ep.name for ep in metadata.distribution(package).entry_points
                 if ep.group == 'console_scripts']
        result = subprocess.run([uv, 'tool', 'dir', '--bin'], capture_output=True, text=True,
                                timeout=30)
        bin_dir = result.stdout.strip()
    except (metadata.PackageNotFoundError, OSError, subprocess.SubprocessError):
        return []
    if not bin_dir:
        return []
    suffix = '.exe' if os.name == 'nt' else ''
    paths = [os.path.join(bin_dir, name + suffix) for name in names]
    return [p for p in paths if os.path.isfile(p)]


OLD_SUFFIX = '.old'


def move_aside(paths):
    """
    Rename each launcher to <name>.<n>.old, and return the (moved, original)
    pairs. Windows: the running yt.exe cannot be overwritten, so uv could not
    write the new one ("used by another process", os error 32), but a running
    program can usually be renamed. A launcher that cannot be moved is left
    as it is (why: with -v); see launcher_only_failure for that case.
    """
    moved = []
    for path in paths:
        for n in range(100):
            aside = f"{path}.{n}{OLD_SUFFIX}"
            if not os.path.exists(aside):
                break
        try:
            os.replace(path, aside)
            moved.append((aside, path))
        except OSError as e:
            ui.detail(f"Launcher not moved aside ({path}): {e}")
    return moved


def launcher_only_failure(output):
    """
    True if uv's output says that it updated the program and only failed to
    copy a launcher in use (Windows, os error 32). The launcher kept starts the
    tool's Python with the same command, so it runs the new version: the update
    is done. Seen on GitHub, Windows, 0.9.2 to 0.9.3, with the launcher not
    renamed: "Failed to install entrypoint ... used by another process".
    """
    return ('Failed to install entrypoint' in output and 'os error 32' in output
            and 'Updated youtube2post' in output)


def _call(command):
    """Run command, showing its output as it comes; return (exit code, its stderr)."""
    process = subprocess.Popen(command, stderr=subprocess.PIPE, text=True,
                               encoding='utf-8', errors='replace')
    lines = []
    for line in process.stderr:
        sys.stderr.write(line)
        lines.append(line)
    return process.wait(), ''.join(lines)


def restore(moved):
    """Put back the launchers that uv did not write again (after a failure)."""
    for aside, path in moved:
        if not os.path.exists(path):
            try:
                os.replace(aside, path)
            except OSError:
                pass


def remove_old(paths):
    """Delete the launchers moved aside by earlier updates (those no longer running)."""
    for path in paths:
        directory, name = os.path.split(path)
        try:
            entries = os.listdir(directory)
        except OSError:
            continue
        for entry in entries:
            if entry.startswith(name + '.') and entry.endswith(OLD_SUFFIX):
                try:
                    os.remove(os.path.join(directory, entry))
                except OSError:
                    pass  # still running: deleted at the next update


def update(base_dir, pre=False):
    """Update yt-dlp in the Python running the program; return the exit code."""
    mode = install_mode(base_dir)
    before = installed_version()
    command = update_command(mode, pre)
    if command is None:
        ui.error("✖ The uv command is not found: open a new terminal and run "
                 "\"uv tool upgrade youtube2post\" (see the README to install uv).")
        return 1
    print(f"Updating yt-dlp{' (development version)' if pre else ''} "
          f"(installed: {before or 'none'})")
    ui.detail('Running: ' + ' '.join(command))
    moved = []
    if mode == 'uv-tool' and os.name == 'nt':
        paths = launchers(command[0])
        remove_old(paths)
        moved = move_aside(paths)
    code, output = _call(command)
    restore(moved)
    if code and mode == 'uv-tool' and os.name == 'nt' and launcher_only_failure(output):
        ui.note("Windows kept the running yt launcher, which starts the new version: "
                "nothing more to do.")
        code = 0
    if code:
        ui.error(f"✖ The update failed (exit code {code}).")
        return code
    after = _version_now()
    if after and after != before:
        ui.success(f"✓ yt-dlp updated: {before or 'none'} → {after}")
    else:
        ui.success(f"✓ yt-dlp {after or before} is already the latest"
                   + ("" if pre else " stable version; if YouTube still fails, try --update --pre"))
    if mode == 'uv-tool':
        ui.note("YouTube2Post itself was updated too, if a new version was out.")
    elif mode == 'clone':
        ui.note(f"YouTube2Post itself is a git clone: run \"git pull\" in {base_dir} "
                "for its new versions")
    return 0
