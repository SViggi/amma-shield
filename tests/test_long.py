"""Recordings longer than Saaras takes at once. No key and no network."""
import io
import math
import struct
import sys
import unittest
import wave
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
import hear
import translate


def sound(seconds, quiet=(), rate=8000):
    """A tone with silent moments at the given seconds."""
    frames = b"".join(struct.pack("<h", 0 if any(q <= i / rate < q + .5 for q in quiet) else int(9000 * math.sin(i / 5))) for i in range(int(seconds * rate)))
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes(frames)
    return out.getvalue()


def frames(data):
    with wave.open(io.BytesIO(data)) as w:
        return w.getnframes(), w.readframes(w.getnframes())


class Long(unittest.TestCase):
    def test_short_recordings_are_left_alone(self):
        data = sound(12)
        self.assertEqual(hear.cut(data), [data])
        self.assertEqual(hear.cut(b"not a wav"), [b"not a wav"])

    def test_long_recordings_are_cut_in_the_quiet_and_nothing_is_lost(self):
        data = sound(70, quiet=(24, 45))
        parts = hear.cut(data)
        lengths = [frames(p)[0] / 8000 for p in parts]
        self.assertEqual(len(parts), 3)
        self.assertTrue(all(n < 30 for n in lengths), lengths)
        self.assertTrue(24 <= lengths[0] <= 24.5 and 45 <= lengths[0] + lengths[1] <= 45.5, lengths)
        self.assertEqual(b"".join(frames(p)[1] for p in parts), frames(data)[1])

    def run_parts(self, *said):
        """Pretend Saaras heard these parts. An exception means that part failed."""
        left = list(said)

        def fake(path, key, terms):
            now = left[self.seen]
            self.seen += 1
            if isinstance(now, Exception):
                raise now
            return {"transcript": now, "language": "en-IN", "language_probability": .99, "seconds": 1}

        self.seen = 0
        with mock.patch.object(hear, "cut", lambda data: [data] * len(said)), mock.patch.object(hear, "hear", fake), \
                mock.patch.object(hear, "load_key", lambda: "x"), mock.patch.object(app, "ThreadPoolExecutor", OneByOne), mock.patch.object(app, "take_call", lambda: True):
            return app.check_audio(sound(1), ".wav", "kn-IN")

    def test_signs_in_different_parts_add_up(self):
        out = self.run_parts("Hello mom, how are you", "I am in trouble, fifty thousand rupees", "Please send it immediately")
        self.assertEqual((out["level"], out["pieces"]), ("stop", 3))
        self.assertEqual(out["flags"], ["money", "hurry"])
        self.assertIn("fifty thousand rupees", "".join(p["text"] for p in out["parts"]))

    def test_an_ordinary_long_message_raises_nothing(self):
        self.assertEqual(self.run_parts("Mom, did you have lunch today", "I will call you in the evening")["level"], "none")

    def test_a_part_that_failed_is_never_no_red_flags(self):
        out = self.run_parts("Mom, did you have lunch today", hear.CannotHear("Could not reach Sarvam: ConnectError"))
        self.assertEqual((out["level"], out["reason"]), ("call", "service"))

    def test_a_failed_part_does_not_hide_a_stop(self):
        out = self.run_parts("Tell me the OTP right now", hear.CannotHear("Could not reach Sarvam: ConnectError"))
        self.assertEqual(out["level"], "stop")

    def test_a_silent_part_is_fine(self):
        self.assertEqual(self.run_parts("Mom, did you have lunch today", hear.CannotHear("Saaras heard no words in this recording."))["level"], "none")
        self.assertEqual(self.run_parts(hear.CannotHear("Saaras heard no words in this recording."))["reason"], "silent")


class OneByOne:
    def __init__(self, _):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    map = staticmethod(map)


if __name__ == "__main__":
    unittest.main()
