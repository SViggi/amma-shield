# Notes for the Sarvam team

Things we ran into while building. Each one really happened to us.

## Saaras v4: 30 seconds is short for a WhatsApp voice note (December 27, 2026)

- **What happened:** our first tests through the web page got HTTP 400, "Audio duration exceeds the maximum limit of 30 seconds".
- **What we did:** the page turns the sound into a 16 kHz mono WAV, the server cuts it at quiet moments into parts under 29 seconds, and the parts go to Saaras at the same time.
- **What would help:** a longer limit on the REST endpoint, or a ready-made way in the SDK to split long audio. The error itself was clear and pointed us to the batch API.
- **Request IDs:** `20261227_3826e649-45bd-4987-b04e-bc6df8fa0860`, `20261227_965e1be0-12ef-4472-a046-ab4f69c34603`

## Mayura: "reached the office" became "on the road" in four languages (December 27, 2026)

These sentences came from Saaras v4 in `codemix` mode, so "office" was in English letters inside the sentence. We sent them to `mayura:v1` with the default mode, into English:

| Language | We sent | Mayura returned |
| --- | --- | --- |
| Telugu | నేను office-కి చేరుకున్నాను. | I'm already on the road. |
| Malayalam | ഞാൻ office-ൽ എത്തി. | I'm already on the road. |
| Bengali | আমি office-এ পৌঁছে গেছি। | I'm already on the road. |
| Odia | ମୁଁ office-ରେ ପହଞ୍ଚିଗଲି। | I'm already on the road. |

Marathi and Gujarati gave "reached the office" for the same meaning, so it may be about an English word with a native ending. Punjabi also turned "my phone is broken" into "I had a bad experience". The full texts are in `results/languages.json`.

- **What would help:** a note in the docs on which Saaras mode works best as input for Mayura.

## What went well

One script, two messages, 23 languages: every real call answered, with no failures. Saaras kept the amount, the hurry and the "don't tell dad" in all 11 languages where Bulbul spoke the message.
