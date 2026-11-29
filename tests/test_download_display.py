import os
import unittest
from unittest.mock import patch

from modules import js_runtime
from modules import youtube_downloader as yd


class TestDownloadDisplay(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {'NO_COLOR': '1'})
        self.env.start()
        self.d = yd._DownloadDisplay()

    def tearDown(self):
        self.env.stop()

    def test_before_download(self):
        self.assertEqual(self.d._text(4.2), 'Contacting YouTube... 4s')

    def test_progress_line(self):
        self.d.hook({'status': 'downloading', 'downloaded_bytes': 3 * 2**20,
                     'total_bytes': 12 * 2**20, 'speed': 450 * 1024, 'eta': 20})
        self.assertEqual(self.d._text(5), ' 25%  3.0 MB / 12.0 MB  450 KB/s  remaining ~20s')

    def test_estimated_total_and_finish(self):
        self.d.hook({'status': 'downloading', 'downloaded_bytes': 500 * 1024,
                     'total_bytes_estimate': 2**20})
        self.assertEqual(self.d._text(1), ' 49%  500 KB / 1.0 MB')
        self.d.hook({'status': 'finished'})
        self.assertEqual(self.d._text(1), 'Finishing...')

    def test_only_network_problems_and_warnings_are_shown(self):
        with patch.object(self.d.spinner, 'message') as message:
            self.d.debug('[youtube] abc: Downloading webpage')
            self.d.debug('[download] Got error: Network is unreachable. Retrying (1/3)...')
            self.d.warning('Some warning')
            self.d.error('ERROR: reported by the caller')
        self.assertEqual([c.args[0] for c in message.call_args_list],
                         ['[download] Got error: Network is unreachable. Retrying (1/3)...',
                          'Some warning'])


    def test_challenge_failure_in_one_line(self):
        # WSL, 2026-11-29, yt-dlp 2026.10.26: node's error and stack, then a summary
        with patch.object(self.d.spinner, 'message') as message:
            self.d.warning('[youtube] [jsc] Error solving n challenge request using "node" provider: '
                           'Error running node process (returncode: 1): <anonymous_script>:4345\n'
                           '    a.addOnDisposeCallback(g.sb(g.zk, b));\nTypeError: ...')
            self.d.warning('[youtube] ryugNTVZAVw: n challenge solving failed: Some formats may be '
                           'missing. Ensure you have a supported JavaScript runtime')
        self.assertTrue(self.d.challenge_failed)
        self.assertEqual([c.args[0] for c in message.call_args_list],
                         ["YouTube's JavaScript challenge could not be solved "
                          "(some audio formats may be missing)"])

    def test_challenge_failure_in_full_when_verbose(self):
        d = yd._DownloadDisplay(verbose=True)
        with patch.object(d.spinner, 'message') as message:
            d.warning('[youtube] abc: n challenge solving failed: Some formats may be missing')
        self.assertTrue(d.challenge_failed)
        self.assertIn('n challenge solving failed', message.call_args.args[0])


class TestJavaScriptRuntimes(unittest.TestCase):
    def test_deno_from_the_python_package_when_not_on_path(self):
        with patch.object(js_runtime.shutil, 'which', return_value=None), \
             patch.object(js_runtime, 'python_deno', return_value='/env/bin/deno'):
            self.assertEqual(js_runtime.detect_js_runtimes(), {'deno': {'path': '/env/bin/deno'}})

    def test_deno_on_path_comes_first(self):
        with patch.object(js_runtime.shutil, 'which', side_effect=lambda exe: '/usr/bin/' + exe
                          if exe in ('deno', 'node') else None), \
             patch.object(js_runtime, 'python_deno') as python_deno:
            runtimes = js_runtime.detect_js_runtimes()
        self.assertEqual(list(runtimes), ['deno', 'node'])
        self.assertEqual(runtimes['deno']['path'], '/usr/bin/deno')
        python_deno.assert_not_called()


if __name__ == '__main__':
    unittest.main()
