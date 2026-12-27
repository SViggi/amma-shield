"""Say a fixed line with Sarvam Bulbul v4 Flash.   python speak.py   (makes every line in 11 languages, once)

Only the lines in web/words.json can ever be spoken. No model writes them, and none of them says "safe".
Each line is made once and kept in voice_cache/, so a warning plays at once and costs nothing the next time.
"""
import base64
import hashlib
import sys
import threading
from pathlib import Path

import hear
from languages import SPOKEN, words

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "voice_cache"
MODEL, PACE = "bulbul:v4-flash", 0.9
VOICES = {
    "kn-IN": "chaitra_kn_conversation", "hi-IN": "kavya_hi_conversational", "te-IN": "kavitha_te_conversation", "ta-IN": "gokul_ta_narration",
    "ml-IN": "sreejith_ml_customer", "bn-IN": "roopa_bn_conversational", "mr-IN": "ishita_mr_conversational", "gu-IN": "pooja_gu_conversational",
    "pa-IN": "anand_pa_conversation", "od-IN": "ipsita_or_customer", "en-IN": "aparna_en_companion",
}
NAMES = ("stop", "call", "fail", "none", "ask", "word")  # ask: how to use the family word. word: it was right, still call
FALLBACK = "hi-IN"  # Bulbul has no voice for the other 12 languages, and the screen says so
LINES = {(lang, name): said["v_" + name] for lang, said in words().items() if lang in SPOKEN for name in NAMES}
lock = threading.Lock()


class CannotSpeak(Exception):
    pass


def voice_for(lang):
    return lang if lang in VOICES else FALLBACK


def cached(name, lang="kn-IN"):
    """A changed line, voice or pace gets a new file, so an old recording is never played for new words."""
    mark = hashlib.sha256(f"{MODEL}|{VOICES[lang]}|{PACE}|{LINES[lang, name]}".encode("utf-8")).hexdigest()[:10]
    return CACHE / f"{name}-{mark}.mp3"


def make(text, lang):
    """One real Bulbul call. Returns MP3 bytes."""
    from sarvamai import SarvamAI
    from sarvamai.core.api_error import ApiError
    import httpx
    try:
        out = SarvamAI(api_subscription_key=hear.load_key(), timeout=20).text_to_speech.convert(
            text=text, language_code=lang, model=MODEL, speaker=VOICES[lang], pace=PACE, output_audio_codec="mp3")
        sound = base64.b64decode("".join(out.audios))
    except hear.CannotHear as e:
        raise CannotSpeak(str(e)) from e
    except ApiError as e:
        raise CannotSpeak(f"Sarvam answered with an error (HTTP {e.status_code}): {e.body}") from e
    except (httpx.HTTPError, ValueError) as e:
        raise CannotSpeak(f"Bulbul did not answer properly: {type(e).__name__}") from e
    if len(sound) < 1000:
        raise CannotSpeak("Bulbul sent back no sound.")
    return sound


def speak(name, lang="kn-IN"):
    """MP3 bytes for one fixed line, in Amma's language where Bulbul has a voice for it."""
    lang = voice_for(lang)
    if (lang, name) not in LINES:
        raise CannotSpeak("unknown line")
    path = cached(name, lang)
    with lock:  # two taps at once must not pay twice
        if path.is_file():
            return path.read_bytes()
        sound = make(LINES[lang, name], lang)
        try:
            CACHE.mkdir(exist_ok=True)
            path.write_bytes(sound)
        except OSError as e:  # a full or read-only disk must not silence a warning
            print(f"could not keep the recording: {e}", file=sys.stderr)
        return sound


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    failed = False
    for lang, line in LINES:
        had = cached(line, lang).is_file()
        try:
            print(f"{lang} {line}: {len(speak(line, lang)):,} bytes" + (" (already made)" if had else ""))
        except CannotSpeak as e:
            failed = True
            print(f"{lang} {line}: COULD NOT SPEAK. {e}")
    sys.exit(1 if failed else 0)
