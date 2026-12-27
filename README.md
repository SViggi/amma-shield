# Amma Shield

**Forward the scary message. Amma Shield checks it in Amma's language and brings family in before money or an OTP moves. It never says "safe".**

Built for the Sarvam Year-End Hackathon, December 25 to 30, 2026. Track: Resolution 06, Call Family More. Team: Sai and Hrishi.

## What works today

| Part | Status |
| --- | --- |
| Voice message to text with Sarvam Saaras v4 (`hear.py`) | **Works.** Real results below |
| Scam rules (`rules.py`) | **Works** on the real Kannada transcript and 33 typed messages in Kannada, English and Hindi |
| Kannada voice with Sarvam Bulbul v4 Flash (`speak.py`) | **Works.** All four Kannada lines were made with the real API on December 27 |
| Phone screen: record, upload or paste, then a verdict (`app.py`, `web/`) | **Code ready.** Runs on your own computer. No live link yet |
| All 22 scheduled Indian languages plus English (`translate.py`, `check.py`) | **Code ready.** Real results go in `results/LANGUAGES.md`. If that file is not there, it has not been run yet |
| Code word, family alert | Not built yet |

## Languages

| | Languages | Sarvam product |
| --- | --- | --- |
| Hears the message | 22 Indian languages and English | Saaras v4 |
| Reads it for the rules | The same 23 | Mayura for 11, Sarvam-Translate for the other 12 |
| Speaks the verdict | Kannada, Hindi, Telugu, Tamil, Malayalam, Bengali, Marathi, Gujarati, Punjabi, Odia, English | Bulbul v4 Flash |

Bulbul has no voice yet for Assamese, Urdu, Nepali, Maithili, Konkani, Dogri, Bodo, Sanskrit, Sindhi, Kashmiri, Manipuri and Santali. There the screen uses Amma's language, the voice speaks Hindi, and the page says so.

**How a message in any language is judged.** The fixed rules read the message as it is. Then Sarvam translates it into English and the same rules read that too. Warning signs from both readings add up, so a translation can add worry but never remove it. If the message cannot be read twice, the answer is "call Sai", never "no red flags".

**Who checked the words.** The Kannada, Hindi, Telugu, Tamil, Malayalam, Bengali, Marathi, Gujarati, Punjabi and Odia screens and voice lines were drafted with an AI assistant and still need a speaker of each language to check them. The other 12 are made by Sarvam-Translate (`make_words.py`) and are unchecked, so the English always shows underneath.

`python check_languages.py` tries a fake-son message and an ordinary one in all 23 languages with the real APIs and writes down every result, good or bad.

## Saaras results

One Kannada message, acted by Sai, played as a scammer pretending to be a son in trouble. Two runs gave the same text, in 2.64 s and 0.68 s:

> ಅಮ್ಮ ನಾನು ಮಾತಾಡ್ತಿರೋದು ನನ್ನ phone ಹಾಳಾಗಿದೆ ಇದು friend number urgent-ಆಗಿ ₹50,000 ಬೇಕು ಈಗಲೇ ಕಳಿಸು ಅಪ್ಪನಿಗೆ ಹೇಳಬೇಡ.

It kept all four warning signs: new number, hurry, money and secrecy. It wrote some words in English and the amount in digits, so the rules look for those too. One recording is not an accuracy figure. Raw replies are in `results/`.

## Try it

Needs Python 3.9 or later and a Sarvam API key.

```
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env`, put your key in it, then start the app and open http://localhost:8000:

```
python app.py
```

Press **See an example** to judge a real transcript without recording anything. Three optional steps, each paid for once:

```
python speak.py             the four voice lines in 11 languages
python make_words.py        screen words for the 12 languages without a voice
python check_languages.py   the real test in all 23 languages
```

For a live link, `render.yaml` sets the app up on Render. The key is typed into Render, never into the repo.

Or use Saaras alone, with your own recordings of the two scripts in `samples/`:

```
python hear.py samples/fake_son_kn.m4a --script samples/fake_son_kn.txt
python hear.py samples/lunch_kn.m4a --script samples/lunch_kn.txt
```

The second message is ordinary on purpose. We give Saaras a list of scam words to listen for, so we also check that it does not hear them where nobody said them. `--no-hints` runs without the list. Tests need no key: `python -m unittest discover -s tests`

The recordings are acted by the team in our own voices. No voice is cloned. We keep the audio out of this public repo, because a clean voice clip is what a scammer would want.

## Rules in code, not in prompts

- Fixed rules decide the risk. A model may explain it, but cannot lower or clear it.
- The voice can only speak four fixed lines per language. No model writes them while the app runs, and each one ends in "call Sai".
- Translation never decides. It only gives the rules a second version to read.
- It never says a message is safe. The best result is "no obvious red flags, still call family before money or an OTP".
- If it is unsure or something fails, it says why and tells Amma to call family first.
- Nothing is sent to anyone unless Amma taps.
- The recording is deleted as soon as Saaras answers. Sai's number is saved only on Amma's phone.

## Limits

It cannot prove who is calling, detect a cloned voice, stop a call or block a payment. It can miss scams, and a real son in trouble can sound the same, so the answer is always to call him. The rules have their own patterns for Kannada, English and Hindi. Every other language depends on the translation being right. One harmless sign, like "I am near the police station", is enough for "call Sai", so there will be false alarms. The test messages were written alongside the rules, so passing them is not an accuracy figure.

## Sarvam products in the code

| Product | Where | Job |
| --- | --- | --- |
| Saaras v4 | `hear.py`, called by `app.py` | Turns a voice message into text, in the language spoken |
| Mayura | `translate.py`, called by `check.py` and `app.py` | Turns a message in 11 languages into English for the rules, and into Amma's language for her |
| Sarvam-Translate | `translate.py`, `make_words.py` | The same for the other 12 languages, plus their screen words |
| Language identification | `translate.py` | Tells Hindi or Telugu typed in English letters from real English |
| Bulbul v4 Flash | `speak.py`, called by `app.py` | Speaks the verdict aloud in 11 languages |

A product is added here only once the code really calls it.
