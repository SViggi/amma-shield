"""Decide about one message, in any language.

The fixed rules read the message as it is, then read its English translation. Every warning sign from
either version counts, so a translation can only add worry and never remove it. If a message cannot be
read twice, the answer is never "no red flags". It is "call family".
"""
import translate
from languages import LANGUAGES, by_script, tidy
from rules import combine, judge


def join(results):
    """Several parts of one recording, as one answer. Signs from every part add up, and the strictest part wins."""
    if len(results) == 1:
        return results[0]
    out = {"parts": [], "english": []}
    for r in results:
        for key in out:
            if out[key] and r.get(key):
                out[key].append({"text": " ", "flag": None})
            out[key] += r.get(key, [])
    # Also read the parts as one text, because "fifty thousand" and "send it" can fall in different parts.
    total = combine(judge("".join(p["text"] for p in out["parts"])), judge("".join(p["text"] for p in out["english"])))
    for r in results:
        total = combine(total, r)
    levels = ["none", "call", "stop"]
    out.update(total, level=max([total["level"]] + [r["level"] for r in results], key=levels.index))
    codes = [r["code"] for r in results if r.get("code")]
    # The main language, but a few English sentences must not hide the Indian one Amma understands.
    out["code"] = max([c for c in codes if c != "en-IN"] or codes or [None], key=codes.count)
    out["read_by"] = next((r["read_by"] for r in results if r.get("read_by")), None)
    error = next((r["error"] for r in results if r.get("error")), None)
    return {**out, "error": error} if error else out


def check(text, heard=None, chosen=None, allow=lambda: True):
    """allow() is asked before Sarvam is called, so the daily limit holds."""
    out = judge(text)
    heard = tidy(heard)
    # "code" is the language of the message, so the app can answer in it. "auto" letters are Hindi's own unless Sarvam says otherwise.
    out["code"] = heard if heard in LANGUAGES else {"auto": "hi-IN"}.get(by_script(text, chosen), by_script(text, chosen))
    if out["level"] == "stop":
        return out  # already the strictest answer, so do not make Amma wait
    try:
        if not text.strip():
            raise translate.CannotTranslate("empty message")
        if not allow():
            raise translate.CannotTranslate("daily limit")
        source = translate.language_of(text, heard, chosen)
        out["code"] = source if source in LANGUAGES else out["code"]
        if source != "en-IN":
            english, product, out["code"] = translate.translate(text, source, "en-IN")
            second = judge(english)
            out.update(combine(out, second), english=second["parts"], read_by=product)
    except translate.CannotTranslate as e:
        out["error"] = str(e)
        if out["level"] == "none":
            out["level"] = "call"
    return out
