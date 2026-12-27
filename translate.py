"""Read a message in any of 23 languages, with Sarvam Mayura and Sarvam-Translate.

Translation never decides anything. It only gives the fixed rules a second version to look at.
"""
import unicodedata

import hear
from languages import LANGUAGES, SPOKEN, by_script, tidy


class CannotTranslate(Exception):
    pass


def ask(call):
    """One Sarvam call, with every failure turned into CannotTranslate."""
    from sarvamai import SarvamAI
    from sarvamai.core.api_error import ApiError
    import httpx
    try:
        return call(SarvamAI(api_subscription_key=hear.load_key(), timeout=20).text)
    except hear.CannotHear as e:
        raise CannotTranslate(str(e)) from e
    except ApiError as e:
        raise CannotTranslate(f"Sarvam answered with an error (HTTP {e.status_code}): {e.body}") from e
    except httpx.HTTPError as e:
        raise CannotTranslate(f"Could not reach Sarvam: {type(e).__name__}") from e
    except ValueError as e:
        raise CannotTranslate(f"Sarvam's reply did not have the expected shape: {type(e).__name__}") from e


def language_of(text, heard=None, chosen=None):
    """heard: what Saaras said. chosen: the language Amma picked. Returns a code, or "auto" for Hindi or Marathi."""
    heard, written = tidy(heard), by_script(text, chosen)
    if heard in LANGUAGES and heard != "en-IN":
        return heard
    if written:
        return written
    if heard == "en-IN":
        return heard
    # English letters can still be Hindi or Telugu ("paisa bhejo"), so ask instead of guessing.
    found = tidy(ask(lambda t: t.identify_language(input=text[:1000])).language_code)
    if found not in LANGUAGES:
        raise CannotTranslate("Sarvam could not tell which language this is.")
    return found


def translate(text, source, target):
    """Returns (translation, product name, language it came from). Mayura for everyday speech in 11 languages, Sarvam-Translate for the rest."""
    everyday = source in SPOKEN + ["auto"] and target in SPOKEN and len(text) <= 1000
    if not everyday and source == "auto":
        source = "hi-IN"  # only Mayura can detect the language by itself
    model = "mayura:v1" if everyday else "sarvam-translate:v1"
    out = ask(lambda t: t.translate(input=text, source_language_code=source, target_language_code=target, model=model))
    said = unicodedata.normalize("NFC", out.translated_text or "").strip()
    if not said:
        raise CannotTranslate("Sarvam sent back an empty translation.")
    found = tidy(out.source_language_code) if source == "auto" else source
    return said, "Mayura" if everyday else "Sarvam-Translate", found if found in LANGUAGES else "hi-IN"
