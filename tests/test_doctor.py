"""--doctor: every check runs and says how to fix what is missing, whatever is installed."""

import io
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from modules import doctor


class TestDoctor(unittest.TestCase):
    def run_doctor(self, versions=None):
        real = doctor._version
        out = io.StringIO()
        with patch.dict(os.environ, {'NO_COLOR': '1'}), \
             patch.object(doctor.updates, 'latest_version', return_value=None), \
             patch('urllib.request.urlopen', side_effect=OSError('offline')), \
             patch.object(doctor, '_version',
                          side_effect=lambda p: (versions or {}).get(p, real(p))), \
             redirect_stdout(out):
            code = doctor.run(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        return code, out.getvalue()

    def test_every_section_is_shown(self):
        code, out = self.run_doctor()
        for title in ('Python', 'YouTube download', 'Transcription', 'Chat with Ollama'):
            self.assertIn(title, out)
        self.assertIn(code, (0, 1))

    def test_missing_yt_dlp_is_a_problem_with_its_fix(self):
        code, out = self.run_doctor({'yt-dlp': None})
        self.assertEqual(code, 1)
        self.assertIn('✖ yt-dlp is not installed', out)
        self.assertIn('pip install -U "yt-dlp[default]"', out)

    def test_old_yt_dlp_is_a_warning(self):
        _, out = self.run_doctor({'yt-dlp': '2026.10.26'})
        self.assertIn('⚠ yt-dlp 2026.10.26, PyPI not reachable', out)
        self.assertIn('--update', out)

    def test_ollama_is_optional(self):
        _, out = self.run_doctor()
        self.assertIn('⚠ No Ollama server at http://localhost:11434', out)
        self.assertNotIn('✖ No Ollama', out)


class TestOllamaUrl(unittest.TestCase):
    def test_default_and_ollama_host(self):
        with patch.dict(os.environ, {'OLLAMA_HOST': ''}):
            self.assertEqual(doctor._ollama_url(), 'http://localhost:11434')
        with patch.dict(os.environ, {'OLLAMA_HOST': '0.0.0.0'}):
            self.assertEqual(doctor._ollama_url(), 'http://localhost:11434')
        with patch.dict(os.environ, {'OLLAMA_HOST': 'http://192.168.1.10:11434'}):
            self.assertEqual(doctor._ollama_url(), 'http://192.168.1.10:11434')


if __name__ == '__main__':
    unittest.main()
