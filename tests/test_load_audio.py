"""Audio decoding with PyAV, done by the program for faster-whisper (any PyAV version)."""

import os
import unittest

try:
    import av  # noqa: F401
    import numpy as np
except ImportError:
    av = None

TEST_MP3 = os.path.join(os.path.dirname(__file__), 'test_transcriber.mp3')


@unittest.skipIf(av is None, 'PyAV is not installed')
class TestLoadAudio(unittest.TestCase):
    def test_mp3_to_16khz_mono_float(self):
        from modules.transcriber import SAMPLE_RATE, load_audio
        audio = load_audio(TEST_MP3)
        self.assertEqual(audio.dtype, np.float32)
        self.assertEqual(audio.ndim, 1)
        self.assertGreater(len(audio) / SAMPLE_RATE, 5)  # several seconds of speech
        self.assertLessEqual(float(np.abs(audio).max()), 1.0)
        self.assertGreater(float(np.abs(audio).max()), 0.01)  # not silence

    def test_same_samples_as_faster_whisper(self):
        """Where faster-whisper's own decoder still works (PyAV < 19), same result."""
        try:
            import faster_whisper.audio
        except ImportError:
            self.skipTest('faster-whisper is not installed')
        from modules.transcriber import load_audio
        try:
            expected = faster_whisper.audio.decode_audio(TEST_MP3)
        except TypeError:
            self.skipTest('faster-whisper cannot decode with this PyAV (19+)')
        audio = load_audio(TEST_MP3)
        self.assertLess(abs(len(audio) - len(expected)), 16000 * 0.05)
        n = min(len(audio), len(expected))
        self.assertLess(float(np.abs(audio[:n] - expected[:n]).mean()), 0.01)


if __name__ == '__main__':
    unittest.main()
