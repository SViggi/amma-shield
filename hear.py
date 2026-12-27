"""Send one voice message to Sarvam Saaras v4 and print what it heard.

    python hear.py samples/fake_son_kn.m4a --script samples/fake_son_kn.txt
    python hear.py samples/lunch_kn.m4a --script samples/lunch_kn.txt

This step only listens. It does not judge the message and never says it is safe.
Exit code: 0 heard, 2 could not hear (call family before acting on the message).
"""
import argparse
import array
import difflib
import io
import json
import os
import re
import sys
import time
import unicodedata
import wave
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
AUDIO = {".wav": "audio/wav", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".mp4": "audio/mp4", ".ogg": "audio/ogg",
         ".opus": "audio/ogg", ".aac": "audio/aac", ".flac": "audio/flac", ".webm": "audio/webm", ".amr": "audio/amr"}
# Hints for Saaras, at most 50. They nudge it toward these words, so always test normal messages too.
ENGLISH_TERMS = [
    "OTP", "UPI", "PIN", "KYC", "Aadhaar", "Google Pay", "PhonePe", "Paytm", "AnyDesk", "TeamViewer",
    "CBI", "police", "customs", "parcel", "digital arrest", "bank account", "urgent",
]
KANNADA_TERMS = [
    "ಓಟಿಪಿ", "ಅರ್ಜೆಂಟ್", "ದುಡ್ಡು", "ಹಣ", "ರೂಪಾಯಿ", "ಸಾವಿರ", "ಲಕ್ಷ", "ಕಳಿಸಿ", "ಯಾರಿಗೂ ಹೇಳಬೇಡಿ",
    "ಪೊಲೀಸ್", "ಬ್ಯಾಂಕ್", "ಖಾತೆ", "ಆಸ್ಪತ್ರೆ", "ಅಪಘಾತ", "ಹೊಸ ನಂಬರ್", "ಫ್ರೆಂಡ್ ನಂಬರ್",
]
KEYTERMS = ENGLISH_TERMS + KANNADA_TERMS


class CannotHear(Exception):
    pass


def load_key():
    """From the environment, or a .env file next to this script. Never printed."""
    key = os.getenv("SARVAM_API_KEY", "").strip()
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "SARVAM_API_KEY":
                key = value.strip().strip("\"'")
    if not key:
        raise CannotHear("No API key. Copy .env.example to .env and put your Sarvam key in it.")
    return key


def hear(audio, key, hints=True, terms=KEYTERMS):
    """One real Saaras v4 call. The endpoint takes up to 30 seconds of audio."""
    from sarvamai import SarvamAI
    from sarvamai.core.api_error import ApiError
    import httpx

    mime = AUDIO.get(audio.suffix.lower())
    if not mime:
        raise CannotHear(f"{audio.name} is not a sound file I can send. Use: {' '.join(AUDIO)}")
    client = SarvamAI(api_subscription_key=key)
    options = {"keyterms": terms} if hints else {}
    start = time.monotonic()
    try:
        with audio.open("rb") as f:
            out = client.speech_to_text.transcribe(
                file=(audio.name, f, mime), model="saaras:v4", mode="codemix", language_code="unknown", **options)
    except ApiError as e:
        raise CannotHear(f"Sarvam answered with an error (HTTP {e.status_code}): {e.body}") from e
    except httpx.HTTPError as e:
        raise CannotHear(f"Could not reach Sarvam: {type(e).__name__}") from e
    except ValueError as e:
        raise CannotHear(f"Sarvam's reply did not have the expected shape: {e}") from e
    text = unicodedata.normalize("NFC", out.transcript or "").strip()
    if not text:
        raise CannotHear("Saaras heard no words in this recording.")
    return {"audio": audio.name, "model": "saaras:v4", "mode": "codemix", "hints": hints, "transcript": text,
            "language": out.language_code, "language_probability": out.language_probability,
            "seconds": round(time.monotonic() - start, 2), "request_id": out.request_id,
            "heard_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def cut(data, most=28):
    """Saaras takes 30 seconds at a time, so a longer WAV is cut at the quietest moment near the end of each part.
    Returns a list of WAV files. Nothing is dropped: the parts joined together are the whole recording."""
    try:
        with wave.open(io.BytesIO(data)) as w:
            channels, width, rate, total = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
            sound = w.readframes(total)
    except (wave.Error, EOFError):
        return [data]  # not a plain WAV, so let Saaras judge it
    frame = channels * width
    total = len(sound) // frame
    if total <= (most + 1) * rate:
        return [data]
    samples = array.array("h", sound[:total * frame]) if width == 2 and sys.byteorder == "little" else None
    step, cuts, at = max(1, rate // 10), [0], 0  # tenths of a second
    while total - at > most * rate:
        end = at + most * rate
        if samples:
            spots = range(end - 8 * rate, end - step, step)
            end = min(spots, key=lambda s: sum(abs(v) for v in samples[s * channels:(s + step) * channels:4])) + step // 2
        cuts.append(end)
        at = end
    parts = []
    for a, b in zip(cuts, cuts[1:] + [total]):
        out = io.BytesIO()
        with wave.open(out, "wb") as w:
            w.setnchannels(channels), w.setsampwidth(width), w.setframerate(rate)
            w.writeframes(sound[a * frame:b * frame])
        parts.append(out.getvalue())
    return parts


def words(text):
    """Split on spaces and drop punctuation. Vowel signs are marks, so keep them."""
    text = unicodedata.normalize("NFC", text).lower()
    kept = "".join(c if unicodedata.category(c)[0] in "LMN" or c in "\u200c\u200d" else " " for c in text)
    return re.split(r"\s+", kept.strip()) if kept.strip() else []


def compare(script, transcript):
    """Which script words came back exactly, in order. Returns (matched, total, missing, extra)."""
    said, heard = words(script), words(transcript)
    blocks = difflib.SequenceMatcher(None, said, heard, autojunk=False).get_matching_blocks()
    a = {i for b in blocks for i in range(b.a, b.a + b.size)}
    h = {i for b in blocks for i in range(b.b, b.b + b.size)}
    return len(a), len(said), [w for i, w in enumerate(said) if i not in a], [w for i, w in enumerate(heard) if i not in h]


def main(argv=None):
    p = argparse.ArgumentParser(description="Hear one voice message with Sarvam Saaras v4.")
    p.add_argument("audio", type=Path, help="recording, up to 30 seconds")
    p.add_argument("--script", type=Path, help="text file with the words that were spoken")
    p.add_argument("--no-hints", action="store_true", help="send no keyterms, to see what they change")
    args = p.parse_args(argv)
    try:
        if not args.audio.is_file():
            raise CannotHear(f"No file at {args.audio}")
        script = args.script.read_text(encoding="utf-8") if args.script else None
        key = load_key()
        print(f"Sending {args.audio.name} to Saaras v4...")
        run = hear(args.audio, key, hints=not args.no_hints)
    except CannotHear as e:
        print(f"\nCOULD NOT HEAR THIS MESSAGE\n{e}\nCall family before you act on it.")
        return 2
    print(f"\nHeard: {run['transcript']}")
    sure = run["language_probability"]
    print(f"Language: {run['language'] or 'not detected'}" + (f" ({sure:.2f})" if sure is not None else ""))
    print(f"Time: {run['seconds']} s")
    if script:
        right, total, missing, extra = compare(script, run["transcript"])
        run["check"] = {"matched": right, "script_words": total, "missing": missing, "extra": extra}
        print(f"\nAgainst the script: {right} of {total} words came back exactly.")
        print(f"  Missing or changed: {' | '.join(missing) or 'none'}")
        print(f"  Not in the script:  {' | '.join(extra) or 'none'}")
        print("A different spelling or 50,000 for fifty thousand counts as changed, so read it yourself too.")
    folder = ROOT / "results"
    folder.mkdir(exist_ok=True)
    path = folder / f"{args.audio.stem}-{datetime.now():%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps(run, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved to results/{path.name}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
