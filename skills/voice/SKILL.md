---
name: voice
description: Speak out loud on the user's computer with the offline Kanti voice, or save speech as a WAV file. Use when the user asks to hear something, to be told out loud when a task is done, or to turn text into speech.
---

# Speak out loud

Use the `speak` tool of the `kanti-tts` server to say a sentence through the speakers. Use `synthesize_wav` with `output_path` when the user wants a file.

- Speak only when the user asked for it, in this request or earlier in the session ("tell me out loud when the tests are done").
- Keep it to one or two short sentences. Say the result first: "All 212 tests pass." or "The build failed in the login test."
- Say what a person can hear. Leave out paths, code, links and symbols, and put them in the written answer.
- The voice speaks English only.
- If `speak` fails because no player is found (on Linux it needs `aplay`), say so in text and offer a WAV file.


