"""yt-dlp updates: the daily check against PyPI, its fallback on the version's age, --update."""

import datetime
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from modules import updates


class TestVersions(unittest.TestCase):
    def test_version_date(self):
        self.assertEqual(updates.version_date('2026.11.23'), datetime.date(2026, 11, 23))
        self.assertEqual(updates.version_date('2026.7.20.234742.dev0'), datetime.date(2026, 7, 20))
        self.assertIsNone(updates.version_date('1.2.3'))
        self.assertIsNone(updates.version_date(None))

    def test_version_key_compares_dates(self):
        self.assertGreater(updates.version_key('2026.11.23'), updates.version_key('2026.10.26'))
        self.assertGreater(updates.version_key('2026.11.23.1'), updates.version_key('2026.11.23'))


class TestOutdatedMessage(unittest.TestCase):
    TODAY = datetime.date(2026, 11, 29)

    def test_newer_version_on_pypi(self):
        message = updates.outdated_message('2026.10.26', '2026.11.23', self.TODAY)
        self.assertIn('yt-dlp 2026.11.23 is out (you have 2026.10.26)', message)
        self.assertIn('--update', message)

    def test_up_to_date(self):
        self.assertIsNone(updates.outdated_message('2026.11.23', '2026.11.23', self.TODAY))

    def test_development_version_newer_than_stable(self):
        self.assertIsNone(updates.outdated_message('2026.11.25.1234', '2026.11.23', self.TODAY))

    def test_offline_young_version(self):
        self.assertIsNone(updates.outdated_message('2026.11.23', None, self.TODAY))

    def test_offline_old_version(self):
        # The version of the November 2026 failure: 34 days old
        message = updates.outdated_message('2026.10.26', None, self.TODAY)
        self.assertIn('34 days old', message)

    def test_not_installed(self):
        self.assertIsNone(updates.outdated_message(None, '2026.11.23', self.TODAY))


class _Response:
    def __init__(self, version):
        self.body = json.dumps({'info': {'version': version}}).encode()

    def read(self, *args):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class TestLatestVersion(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.cache = os.path.join(self._dir.name, updates.CACHE_FILE)

    def tearDown(self):
        self._dir.cleanup()

    def test_asks_pypi_once_a_day(self):
        with patch('urllib.request.urlopen', return_value=_Response('2026.11.23')) as get:
            self.assertEqual(updates.latest_version(self.cache, now=1000.0), '2026.11.23')
            self.assertEqual(updates.latest_version(self.cache, now=1000.0 + 3600), '2026.11.23')
            self.assertEqual(get.call_count, 1)  # the second answer came from the cache
            updates.latest_version(self.cache, now=1000.0 + updates.CHECK_EVERY + 1)
            self.assertEqual(get.call_count, 2)  # a day later: asked again

    def test_offline(self):
        with patch('urllib.request.urlopen', side_effect=OSError('no network')):
            self.assertIsNone(updates.latest_version(self.cache))
        self.assertFalse(os.path.exists(self.cache))  # offline is not remembered

    def test_damaged_cache(self):
        with open(self.cache, 'w') as f:
            f.write('not json')
        with patch('urllib.request.urlopen', return_value=_Response('2026.11.23')):
            self.assertEqual(updates.latest_version(self.cache), '2026.11.23')

    def test_startup_check_can_be_turned_off(self):
        with patch.dict(os.environ, {'YT2POST_NO_UPDATE_CHECK': '1'}), \
             patch('urllib.request.urlopen') as get:
            updates.startup_check(self._dir.name)
        get.assert_not_called()

    def test_startup_check_warns(self):
        with patch.dict(os.environ, {'YT2POST_NO_UPDATE_CHECK': ''}), \
             patch('urllib.request.urlopen', return_value=_Response('2099.1.1')), \
             patch.object(updates, 'installed_version', return_value='2026.10.26'), \
             patch.object(updates.ui, 'warn') as warn:
            updates.startup_check(self._dir.name)
        self.assertIn('yt-dlp 2099.1.1 is out', warn.call_args.args[0])


class TestUpdateCommand(unittest.TestCase):
    def test_pip_in_the_running_python(self):
        command = updates.update_command('clone')
        self.assertEqual(command[:5], [sys.executable, '-m', 'pip', 'install', '-U'])
        self.assertEqual(command[-1], 'yt-dlp[default]')
        self.assertIn('--pre', updates.update_command('pip', pre=True))

    def test_uv_tool_upgrades_the_whole_program(self):
        with patch('shutil.which', return_value='/usr/bin/uv'):
            self.assertEqual(updates.update_command('uv-tool'),
                             ['/usr/bin/uv', 'tool', 'upgrade', 'youtube2post',
                              '--reinstall-package', 'youtube2post'])
        with patch('shutil.which', return_value=None):  # never pip: a uv environment has none
            self.assertIsNone(updates.update_command('uv-tool'))

    def test_install_mode(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.object(updates.sys, 'prefix', '/home/f/.local/share/uv/tools/youtube2post'):
                self.assertEqual(updates.install_mode(d), 'uv-tool')
            with patch.object(updates.sys, 'prefix', '/home/f/.conda/envs/p3.12'):
                self.assertEqual(updates.install_mode(d), 'pip')
                os.mkdir(os.path.join(d, '.git'))
                self.assertEqual(updates.install_mode(d), 'clone')

    def test_update_reports_the_new_version(self):
        with tempfile.TemporaryDirectory() as d, \
             patch.object(updates, 'installed_version', return_value='2026.10.26'), \
             patch.object(updates, '_version_now', return_value='2026.11.23'), \
             patch.object(updates, '_call', return_value=(0, '')) as call, \
             patch('builtins.print'), patch.object(updates.ui, 'success') as success:
            self.assertEqual(updates.update(d), 0)
        call.assert_called_once()
        self.assertIn('2026.10.26 → 2026.11.23', success.call_args.args[0])

    def test_failed_update(self):
        with tempfile.TemporaryDirectory() as d, \
             patch.object(updates, '_call', return_value=(1, 'error')), patch('builtins.print'), \
             patch.object(updates.ui, 'error') as error:
            self.assertEqual(updates.update(d), 1)
        error.assert_called_once()


class TestRunningLauncher(unittest.TestCase):
    """Windows, 7 December 2026 (GitHub "Update" job, 0.9.1 to 0.9.2): uv could
    not write the new yt.exe while yt.exe was running "yt --update" ("used by
    another process", os error 32). The running launcher is renamed first."""

    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.yt = os.path.join(self._dir.name, 'yt.exe')
        with open(self.yt, 'w') as f:
            f.write('old')

    def test_moved_aside_then_new_launcher_written(self):
        moved = updates.move_aside([self.yt])
        self.assertFalse(os.path.exists(self.yt))  # uv can write it
        with open(self.yt, 'w') as f:
            f.write('new')                          # what uv does
        updates.restore(moved)
        with open(self.yt) as f:
            self.assertEqual(f.read(), 'new')       # the new one is kept

    def test_put_back_when_uv_did_not_write_it(self):
        updates.restore(updates.move_aside([self.yt]))
        with open(self.yt) as f:
            self.assertEqual(f.read(), 'old')
        self.assertEqual(os.listdir(self._dir.name), ['yt.exe'])

    def test_two_updates_in_a_row_and_cleanup(self):
        updates.move_aside([self.yt])
        open(self.yt, 'w').close()
        updates.move_aside([self.yt])               # .0.old still there (running)
        self.assertEqual(sorted(os.listdir(self._dir.name)), ['yt.exe.0.old', 'yt.exe.1.old'])
        open(self.yt, 'w').close()
        other = os.path.join(self._dir.name, 'yt2.exe.0.old')
        open(other, 'w').close()
        updates.remove_old([self.yt])
        self.assertEqual(sorted(os.listdir(self._dir.name)), ['yt.exe', 'yt2.exe.0.old'])

    def test_update_on_windows_moves_the_launchers(self):
        calls = []

        def uv(command):
            calls.append(os.path.exists(self.yt))   # what uv sees
            with open(self.yt, 'w') as f:
                f.write('new')
            return 0, ''

        with patch.object(updates.os, 'name', 'nt'), \
             patch.object(updates, 'install_mode', return_value='uv-tool'), \
             patch.object(updates, 'update_command', return_value=['uv', 'tool', 'upgrade']), \
             patch.object(updates, 'launchers', return_value=[self.yt]), \
             patch.object(updates, 'installed_version', return_value='2026.12.6'), \
             patch.object(updates, '_version_now', return_value='2026.12.6'), \
             patch.object(updates, '_call', side_effect=uv), \
             patch('builtins.print'), patch.object(updates.ui, 'success'), \
             patch.object(updates.ui, 'note'):
            self.assertEqual(updates.update(self._dir.name), 0)
        self.assertEqual(calls, [False])            # the launcher was out of the way
        with open(self.yt) as f:
            self.assertEqual(f.read(), 'new')

    def _windows_update(self, code, output):
        with patch.object(updates.os, 'name', 'nt'), \
             patch.object(updates, 'install_mode', return_value='uv-tool'), \
             patch.object(updates, 'update_command', return_value=['uv', 'tool', 'upgrade']), \
             patch.object(updates, 'launchers', return_value=[]), \
             patch.object(updates, 'installed_version', return_value='2026.12.6'), \
             patch.object(updates, '_version_now', return_value='2026.12.6'), \
             patch.object(updates, '_call', return_value=(code, output)), \
             patch('builtins.print'), patch.object(updates.ui, 'success'), \
             patch.object(updates.ui, 'note') as note, patch.object(updates.ui, 'error') as error:
            return updates.update(self._dir.name), note, error

    def test_launcher_in_use_but_program_updated(self):
        # GitHub, Windows, 0.9.2 to 0.9.3: the launcher could not be moved aside
        output = ("Updated youtube2post v0.9.2 -> v0.9.3\n"
                  "error: Failed to upgrade youtube2post\n"
                  "  cause: Failed to install entrypoint\n"
                  "  cause: failed to copy file from ...\\Scripts\\yt.exe to ...\\bin\\yt.exe: "
                  "The process cannot access the file because it is being used by another "
                  "process. (os error 32)\n")
        code, note, error = self._windows_update(2, output)
        self.assertEqual(code, 0)
        error.assert_not_called()
        self.assertIn('starts the new version', note.call_args_list[0].args[0])

    def test_other_failures_stay_failures(self):
        code, _, error = self._windows_update(2, "error: Failed to fetch: https://github.com/...\n")
        self.assertEqual(code, 2)
        error.assert_called_once()
        # Not updated: the launcher error alone is not enough
        code, _, _ = self._windows_update(
            2, "error: Failed to install entrypoint\n  cause: (os error 32)\n")
        self.assertEqual(code, 2)

    def test_call_shows_and_returns_the_output(self):
        program = "import sys; sys.stderr.write('Updated youtube2post v1 -> v2\\n'); sys.exit(3)"
        with patch('sys.stderr') as stderr:
            code, output = updates._call([sys.executable, '-c', program])
        self.assertEqual(code, 3)
        self.assertEqual(output, 'Updated youtube2post v1 -> v2\n')
        stderr.write.assert_called_with('Updated youtube2post v1 -> v2\n')

    def test_launchers_of_the_package(self):
        bin_dir = self._dir.name
        dist = MagicMock()
        dist.entry_points = [MagicMock(group='console_scripts'), MagicMock(group='other')]
        dist.entry_points[0].name = 'yt'
        with patch.object(updates.metadata, 'distribution', return_value=dist), \
             patch.object(updates.os, 'name', 'nt'), \
             patch('subprocess.run', return_value=MagicMock(stdout=bin_dir + '\n')):
            self.assertEqual(updates.launchers('uv'), [self.yt])


if __name__ == '__main__':
    unittest.main()
