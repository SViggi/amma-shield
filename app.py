"""The Amma Shield web app.   python app.py   then open http://localhost:8000

The browser sends a recording or typed text. This server asks Saaras for the words, the fixed
rules decide, and the page shows the result. The Sarvam key stays here and never reaches the browser.
"""
import json
import os
import re
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import hear
from rules import judge

ROOT = Path(__file__).resolve().parent
PAGE = ROOT / "web" / "index.html"
MAX_AUDIO, MAX_TEXT = 6_000_000, 2_000
DAILY_LIMIT = int(os.getenv("DAILY_LIMIT", "300"))  # Saaras calls per day, so a public link cannot drain the credits
lock, used = threading.Lock(), {"day": "", "calls": 0}


def take_call():
    with lock:
        today = time.strftime("%Y-%m-%d")
        if used["day"] != today:
            used.update(day=today, calls=0)
        used["calls"] += 1
        return used["calls"] <= DAILY_LIMIT


def check_audio(data, suffix):
    """Audio in, verdict out. The recording is deleted as soon as Saaras has answered."""
    if suffix not in hear.AUDIO:
        return {"level": "call", "reason": "format"}
    if not take_call():
        return {"level": "call", "reason": "limit"}
    fd, name = tempfile.mkstemp(suffix=suffix)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        heard = hear.hear(Path(name), hear.load_key())
    except hear.CannotHear as e:
        print(f"could not hear: {e}", file=sys.stderr)
        return {"level": "call", "reason": "silent" if "no words" in str(e) else "service"}
    finally:
        os.unlink(name)
    sure = heard["language_probability"]
    out = judge(heard["transcript"])
    # Unsure what was said and nothing found: that is "call family", not "no red flags".
    if out["level"] == "none" and ((sure is not None and sure < 0.5) or len(hear.words(heard["transcript"])) < 3):
        out.update(level="call", reason="unclear")
    out.update(language=heard["language"], seconds=heard["seconds"], source="Saaras v4")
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
            return self.reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")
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
        try:
            if self.path == "/api/audio":
                suffix = "." + re.sub(r"[^a-z0-9]", "", (self.headers.get("X-Audio-Type") or "").lower())[:5]
                return self.reply(200, check_audio(data, suffix))
            if self.path == "/api/text":
                out = judge(data.decode("utf-8", "replace")[:MAX_TEXT])
                out["source"] = "typed"
                return self.reply(200, out)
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
