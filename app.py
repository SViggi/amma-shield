"""The Amma Shield web app.   python app.py   then open http://localhost:8000

The browser sends a recording or typed text in any of 23 languages. This server asks Saaras for the
words and Mayura or Sarvam-Translate for the English, the fixed rules decide, and the page shows the result. The Sarvam key stays here and never reaches the browser.
"""
import json
import os
import re
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import hear
import languages
import speak
import translate
from check import check, join

ROOT = Path(__file__).resolve().parent
PAGE = ROOT / "web" / "index.html"
MAX_AUDIO, MAX_TEXT = 6_000_000, 2_000  # about 3 minutes of sound
MOST_PARTS = 9
DAILY_LIMIT = int(os.getenv("DAILY_LIMIT", "300"))  # Sarvam calls per day, so a public link cannot drain the credits
lock, used = threading.Lock(), {"day": "", "calls": 0}


def take_call():
    with lock:
        today = time.strftime("%Y-%m-%d")
        if used["day"] != today:
            used.update(day=today, calls=0)
        used["calls"] += 1
        return used["calls"] <= DAILY_LIMIT


def page():
    """The page with every phrase inside it, so it needs only one request."""
    data = {"words": languages.words(), "languages": [[code, own, english, code in speak.VOICES] for code, (own, english) in languages.LANGUAGES.items()]}
    return PAGE.read_text(encoding="utf-8").replace("/*DATA*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")).encode("utf-8")


def why(error):
    """A short reason the screen can explain. The full error is printed for whoever runs the app."""
    if "no words" in error:
        return "silent"
    if "maximum limit of 30 seconds" in error:
        return "long"
    if "No API key" in error or "HTTP 401" in error or "HTTP 403" in error:
        return "key"
    if "daily limit" in error or "HTTP 402" in error or "HTTP 429" in error:
        return "limit"
    if "which language" in error or "empty translation" in error:
        return "language"
    return "service"


def finish(out):
    """Turn an inside error into a short reason, and print the full one for whoever runs the app."""
    error = out.pop("error", None)
    out.pop("wants_otp", None)
    if error:
        print(f"could not translate: {error}", file=sys.stderr)
        if not out["flags"]:
            out["reason"] = why(error)
    return out


def check_text(text, chosen):
    return dict(finish(check(text, chosen=chosen, allow=take_call)), source="typed")


def meaning(text, chosen):
    """The message in Amma's own language, when it came in another one."""
    try:
        if not take_call():
            raise translate.CannotTranslate("daily limit")
        source = translate.language_of(text, chosen=chosen)
        if source == chosen or (source == "auto" and chosen == "hi-IN"):
            return {}
        said, product, _ = translate.translate(text, source, chosen)
        return {"text": said, "by": product}
    except translate.CannotTranslate as e:
        print(f"could not translate: {e}", file=sys.stderr)
        return {}


def listen(data, suffix, chosen):
    """One part of a recording: what Saaras heard, and what the rules make of it."""
    if not take_call():
        return {"problem": "daily limit"}
    fd, name = tempfile.mkstemp(suffix=suffix)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        # Kannada hints could bend another language toward Kannada, so they go along only for a Kannada-speaking Amma.
        heard = hear.hear(Path(name), hear.load_key(), terms=hear.KEYTERMS if chosen == "kn-IN" else hear.ENGLISH_TERMS)
    except hear.CannotHear as e:
        print(f"could not hear: {e}", file=sys.stderr)
        return {"problem": str(e)}
    finally:
        os.unlink(name)
    return {"heard": heard, "check": check(heard["transcript"], heard["language"], chosen, take_call)}


def check_audio(data, suffix, chosen):
    """Audio in, verdict out. The recording is deleted as soon as Saaras has answered."""
    if suffix not in hear.AUDIO:
        return {"level": "call", "reason": "format"}
    start = time.monotonic()
    pieces = hear.cut(data) if suffix == ".wav" else [data]
    if len(pieces) > MOST_PARTS:
        return {"level": "call", "reason": "long"}
    with ThreadPoolExecutor(4) as pool:
        done = list(pool.map(lambda piece: listen(piece, suffix, chosen), pieces))
    good = [d for d in done if "heard" in d]
    # A silent part is fine when others have words. Any other problem means part of the message was never checked.
    problems = [d["problem"] for d in done if "problem" in d and "no words" not in d["problem"]]
    if not good:
        return {"level": "call", "reason": why((problems or ["no words"])[0])}
    out = finish(join([d["check"] for d in good]))
    if problems and out["level"] != "stop":
        out.update(level="call", reason=why(problems[0]))
    # Unsure what was said and nothing found: that is "call family", not "no red flags".
    sure = [d["heard"]["language_probability"] for d in good if d["heard"]["language_probability"] is not None]
    if out["level"] == "none" and ((sure and min(sure) < 0.5) or sum(len(hear.words(d["heard"]["transcript"])) for d in good) < 3):
        out.update(level="call", reason="unclear")
    spoken = list(dict.fromkeys(languages.LANGUAGES.get(languages.tidy(d["heard"]["language"]), ("", None))[1] for d in good))
    out.update(language=" and ".join(x for x in spoken if x) or None, seconds=round(time.monotonic() - start, 1), pieces=len(pieces), source="Saaras v4")
    return out


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="application/json; charset=utf-8"):
        body = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] == "/":
            return self.reply(200, page(), "text/html; charset=utf-8")
        voice = re.fullmatch(r"/voice/([a-z]{2,3}-IN)/(stop|call|fail|none|ask|word)", self.path.split("?")[0])
        if voice and voice[1] in languages.LANGUAGES:
            lang, line = speak.voice_for(voice[1]), voice[2]
            try:
                if not speak.cached(line, lang).is_file() and not take_call():
                    raise speak.CannotSpeak("daily limit")
                return self.reply(200, speak.speak(line, lang), "audio/mpeg")
            except speak.CannotSpeak as e:  # the screen still shows the verdict without the voice
                print(f"could not speak: {e}", file=sys.stderr)
                return self.reply(503, {"error": "no voice"})
        self.reply(404, {"error": "not found"})

    do_HEAD = do_GET

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            size = -1
        limit = MAX_AUDIO if self.path == "/api/audio" else MAX_TEXT * 4
        if not 0 < size <= limit:
            self.close_connection = True
            return self.reply(413, {"level": "call", "reason": "size"})
        data = self.rfile.read(size)
        chosen = self.headers.get("X-Language")
        chosen = chosen if chosen in languages.LANGUAGES else "kn-IN"
        try:
            if self.path == "/api/audio":
                suffix = "." + re.sub(r"[^a-z0-9]", "", (self.headers.get("X-Audio-Type") or "").lower())[:5]
                return self.reply(200, check_audio(data, suffix, chosen))
            if self.path == "/api/text":
                return self.reply(200, check_text(data.decode("utf-8", "replace")[:MAX_TEXT], chosen))
            if self.path == "/api/meaning":
                return self.reply(200, meaning(data.decode("utf-8", "replace")[:MAX_TEXT], chosen))
        except Exception as e:  # any surprise still ends in "call family"
            print(f"error: {type(e).__name__}: {e}", file=sys.stderr)
            return self.reply(200, {"level": "call", "reason": "service"})
        self.reply(404, {"error": "not found"})

    def log_message(self, *args):
        pass  # no request logs: messages are private


if __name__ == "__main__":
    port = os.getenv("PORT")
    host = "0.0.0.0" if port else "127.0.0.1"  # open to the network only when a host sets PORT
    server = ThreadingHTTPServer((host, int(port or 8000)), Handler)
    print(f"Amma Shield is running. Open http://localhost:{port or 8000}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
