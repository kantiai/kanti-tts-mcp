#!/usr/bin/env node
// MCP server on standard input and output. The voice comes from the kanti-tts package.
import {randomUUID} from "node:crypto"
import {rename, unlink, writeFile} from "node:fs/promises"
import {createInterface} from "node:readline"
import {say, speak, wav, sampleRate} from "kanti-tts"

const VERSION = "1.0.1"
const DEFAULT_SEED = 0x5eed1234
const PROTOCOLS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]
const text = {type: "string", description: "English text to speak."}
const seed = {type: "integer", minimum: 0, maximum: 0xffffffff, description: "The same number gives the same sound every time (default 1592594996)."}

const TOOLS = [
  {
    name: "speak",
    description: "Say English text out loud on this computer. Works offline with the Kanti voice.",
    inputSchema: {type: "object", properties: {text, seed}, required: ["text"]},
  },
  {
    name: "synthesize_wav",
    description: "Turn English text into speech and save it as a 24 kHz mono WAV file, or return the WAV as base64 when no path is given.",
    inputSchema: {
      type: "object",
      properties: {text, output_path: {type: "string", description: "Where to save the WAV file."}, seed},
      required: ["text"],
    },
  },
  {
    name: "voice_info",
    description: "Return the voice name, version, sample rate and default seed.",
    inputSchema: {type: "object", properties: {}},
  },
]

async function save(path, bytes) {
  const part = `${path}.${randomUUID()}.part`
  try {
    await writeFile(part, bytes, {flag: "wx"})
    await rename(part, path)
  } catch (err) {
    await unlink(part).catch(() => {})
    throw err
  }
}

async function call(name, args) {
  if (name === "voice_info")
    return {voice: "Kanti Tiny", package: "kanti-tts-mcp", sample_rate: sampleRate, default_seed: DEFAULT_SEED, version: VERSION}
  const number = args.seed ?? DEFAULT_SEED
  if (name === "speak") {
    await speak(args.text, number)
    return {spoken: args.text}
  }
  const samples = await say(args.text, number)
  const bytes = wav(samples)
  const info = {samples: samples.length, duration_seconds: Math.round(samples.length / sampleRate * 1000) / 1000}
  if (args.output_path) {
    await save(args.output_path, bytes)
    return {output_path: args.output_path, bytes: bytes.length, ...info}
  }
  return {...info, sample_rate: sampleRate, wav_base64: Buffer.from(bytes).toString("base64")}
}

async function answer({method, params = {}}) {
  if (method === "ping") return {}
  if (method === "initialize") return {
    protocolVersion: PROTOCOLS.includes(params.protocolVersion) ? params.protocolVersion : PROTOCOLS[0],
    capabilities: {tools: {}},
    serverInfo: {name: "kanti-tts-mcp", title: "Kanti TTS", version: VERSION},
  }
  if (method === "tools/list") return {tools: TOOLS}
  if (method === "tools/call") {
    if (!TOOLS.some(tool => tool.name === params.name)) throw {code: -32602, message: `Unknown tool: ${params.name}`}
    try {
      return {content: [{type: "text", text: JSON.stringify(await call(params.name, params.arguments ?? {}))}]}
    } catch (err) {
      return {isError: true, content: [{type: "text", text: err.message}]}
    }
  }
  throw {code: -32601, message: `Method not found: ${method}`}
}

const send = message => process.stdout.write(JSON.stringify({jsonrpc: "2.0", ...message}) + "\n")

for await (const line of createInterface({input: process.stdin})) {
  if (!line.trim()) continue
  let request
  try {
    request = JSON.parse(line)
  } catch {
    send({id: null, error: {code: -32700, message: "Parse error"}})
    continue
  }
  if (request?.id === undefined) continue // a notification gets no answer
  answer(request).then(
    result => send({id: request.id, result}),
    err => send({id: request.id, error: {code: err.code ?? -32603, message: err.message}}),
  )
}
