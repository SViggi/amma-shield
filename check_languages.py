"""Try the real thing in all 23 languages.   python check_languages.py

For each language there are two messages: a fake son asking for money, and an ordinary one about lunch.
Where Bulbul has a voice, Bulbul says the message, Saaras hears it, and the rules decide.
For the other 12 languages the message is written, not spoken, and Sarvam-Translate made it from English.
Results go to results/LANGUAGES.md, good or bad.

These are machine voices and scripts we wrote ourselves. This shows the pipeline runs in a language.
It is not an accuracy figure, and it says little about real people on a bad phone line.
"""
import json
import sys
import tempfile
import time
from pathlib import Path

import hear
import speak
from check import check
from languages import LANGUAGES, SPOKEN
from translate import CannotTranslate, translate

ROOT = Path(__file__).resolve().parent
SCRIPTS = json.loads((ROOT / "samples" / "languages.json").read_text(encoding="utf-8"))
WANT = {"scam": "stop", "ordinary": "none"}


def try_one(lang, kind):
    row = {"language": LANGUAGES[lang][1], "code": lang, "message": kind, "want": WANT[kind], "how": "spoken" if lang in SPOKEN else "written"}
    try:
        if lang in SPOKEN:
            row["script"] = SCRIPTS[lang][kind]
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "voice.mp3"
                path.write_bytes(speak.make(row["script"], lang))
                heard = hear.hear(path, hear.load_key(), terms=hear.KEYTERMS if lang == "kn-IN" else hear.ENGLISH_TERMS)
            row.update(message_text=heard["transcript"], heard_as=heard["language"])
        else:
            row["message_text"] = translate(SCRIPTS["en-IN"][kind], "en-IN", lang)[0]
        out = check(row["message_text"], row.get("heard_as"), lang)
        row.update(got=out["level"], flags=out["flags"], english="".join(p["text"] for p in out.get("english", [])), error=out.get("error"))
    except (hear.CannotHear, speak.CannotSpeak, CannotTranslate) as e:
        row.update(got="failed", flags=[], error=str(e))
    row["result"] = ("could not check" if row["got"] == "failed" or row.get("error") else "right" if row["got"] == row["want"]
                     else "MISSED" if kind == "scam" and row["got"] == "none" else "softer: said call Sai" if kind == "scam" else "FALSE ALARM")
    return row


def report(rows):
    def count(kind, result):
        return sum(r["message"] == kind and r["result"] == result for r in rows)
    lines = ["# All-language check", "", f"Run on {time.strftime('%B %d, %Y')} with the real Sarvam APIs by `check_languages.py`.", "",
             "Two scripts per language, written by the team. In 11 languages Bulbul spoke them and Saaras heard them. In the other 12 they were written messages made by Sarvam-Translate. "
             "This shows the pipeline runs in each language. It is not an accuracy figure for real scams or real voices.", "",
             f"- Fake-son message: **{count('scam', 'right')} of {len(rows) // 2}** languages said STOP, {count('scam', 'softer: said call Sai')} said call Sai, {count('scam', 'MISSED')} missed it",
             f"- Ordinary message: **{count('ordinary', 'right')} of {len(rows) // 2}** languages found no red flags, {count('ordinary', 'FALSE ALARM')} raised a false alarm",
             f"- Could not check: {sum(r['result'] == 'could not check' for r in rows)}", "",
             "| Language | Message | How | Result | Warning signs |", "| --- | --- | --- | --- | --- |"]
    lines += [f"| {r['language']} | {'Fake son' if r['message'] == 'scam' else 'Lunch'} | {r['how']} | {r['result']} | {', '.join(r['flags']).replace('_', ' ') or 'none'} |" for r in rows]
    return "\n".join(lines) + "\n"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        hear.load_key()
    except hear.CannotHear as e:
        print(e)
        return 2
    rows = []
    for lang in LANGUAGES:
        for kind in WANT:
            row = try_one(lang, kind)
            rows.append(row)
            print(f"{row['language']:<10} {'fake son' if kind == 'scam' else 'lunch':<9} {row['result']}" + (f"  ({row['error'][:160]})" if row.get("error") else ""))
    folder = ROOT / "results"
    folder.mkdir(exist_ok=True)
    (folder / "languages.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    text = report(rows)
    (folder / "LANGUAGES.md").write_text(text, encoding="utf-8")
    print("\n" + "\n".join(x for x in text.splitlines() if x.startswith("- ")) + "\n\nSaved to results/LANGUAGES.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
