# Notes for the Sarvam team

Things we ran into while building. Each one really happened to us.

## Saaras v4: browser recordings are refused with a confusing message (December 27, 2026)

- **What we did:** recorded speech in Chrome with `MediaRecorder` (WebM/Opus) and sent it to the speech-to-text REST endpoint.
- **What happened:** HTTP 400, "Audio duration exceeds the maximum limit of 30 seconds". The recorder in our page stops itself at 28 seconds.
- **Likely cause:** Chrome writes no duration into a recording's header, so the length probably reads as unknown. We have not confirmed how Saaras measures it.
- **What worked:** decoding the sound in the browser and sending a 16 kHz mono WAV.
- **What would help:** measuring the decoded audio, or an error that says "could not read the audio length", or a line in the docs for browser recordings.
- **Request IDs:** `20261227_3826e649-45bd-4987-b04e-bc6df8fa0860`, `20261227_965e1be0-12ef-4472-a046-ab4f69c34603`
