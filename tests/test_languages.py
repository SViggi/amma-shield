"""No key and no network. The translator is a stand-in, so this tests our logic and not Sarvam's quality."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import translate
from check import check, join
from languages import LANGUAGES, SPOKEN, by_script, tidy, words

SCRIPTS = json.loads((Path(__file__).resolve().parents[1] / "samples" / "languages.json").read_text(encoding="utf-8"))
SCAM, LUNCH = SCRIPTS["en-IN"]["scam"], SCRIPTS["en-IN"]["ordinary"]


def says(english):
    return mock.patch.object(translate, "translate", lambda text, source, target: (english, "Mayura", source if source != "auto" else "hi-IN"))


def broken(*_):
    raise translate.CannotTranslate("Could not reach Sarvam: ConnectError")


class Languages(unittest.TestCase):
    def test_all_22_indian_languages_and_english(self):
        self.assertEqual(len(LANGUAGES), 23)
        self.assertEqual(len(SPOKEN), 11)

    def test_every_hand_written_language_has_every_phrase(self):
        said = words()
        for lang in SPOKEN:
            self.assertEqual(set(said[lang]), set(said["en-IN"]), lang)
            self.assertTrue(all(said[lang].values()), lang)

    def test_written_language_is_found_from_its_letters(self):
        for lang in SPOKEN:
            want = {"en-IN": None, "hi-IN": "auto", "mr-IN": "auto"}.get(lang, lang)
            for text in SCRIPTS[lang].values():
                self.assertEqual(by_script(text), want, lang)
        self.assertEqual(by_script("امی میں بول رہا ہوں"), "ur-IN")
        self.assertEqual(by_script("ᱥᱟᱱᱛᱟᱲᱤ"), "sat-IN")
        self.assertEqual(by_script("মই ৰাতিপুৱা আহিম"), "as-IN")
        self.assertEqual(by_script("म घर पुगें", "ne-IN"), "ne-IN")
        self.assertEqual(tidy("or-IN"), "od-IN")


class Check(unittest.TestCase):
    def test_a_scam_in_any_language_is_caught_through_its_translation(self):
        with says(SCAM):
            for lang in SPOKEN[2:-1]:
                out = check(SCRIPTS[lang]["scam"], lang)
                self.assertEqual(out["level"], "stop", lang)

    def test_an_ordinary_message_raises_nothing(self):
        with says(LUNCH):
            for lang in SPOKEN:
                self.assertEqual(check(SCRIPTS[lang]["ordinary"], lang)["level"], "none", lang)

    def test_a_language_we_cannot_read_is_never_no_red_flags(self):
        with mock.patch.object(translate, "translate", broken):
            for lang in SPOKEN[:-1]:
                for text in SCRIPTS[lang].values():
                    self.assertIn(check(text, lang)["level"], ("stop", "call"), lang)

    def test_a_soft_translation_cannot_lower_the_answer(self):
        with says("Everything is fine. This message is safe."):
            self.assertEqual(check("OTP ಯಾರಿಗೂ ಹೇಳಬೇಡಿ", "kn-IN")["level"], "call")
        with mock.patch.object(translate, "translate", broken):
            self.assertEqual(check(SCRIPTS["kn-IN"]["scam"], "kn-IN")["level"], "stop")

    def test_signs_from_both_readings_add_up(self):
        with says("Send it immediately"):
            out = check("ಅಮ್ಮ ನನಗೆ ₹500 ಕಳಿಸು", "kn-IN")
        self.assertEqual((out["level"], out["flags"]), ("stop", ["money", "hurry"]))

    def test_hindi_or_telugu_in_english_letters_is_translated_not_guessed(self):
        with mock.patch.object(translate, "ask", lambda call: mock.Mock(language_code="te-IN")), says(SCAM):
            self.assertEqual(check("amma dabbu pampu nannaki cheppaku")["level"], "stop")
        with mock.patch.object(translate, "ask", lambda call: mock.Mock(language_code=None)):
            self.assertEqual(check("amma dabbu pampu nannaki cheppaku")["level"], "call")

    def test_the_app_knows_which_language_to_answer_in(self):
        with says(SCAM):
            for lang in SPOKEN:
                for heard in (lang, None):  # from Saaras, or from the letters of a typed message
                    if heard or lang not in ("en-IN", "mr-IN"):
                        self.assertEqual(check(SCRIPTS[lang]["scam"], heard)["code"], lang)
        parts = [{**check(t, c), "code": c} for t, c in ((SCAM, "en-IN"), (SCAM, "en-IN"), (SCRIPTS["kn-IN"]["scam"], "kn-IN"))]
        self.assertEqual(join(parts)["code"], "kn-IN")

    def test_daily_limit_still_ends_in_call_family(self):
        out = check(SCRIPTS["te-IN"]["ordinary"], "te-IN", allow=lambda: False)
        self.assertEqual((out["level"], out["error"]), ("call", "daily limit"))

    def test_the_right_sarvam_product_reads_each_language(self):
        asked = []

        class Text:
            def translate(self, **options):
                asked.append((options["model"], options["source_language_code"]))
                return mock.Mock(translated_text="hello", source_language_code="mr-IN")

        with mock.patch.object(translate, "ask", lambda call: call(Text())):
            translate.translate("x", "te-IN", "en-IN")
            translate.translate("x", "ur-IN", "en-IN")
            translate.translate("x", "auto", "en-IN")
            translate.translate("x" * 1500, "auto", "en-IN")
        self.assertEqual(asked, [("mayura:v1", "te-IN"), ("sarvam-translate:v1", "ur-IN"), ("mayura:v1", "auto"), ("sarvam-translate:v1", "hi-IN")])


if __name__ == "__main__":
    unittest.main()
