# kanti-tts-mcp

**A small English voice that speaks offline, 254 KB.** This MCP server lets Claude, Cursor, VS Code and other AI assistants say things out loud on your computer or save them as a WAV. Text to speech (TTS) with no API key, no account and no cloud.

[Hear it at kantiai.com](https://kantiai.com/?utm_source=mcp&utm_medium=listing) · [All toolkits](https://github.com/kantiai/kanti-sdk) · [A voice of your own](https://kantiai.com/for-products/)

## Install

| Your assistant | One step |
|---|---|
| Claude Desktop | [Download Kanti Voice](https://github.com/kantiai/kanti-tts-mcp/releases/download/desktop-1.0.1/kanti-voice-1.0.1.mcpb) and open the file |
| Cursor | [Add to Cursor](https://cursor.com/en/install-mcp?name=kanti-tts&config=eyJjb21tYW5kIjogIm5weCIsICJhcmdzIjogWyIteSIsICJrYW50aS10dHMtbWNwIl19) |
| VS Code | [Add to VS Code](https://insiders.vscode.dev/redirect/mcp/install?name=kanti-tts&config=%7B%22command%22%3A%22npx%22%2C%22args%22%3A%5B%22-y%22%2C%22kanti-tts-mcp%22%5D%7D) |
| Claude Code | `claude mcp add kanti-tts -- npx -y kanti-tts-mcp` |
| Gemini CLI | `gemini extensions install https://github.com/kantiai/kanti-tts-mcp` |
| Codex | `codex mcp add kanti-tts -- npx -y kanti-tts-mcp` |

All of these except Claude Desktop need Node 18 or later. For other assistants add this to the MCP settings:

```json
{
  "mcpServers": {
    "kanti-tts": { "command": "npx", "args": ["-y", "kanti-tts-mcp"] }
  }
}
```

With [uv](https://docs.astral.sh/uv/) instead of Node, add this to the MCP settings of your assistant:

```json
{
  "mcpServers": {
    "kanti-tts": { "command": "uvx", "args": ["kanti-tts-mcp"] }
  }
}
```

In Claude Code, run `claude mcp add kanti-tts -- uvx kanti-tts-mcp`.

Without uv, run `pip install kanti-tts-mcp` and use `kanti-tts-mcp` as the command. It needs Python 3.10 or later on macOS, Linux or Windows.

In Claude Code you can also add it as a plugin: `/plugin marketplace add kantiai/claude-plugins`, then `/plugin install kanti-voice@kantiai`.

Then ask: "Say out loud when the tests are done."

## Tools

- `speak(text, seed?, dry_run?)` says the text through your speakers (`afplay` on a Mac, `aplay` on Linux, or Windows sound).
- `synthesize_wav(text, output_path?, seed?)` writes a 24 kHz mono WAV, or returns it as base64.
- `voice_info()` returns the voice name, version, sample rate (`24000`) and default seed.

The voice speaks English only.

## Build from source and test

```sh
git clone https://github.com/kantiai/kanti-tts-mcp
cd kanti-tts-mcp
pip install .
python test/test_mcp.py kanti_mcp.py - test/sentences.txt test/expected.txt
```

The test speaks 50 sentences and compares every sample. The C source of the engine and the voice is in [kanti-tts](https://github.com/kantiai/kanti-tts).

## On Glama

[![kanti-tts-mcp on Glama](https://glama.ai/mcp/servers/kantiai/kanti-tts-mcp/badges/score.svg)](https://glama.ai/mcp/servers/kantiai/kanti-tts-mcp)

On [its Glama page](https://glama.ai/mcp/servers/kantiai/kanti-tts-mcp) you can read what each tool does, see its quality score and try the server in the MCP Inspector before you install it.

## Licence

Apache-2.0. Keep `LICENSE`, `NOTICE`, and `CMUDICT-LICENSE` with every distribution.

<!-- mcp-name: io.github.kantiai/kanti-tts -->
