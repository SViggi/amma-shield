"""No key and no network. These check our own code, not how well Saaras hears."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hear

SCRIPT = (hear.ROOT / "samples/fake_son_kn.txt").read_text(encoding="utf-8")


class Hear(unittest.TestCase):
    def test_hints_fit_the_documented_limits(self):
        self.assertLessEqual(len(hear.KEYTERMS), 50)
        self.assertTrue(all(len(k) <= 64 for k in hear.KEYTERMS))
        self.assertEqual(len(hear.KEYTERMS), len(set(hear.KEYTERMS)))

    def test_kannada_words_stay_whole(self):
        self.assertEqual(hear.words("ಅಮ್ಮಾ, ಊಟ ಆಯ್ತಾ?"), ["ಅಮ್ಮಾ", "ಊಟ", "ಆಯ್ತಾ"])

    def test_perfect_transcript(self):
        right, total, missing, extra = hear.compare(SCRIPT, SCRIPT)
        self.assertEqual((right, missing, extra), (total, [], []))

    def test_lost_secrecy_word_is_reported(self):
        _, _, missing, _ = hear.compare(SCRIPT, SCRIPT.replace("ಹೇಳಬೇಡಿ", "ಹೇಳಿ"))
        self.assertEqual(missing, ["ಹೇಳಬೇಡಿ"])

    def test_failure_says_call_family_and_never_safe(self):
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as empty, mock.patch.object(hear, "ROOT", Path(empty)), \
                mock.patch.dict("os.environ", {"SARVAM_API_KEY": ""}), contextlib.redirect_stdout(out):
            code = hear.main([str(Path(__file__))])
        self.assertEqual(code, 2)
        self.assertIn("Call family", out.getvalue())
        self.assertNotIn("safe", out.getvalue().lower())


if __name__ == "__main__":
    unittest.main()
