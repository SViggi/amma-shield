"""The 22 scheduled Indian languages plus English, and what Sarvam can do in each.

Saaras v4 hears all 23. Mayura reads 11 and Sarvam-Translate reads all 23. Bulbul speaks 11.
"""
import json
import re
from pathlib import Path

WEB = Path(__file__).resolve().parent / "web"
LANGUAGES = {  # code: (its own name, English name)
    "kn-IN": ("ಕನ್ನಡ", "Kannada"), "hi-IN": ("हिन्दी", "Hindi"), "te-IN": ("తెలుగు", "Telugu"), "ta-IN": ("தமிழ்", "Tamil"),
    "ml-IN": ("മലയാളം", "Malayalam"), "bn-IN": ("বাংলা", "Bengali"), "mr-IN": ("मराठी", "Marathi"), "gu-IN": ("ગુજરાતી", "Gujarati"),
    "pa-IN": ("ਪੰਜਾਬੀ", "Punjabi"), "od-IN": ("ଓଡ଼ିଆ", "Odia"), "en-IN": ("English", "English"),
    "as-IN": ("অসমীয়া", "Assamese"), "ur-IN": ("اردو", "Urdu"), "ne-IN": ("नेपाली", "Nepali"), "mai-IN": ("मैथिली", "Maithili"),
    "kok-IN": ("कोंकणी", "Konkani"), "doi-IN": ("डोगरी", "Dogri"), "brx-IN": ("बड़ो", "Bodo"), "sa-IN": ("संस्कृतम्", "Sanskrit"),
    "sd-IN": ("سنڌي", "Sindhi"), "ks-IN": ("کٲشُر", "Kashmiri"), "mni-IN": ("ꯃꯩꯇꯩꯂꯣꯟ", "Manipuri"), "sat-IN": ("ᱥᱟᱱᱛᱟᱲᱤ", "Santali"),
}
SPOKEN = list(LANGUAGES)[:11]  # Bulbul's 11, which are also Mayura's 11
MACHINE = [c for c in LANGUAGES if c not in SPOKEN]  # screen words made by Sarvam-Translate, checked by nobody yet

SCRIPTS = {"kn-IN": "\u0c80-\u0cff", "te-IN": "\u0c00-\u0c7f", "ta-IN": "\u0b80-\u0bff", "ml-IN": "\u0d00-\u0d7f", "bn-IN": "\u0980-\u09ff",
           "gu-IN": "\u0a80-\u0aff", "pa-IN": "\u0a00-\u0a7f", "od-IN": "\u0b00-\u0b7f", "sat-IN": "\u1c50-\u1c7f",
           "mni-IN": "\uabc0-\uabff\uaae0-\uaaff", "ur-IN": "\u0600-\u06ff\u0750-\u077f", "auto": "\u0900-\u0963\u0966-\u097f"}
SCRIPTS = {code: re.compile(f"[{span}]") for code, span in SCRIPTS.items()}
SHARED = {  # languages that share a script with a bigger one; Amma's own choice tells them apart
    "auto": ("mr-IN", "hi-IN", "ne-IN", "mai-IN", "kok-IN", "doi-IN", "brx-IN", "sa-IN", "sd-IN", "ks-IN"),
    "bn-IN": ("as-IN", "mni-IN"), "ur-IN": ("sd-IN", "ks-IN"),
}


def tidy(code):
    """Sarvam writes Odia as od-IN in some places and or-IN in others."""
    return {"or-IN": "od-IN"}.get(code, code)


def by_script(text, chosen=None):
    """The language of a written message, from its letters. "auto" means Devanagari, None means only English letters."""
    counts = {code: len(p.findall(text)) for code, p in SCRIPTS.items()}
    best = max(counts, key=counts.get)
    if not counts[best]:
        return None
    if chosen in SHARED.get(best, ()):
        return chosen
    return "as-IN" if best == "bn-IN" and re.search("[ৰৱ]", text) else best


def words():
    """Every phrase the screen and the voice may use. Machine-made ones are kept in a separate file."""
    out = json.loads((WEB / "words.json").read_text(encoding="utf-8"))
    extra = WEB / "words_machine.json"
    if extra.is_file():
        try:
            out.update({c: w for c, w in json.loads(extra.read_text(encoding="utf-8")).items() if c in MACHINE})
        except ValueError:
            pass  # a broken file only means those screens show English
    return out
