# Amma Shield

**Forward the scary message. Amma Shield checks it in Amma's language and brings family in before money or an OTP moves. It never says "safe".**

Built for the Sarvam Year-End Hackathon, December 25 to 30, 2026. Track: Resolution 06, Call Family More. Team: Sai and Hrishi.

## What works today

| Part | Status |
| --- | --- |
| Voice message to text with Sarvam Saaras v4 (`hear.py`) | **Code ready.** Results below |
| Scam rules (`checker.py`) | Fixed rules, tested on typed text. Not connected to voice yet |
| Demo screens | **Simulated.** They do not listen and do not call Sarvam |
| Spoken verdict, code word, family alert | Not built yet |

## Saaras results

Not run yet. Every real run saves its reply in `results/`, including the words it got wrong.

## Try it

Needs Python 3.9 or later and a Sarvam API key.

```
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env`, put your key in it, then:

```
python hear.py samples/fake_son_kn.m4a --script samples/fake_son_kn.txt
python hear.py samples/lunch_kn.m4a --script samples/lunch_kn.txt
```

The second message is ordinary on purpose. We give Saaras a list of scam words to listen for, so we also check that it does not hear them where nobody said them. `--no-hints` runs without the list. Tests need no key: `python -m unittest discover -s tests`

The recordings are acted by the team in our own voices. No voice is cloned.

## Rules in code, not in prompts

- Fixed rules decide the risk. A model may explain it, but cannot lower or clear it.
- It never says a message is safe. The best result is "no obvious red flags, still call family before money or an OTP".
- If it is unsure or something fails, it says why and tells Amma to call family first.
- Nothing is sent to anyone unless Amma taps.

## Limits

It cannot prove who is calling, detect a cloned voice, stop a call or block a payment. It can miss scams.

## Sarvam products in the code

| Product | Where | Job |
| --- | --- | --- |
| Saaras v4 | `hear.py` | Turns a voice message into text, in the language spoken |

A product is added here only once the code really calls it.
