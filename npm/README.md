# kanti-tts-mcp

**Your AI assistant, out loud.** This MCP server lets Claude, Cursor, VS Code and other assistants say things through your speakers, or save them as a WAV. A small English voice (254 KB) does it on your computer: no API key, no account and no cloud.

[![Type a sentence and hear it made in your browser](https://raw.githubusercontent.com/kantiai/kanti-tts/main/assets/card.png)](https://kantiai.com/?utm_source=npm-mcp&utm_medium=listing)

[Hear it at kantiai.com](https://kantiai.com/?utm_source=npm-mcp&utm_medium=listing) · [All toolkits](https://github.com/kantiai/kanti-sdk) · [A voice of your own](https://kantiai.com/for-products/)

## Install

Claude Code:

```sh
claude mcp add kanti-tts -- npx -y kanti-tts-mcp
```

Claude Desktop, Cursor and others, in the MCP settings:

```json
{
  "mcpServers": {
    "kanti-tts": { "command": "npx", "args": ["-y", "kanti-tts-mcp"] }
  }
}
```

Then ask: "Say out loud when the tests are done."

It needs Node 18 or later. On Linux it plays through `aplay`. There is a Python version too: `uvx kanti-tts-mcp`.

## Tools

- `speak(text, seed?)` says the text through your speakers.
- `synthesize_wav(text, output_path?, seed?)` saves a 24 kHz mono WAV, or returns it as base64.
- `voice_info()` returns the voice name, version, sample rate and default seed.

The voice speaks English only. Apache-2.0 for the code and the voice.
