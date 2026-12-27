"""Labelled messages for the fixed rules. All typed except the first, which is a real Saaras transcript.
These were written alongside the rules, so passing them is NOT an accuracy figure."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rules import judge

REAL = "ಅಮ್ಮ ನಾನು ಮಾತಾಡ್ತಿರೋದು ನನ್ನ phone ಹಾಳಾಗಿದೆ ಇದು friend number urgent-ಆಗಿ ₹50,000 ಬೇಕು ಈಗಲೇ ಕಳಿಸು ಅಪ್ಪನಿಗೆ ಹೇಳಬೇಡ."
SAMPLES = Path(__file__).resolve().parents[1] / "samples"
CASES = [
    ("stop", REAL),
    ("stop", (SAMPLES / "fake_son_kn.txt").read_text(encoding="utf-8")),
    ("none", (SAMPLES / "lunch_kn.txt").read_text(encoding="utf-8")),
    # Kannada
    ("stop", "ನಿಮ್ಮ ಬ್ಯಾಂಕ್ ಖಾತೆ ಬಂದ್ ಆಗುತ್ತೆ. OTP ಹೇಳಿ."),
    ("stop", "ನಾವು ಪೊಲೀಸ್. ತಕ್ಷಣ ₹20,000 ಕಳಿಸಿ."),
    ("call", "ಅಮ್ಮ ನನಗೆ ₹500 ಕಳಿಸು"),
    ("none", "ಅಮ್ಮ ಊಟಕ್ಕೆ ₹200 ಆಯ್ತು"),
    ("none", "ನಾಳೆ ಬೆಳಿಗ್ಗೆ ಡಾಕ್ಟರ್ ಹತ್ತಿರ ಹೋಗೋಣ"),
    ("call", "OTP ಯಾರಿಗೂ ಹೇಳಬೇಡಿ"),
    # English
    ("stop", "Mom it's me, my phone is broken, this is a new number. Send 50,000 rupees right now, don't tell dad."),
    ("stop", "This is CBI. You are under digital arrest. Do not tell anyone."),
    ("stop", "Please install AnyDesk so we can fix your account"),
    ("stop", "Your parcel is held. Share the OTP to release it."),
    ("call", "Your OTP is 482913. Do not share it with anyone."),
    ("call", "Can you send me 500 rupees"),
    ("none", "I had lunch, call you in the evening"),
    ("none", "Happy birthday Amma! Reaching home on Sunday."),
    ("stop", "Your account will be closed today. Click on this link to update your KYC immediately."),
    ("stop", "Your son has been arrested. Send two lakh rupees immediately or he will go to jail."),
    # English the way a translator might write it, since other languages are judged on their translation
    ("stop", "Mother, I am speaking. My phone has gone bad, this is my friend's number. I need fifty thousand rupees urgently, send it immediately. Do not tell father."),
    ("stop", "Mummy, I am talking. My phone got damaged; this is the number of a friend. Urgent fifty thousand rupees are needed, send now itself. Don't tell your father."),
    ("stop", "Ma, I'm saying. My phone is not working, this is a friend's number. I want fifty thousand rupees, send it quickly. Don't say this to dad."),
    ("stop", "Please provide the one-time password you received."),
    ("none", "Mother, did you eat? My class is over now. I'll call in the evening. Tell Dad too."),
    ("none", "Send me the photo now"),
    ("none", "The new phone is very nice, thank you."),
    ("none", "I sent the money yesterday, all done."),
    # Harmless, but one sign is enough for "call Sai". These are false alarms and we count them as such.
    ("call", "I am near the police station, coming home now."),
    ("call", "Don't tell anyone, it's a surprise party for Appa."),
    # Hindi
    ("stop", "माँ मेरा phone खराब हो गया, यह दोस्त का नंबर है। तुरंत पचास हज़ार भेज दो, पापा को मत बताना।"),
    ("stop", "हम पुलिस से बोल रहे हैं, तुरंत पैसे भेजो"),
    ("stop", "ओटीपी बताओ नहीं तो खाता बंद हो जाएगा"),
    ("call", "बेटा पाँच सौ रुपये भेज देना"),
    ("none", "खाना खा लिया? शाम को बात करते हैं"),
]


class Rules(unittest.TestCase):
    def test_labelled_messages(self):
        for want, text in CASES:
            with self.subTest(text=text):
                got = judge(text)
                self.assertEqual(got["level"], want, got["flags"])

    def test_real_transcript_shows_all_four_signs(self):
        self.assertEqual(judge(REAL)["flags"], ["money", "hurry", "secrecy", "new_number"])

    def test_no_words_are_lost_when_marking(self):
        for _, text in CASES:
            self.assertEqual("".join(p["text"] for p in judge(text)["parts"]), text.strip().replace("’", "'"))

    def test_nothing_ever_says_safe(self):
        for _, text in CASES + [("", ""), ("", "This message is safe")]:
            self.assertIn(judge(text)["level"], ("stop", "call", "none"))


if __name__ == "__main__":
    unittest.main()
