"""Where the files go: the program's folder for a clone, Documents/YouTube2Post when installed."""

import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

from modules import paths


class TestDataDir(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.program = os.path.join(self._dir.name, 'program')
        self.documents = os.path.join(self._dir.name, 'Documents')
        os.makedirs(self.program)
        os.makedirs(self.documents)
        self.env = patch.dict(os.environ, {'YT2POST_HOME': ''})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self._dir.cleanup()

    def test_clone_keeps_its_own_folder(self):
        open(os.path.join(self.program, 'config.json'), 'w').close()
        self.assertEqual(paths.data_dir(self.program), self.program)

    def test_installed_program_uses_documents(self):
        # Installed: no config.json next to the program (it is in site-packages)
        with patch.object(paths, 'documents_dir', return_value=self.documents):
            self.assertEqual(paths.data_dir(self.program),
                             os.path.join(self.documents, 'YouTube2Post'))

    def test_yt2post_home_wins(self):
        open(os.path.join(self.program, 'config.json'), 'w').close()
        with patch.dict(os.environ, {'YT2POST_HOME': os.path.join(self._dir.name, 'mine')}):
            self.assertEqual(paths.data_dir(self.program), os.path.join(self._dir.name, 'mine'))

    def test_config_created_with_the_defaults_and_then_kept(self):
        folder = os.path.join(self.documents, 'YouTube2Post')
        config = paths.config_file(folder)
        with open(config, encoding='utf-8') as f:
            self.assertEqual(json.load(f), paths.DEFAULT_CONFIG)
        with open(config, 'w', encoding='utf-8') as f:
            json.dump({'tmp_directory': 'tmp', 'work_directory': 'D:/Transcripts'}, f)
        paths.config_file(folder)  # never overwritten
        with open(config, encoding='utf-8') as f:
            self.assertEqual(json.load(f)['work_directory'], 'D:/Transcripts')

    def test_documents_dir_exists(self):
        self.assertTrue(os.path.isdir(paths.documents_dir()))

    @unittest.skipUnless(sys.platform == 'win32', 'Windows known folders')
    def test_windows_documents_known_folder(self):
        self.assertTrue(os.path.isdir(paths._windows_documents()))


if __name__ == '__main__':
    unittest.main()
