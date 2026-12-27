"""Decide about one message, in any language.

The fixed rules read the message as it is, then read its English translation. Every warning sign from
either version counts, so a translation can only add worry and never remove it. If a message cannot be
read twice, the answer is never "no red flags". It is "call family".
"""
import translate
from rules import combine, judge


def check(text, heard=None, chosen=None, allow=lambda: True):
    """allow() is asked before Sarvam is called, so the daily limit holds."""
    out = judge(text)
    if out["level"] == "stop":
        return out  # already the strictest answer, so do not make Amma wait
    try:
        if not text.strip():
            raise translate.CannotTranslate("empty message")
        if not allow():
            raise translate.CannotTranslate("daily limit")
        source = translate.language_of(text, heard, chosen)
        if source != "en-IN":
            english, product = translate.translate(text, source, "en-IN")
            second = judge(english)
            out.update(combine(out, second), english=second["parts"], read_by=product)
    except translate.CannotTranslate as e:
        out["error"] = str(e)
        if out["level"] == "none":
            out["level"] = "call"
    return out
