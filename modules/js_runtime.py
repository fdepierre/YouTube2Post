"""
JavaScript runtimes for yt-dlp
------------------------------
yt-dlp runs YouTube's player script in a JavaScript runtime to solve its
challenges (https://github.com/yt-dlp/yt-dlp/wiki/EJS). Deno is the one yt-dlp
recommends and enables by default; the program also enables the others it
finds. Without yt-dlp, so --doctor can show them even when yt-dlp is broken.
"""

import os
import shutil

# JS runtimes supported by yt-dlp, in priority order: (yt-dlp name, executable)
JS_RUNTIME_CANDIDATES = (
    ('deno', 'deno'),
    ('node', 'node'),
    ('quickjs', 'qjs'),
    ('bun', 'bun'),
)


def python_deno():
    """The Deno executable of the 'deno' package from PyPI (installed with the
    program), or None. The Deno on PATH, if any, is preferred."""
    try:
        import deno
        path = deno.find_deno_bin()
    except Exception:
        return None
    return path if path and os.path.isfile(path) else None


def detect_js_runtimes():
    """yt-dlp js_runtimes, in priority order: {'deno': {'path': ...}, ...}."""
    runtimes = {}
    for name, executable in JS_RUNTIME_CANDIDATES:
        path = shutil.which(executable)
        if not path and name == 'deno':
            path = python_deno()
        if path:
            runtimes[name] = {'path': path}
    return runtimes
