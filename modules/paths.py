"""
Where the program keeps its files
---------------------------------
config.json, tmp/ and work/ live in the data folder:

- run from a git clone (or a copy with its config.json next to yt2post.py):
  the program's own folder, as always;
- installed as a package (e.g. "uv tool install"), where the program's folder
  is hidden inside a Python environment: a "YouTube2Post" folder in the
  user's Documents (on Windows, the real Documents folder, even when moved
  to OneDrive), created at the first run with a default config.json;
- YT2POST_HOME, if set, wins over both.
"""

import json
import os
import shutil
import subprocess
import sys

PROGRAM_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_FOLDER_NAME = 'YouTube2Post'
DEFAULT_CONFIG = {'tmp_directory': 'tmp', 'work_directory': 'work'}


def runs_from_clone(program_dir=PROGRAM_DIR):
    """True when the program runs from its own folder (config.json next to it)."""
    return os.path.isfile(os.path.join(program_dir, 'config.json'))


def _windows_documents():
    """The Documents known folder (follows a move to OneDrive), or None."""
    try:
        import ctypes
        import uuid
        from ctypes import wintypes

        class GUID(ctypes.Structure):
            _fields_ = [('Data1', wintypes.DWORD), ('Data2', wintypes.WORD),
                        ('Data3', wintypes.WORD), ('Data4', ctypes.c_ubyte * 8)]

        folder_id = GUID.from_buffer_copy(uuid.UUID('FDD39AD0-238F-46AF-ADB4-6C85480369C7').bytes_le)
        path = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(folder_id), 0, None,
                                                      ctypes.byref(path)) != 0:
            return None
        try:
            return path.value
        finally:
            ctypes.windll.ole32.CoTaskMemFree(path)
    except Exception:
        return None


def _xdg_documents():
    """The XDG Documents folder on Linux (localised, e.g. ~/Documents), or None."""
    tool = shutil.which('xdg-user-dir')
    if not tool:
        return None
    try:
        path = subprocess.run([tool, 'DOCUMENTS'], capture_output=True, text=True,
                              timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    # xdg-user-dir answers the home folder when no Documents folder is set
    if path and os.path.isdir(path) and os.path.realpath(path) != os.path.realpath(
            os.path.expanduser('~')):
        return path
    return None


def documents_dir():
    """The user's Documents folder, or the home folder if there is none."""
    path = _windows_documents() if sys.platform == 'win32' else _xdg_documents()
    if path and os.path.isdir(path):
        return path
    documents = os.path.expanduser(os.path.join('~', 'Documents'))
    return documents if os.path.isdir(documents) else os.path.expanduser('~')


def data_dir(program_dir=PROGRAM_DIR):
    """The folder of config.json, tmp/ and work/ (see the module's docstring)."""
    home = os.environ.get('YT2POST_HOME', '').strip()
    if home:
        return os.path.abspath(os.path.expanduser(home))
    if runs_from_clone(program_dir):
        return program_dir
    return os.path.join(documents_dir(), DATA_FOLDER_NAME)


def config_file(data_directory):
    """config.json of the data folder, created with the defaults if missing."""
    path = os.path.join(data_directory, 'config.json')
    if not os.path.isfile(path):
        os.makedirs(data_directory, exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(DEFAULT_CONFIG, f, indent=4)
            f.write('\n')
    return path
