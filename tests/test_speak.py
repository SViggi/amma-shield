"""No key and no network: Bulbul is replaced by a stand-in."""
import base64
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hear
import speak
from languages import SPOKEN, words


class Voice(unittest.TestCase):
    def test_no_line_ever_says_safe(self):
        for line in speak.LINES.values():
            for word in ("safe", "ಸುರಕ್ಷಿತ", "ಸೇಫ್", "ತೊಂದರೆ ಇಲ್ಲ", "सुरक्षित", "सेफ", "సురక్షిత", "సేఫ్", "பாதுகாப்பான", "സുരക്ഷിത", "নিরাপদ", "સુરક્ષિત", "ਸੁਰੱਖਿਅਤ", "ସୁରକ୍ଷିତ"):
                self.assertNotIn(word, line.lower())

    def test_every_line_ends_in_call_sai(self):
        said = words()
        for (lang, name), line in speak.LINES.items():
            if name == "ask":  # this one tells her how to use the family word
                continue
            self.assertTrue(line.rstrip(".।").lower().endswith(said[lang]["call_sai"].lower()) or "all Sai first." in line, line)

    def test_every_voice_language_has_all_six_lines(self):
        self.assertEqual(len(speak.LINES), 66)
        self.assertEqual(set(speak.VOICES), set(SPOKEN))

    def test_languages_without_a_voice_use_hindi(self):
        self.assertEqual(speak.voice_for("as-IN"), "hi-IN")
        self.assertEqual(speak.voice_for("ta-IN"), "ta-IN")

    def test_unknown_line_is_refused(self):
        with self.assertRaises(speak.CannotSpeak):
            speak.speak("anything else")

    def test_a_line_is_paid_for_once(self):
        calls = []

        class Fake:
            def __init__(self, **_):
                self.text_to_speech = self

            def convert(self, **options):
                calls.append(options)
                return types.SimpleNamespace(audios=[base64.b64encode(b"m" * 4000).decode()])

        with tempfile.TemporaryDirectory() as d, mock.patch.object(speak, "CACHE", Path(d)), \
                mock.patch.object(hear, "load_key", lambda: "not-a-key"), mock.patch("sarvamai.SarvamAI", Fake):
            self.assertEqual(speak.speak("stop"), speak.speak("stop"))
        self.assertEqual(len(calls), 1)
        self.assertEqual((calls[0]["model"], calls[0]["language_code"]), ("bulbul:v4-flash", "kn-IN"))

    def test_changed_words_get_a_new_recording(self):
        before = speak.cached("stop")
        with mock.patch.dict(speak.LINES, {("kn-IN", "stop"): "ಬೇರೆ ಮಾತು"}):
            self.assertNotEqual(before, speak.cached("stop"))


if __name__ == "__main__":
    unittest.main()
