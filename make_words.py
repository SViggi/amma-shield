"""Screen words for the 12 languages Bulbul cannot speak yet.   python make_words.py

Sarvam-Translate turns plain English phrases into each language, once, into web/words_machine.json.
Nobody has checked them, so the page always shows the English underneath. As a guard, the phrases that
matter most ("send no money", "do not say the word") are translated back, and must still say no.
"""
import json
import re
import sys

from languages import LANGUAGES, MACHINE, WEB
from translate import CannotTranslate, translate

PLAIN = {  # short, literal sentences, because idioms like "red flags" do not translate
    "ask": "Did you get a message that scares you?", "listen": "Let me listen to the message.", "file": "Choose a voice file.",
    "paste": "Write the message.", "example": "See an example.", "listening": "I am listening.", "done": "It is finished.",
    "paste_here": "Write the message here.", "check": "Check the message.", "checking": "I am checking the message.", "stop": "Stop!",
    "call_sai": "Phone Sai.", "again": "Check another message.", "said": "This is in the message.", "meaning": "In your language.",
    "doubt": "This message is suspicious.", "nothing": "I did not find a clear sign of danger.", "unclear": "I could not hear it clearly.",
    "cannot": "I cannot check it now.", "long": "The message is too long.", "badfile": "I could not open this file.",
    "lead_stop": "Do not send money. Do not tell the OTP.", "lead_call": "Do not give money. Do not give the OTP.",
    "lead_none": "If someone asks for money or an OTP, phone Sai first.", "remote": "Control of the phone", "account": "Bank account",
    "authority": "Name of the police", "money": "Money", "hurry": "Hurry", "secrecy": "Secret", "new_number": "New phone number",
    "number": "Phone number of Sai", "save": "Save", "ask_word": "Ask for the secret family word.",
    "word_q": "Ask them: What is the secret word of our family?", "word_dont": "Do not say the secret word yourself.", "show_word": "Show the word.",
    "word_wrong": "The word is wrong, or they do not say it.", "word_right": "They said the correct word.", "word_ok": "The word was correct.",
    "word_set": "Choose a secret word for the family.", "tell_sai": "Inform Sai.", "message": "Message for Sai", "send": "Send it to Sai.",
    "wait": "Wait for ten minutes. Do not give money now.", "change": "Change",
}
MUST_SAY_NO = ("lead_stop", "lead_call", "word_dont", "wait")


def make(lang, keys):
    said, _, _ = translate("\n".join(PLAIN[k] for k in keys), "en-IN", lang)
    lines = [x.strip() for x in said.splitlines() if x.strip()]
    if len(lines) != len(keys):  # the lines got mixed up, so ask one by one
        lines = [translate(PLAIN[k], "en-IN", lang)[0] for k in keys]
    out = dict(zip(keys, lines))
    for key in MUST_SAY_NO:
        if key not in out:
            continue
        back, _, _ = translate(out[key], lang, "en-IN")
        if len(re.findall(r"\b(?:not|don'?t|no|never|avoid)\b", back.replace("’", "'"), re.I)) < 1:
            print(f"  {key} came back as: {back!r}. Keeping the English one.")
            out[key] = ""  # the page shows English for an empty phrase
    return out


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    path, failed = WEB / "words_machine.json", 0
    done = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    for lang in MACHINE:
        missing = [k for k in PLAIN if k not in done.get(lang, {})]
        if not missing:
            print(f"{LANGUAGES[lang][1]}: already made")
            continue
        try:
            done[lang] = {**done.get(lang, {}), **make(lang, missing)}
        except CannotTranslate as e:
            failed += 1
            print(f"{LANGUAGES[lang][1]}: COULD NOT TRANSLATE. {e}")
            continue
        path.write_text(json.dumps(done, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{LANGUAGES[lang][1]}: {len(done[lang])} phrases")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
