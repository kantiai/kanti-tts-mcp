// Speaks 50 sentences through the server and compares every sample. usage: node test_npm.mjs COMMAND [ARGS...]
import {spawn} from "node:child_process"
import {createInterface} from "node:readline"
import {mkdtempSync, readFileSync, rmSync} from "node:fs"
import {tmpdir} from "node:os"
import {join} from "node:path"
import assert from "node:assert"

const here = import.meta.dirname
const child = spawn(process.argv[2], process.argv.slice(3), {stdio: ["pipe", "pipe", "inherit"], shell: process.platform === "win32"})
const waiting = new Map()
createInterface({input: child.stdout}).on("line", line => {
  const message = JSON.parse(line)
  waiting.get(message.id)(message)
})
let id = 0
const ask = (method, params) => new Promise(resolve => {
  waiting.set(++id, resolve)
  child.stdin.write(JSON.stringify({jsonrpc: "2.0", id, method, params}) + "\n")
})
const tool = async (name, args) => (await ask("tools/call", {name, arguments: args})).result

const hello = await ask("initialize", {protocolVersion: "2025-06-18", capabilities: {}, clientInfo: {name: "test", version: "1"}})
assert.equal(hello.result.protocolVersion, "2025-06-18")
child.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
assert.deepEqual((await ask("tools/list")).result.tools.map(t => t.name), ["speak", "synthesize_wav", "voice_info"])
assert.equal((await ask("nope")).error.code, -32601)
assert.equal((await tool("synthesize_wav", {text: "  "})).isError, true)

const read = name => readFileSync(join(here, name), "utf8").trim().split(/\r?\n/)
const want = read("expected.txt")
const dir = mkdtempSync(join(tmpdir(), "kanti-"))
let count = 0
for (const [i, line] of read("sentences.txt").entries()) {
  const file = join(dir, "a.wav")
  const info = JSON.parse((await tool("synthesize_wav", i % 2 ? {text: line} : {text: line, output_path: file})).content[0].text)
  const bytes = i % 2 ? Buffer.from(info.wav_base64, "base64") : readFileSync(file)
  let sum = 2166136261
  for (const b of bytes.subarray(44)) sum = Math.imul(sum ^ b, 16777619) >>> 0
  assert.equal(`${i + 1} ${info.samples} ${sum}`, want[i].trim())
  count++
}
assert.equal(count, 50)
rmSync(dir, {recursive: true})
child.stdin.end()
console.log("50 of 50 sentences match, sample for sample")
