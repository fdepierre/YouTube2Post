"""
YouTube URLs: what a link points to (a video, a playlist), without yt-dlp, so
the program can read its arguments before the heavy modules are loaded.
"""

from urllib.parse import parse_qs, urlparse


def playlist_id(url):
    """The playlist in a YouTube URL ('list=...'), or None."""
    try:
        values = parse_qs(urlparse(url).query).get('list')
    except ValueError:
        return None
    return values[0] if values else None


def has_video(url):
    """True if the URL points to one video (watch?v=, youtu.be/, shorts/, live/)."""
    parsed = urlparse(url)
    if parsed.hostname and parsed.hostname.endswith('youtu.be'):
        return len(parsed.path.strip('/')) > 0
    return 'v' in parse_qs(parsed.query) or parsed.path.startswith(('/shorts/', '/live/'))
