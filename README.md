# Amma Shield

**Forward the scary message. Amma Shield checks it in Amma's language and brings family in before money or an OTP moves. It never says "safe".**

Built for the Sarvam Year-End Hackathon, December 25 to 30, 2026. Track: Resolution 06, Call Family More. Team: Sai and Hrishi.

## What works today

| Part | Status |
| --- | --- |
| Voice message to text with Sarvam Saaras v4 (`hear.py`) | **Works.** Real results below |
| Scam rules (`rules.py`) | **Works** on the real Kannada transcript and 21 typed messages in Kannada, English and Hindi |
| Phone screen: record, upload or paste, then a verdict (`app.py`, `web/`) | **Code ready.** Runs on your own computer. No live link yet |
| Spoken verdict, code word, family alert | Not built yet |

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

Or use Saaras alone, with your own recordings of the two scripts in `samples/`:

```
python hear.py samples/fake_son_kn.m4a --script samples/fake_son_kn.txt
python hear.py samples/lunch_kn.m4a --script samples/lunch_kn.txt
```

The second message is ordinary on purpose. We give Saaras a list of scam words to listen for, so we also check that it does not hear them where nobody said them. `--no-hints` runs without the list. Tests need no key: `python -m unittest discover -s tests`

The recordings are acted by the team in our own voices. No voice is cloned. We keep the audio out of this public repo, because a clean voice clip is what a scammer would want.

## Rules in code, not in prompts

- Fixed rules decide the risk. A model may explain it, but cannot lower or clear it.
- It never says a message is safe. The best result is "no obvious red flags, still call family before money or an OTP".
- If it is unsure or something fails, it says why and tells Amma to call family first.
- Nothing is sent to anyone unless Amma taps.
- The recording is deleted as soon as Saaras answers. Sai's number is saved only on Amma's phone.

## Limits

It cannot prove who is calling, detect a cloned voice, stop a call or block a payment. It can miss scams, and a real son in trouble can sound the same, so the answer is always to call him. The rules cover Kannada, English and Hindi so far. The test messages were written alongside the rules, so passing them is not an accuracy figure.

## Sarvam products in the code

| Product | Where | Job |
| --- | --- | --- |
| Saaras v4 | `hear.py`, called by `app.py` | Turns a voice message into text, in the language spoken |

A product is added here only once the code really calls it.
