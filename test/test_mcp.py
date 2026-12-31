#!/usr/bin/env python3
"""Integration test for kanti_mcp.py over JSON-RPC 2.0 stdio."""
import base64
import json
import subprocess
import sys


def fnv1a(data: bytes) -> int:
    s = 2166136261
    for b in data:
        s = ((s ^ b) * 16777619) & 0xFFFFFFFF
    return s


def rpc(proc, req_id, method, params=None):
    msg = {"jsonrpc": "2.0", "id": req_id, "method": method}
    if params is not None:
        msg["params"] = params
    proc.stdin.write(json.dumps(msg) + "\n")
    proc.stdin.flush()
    line = proc.stdout.readline()
    assert line, "EOF from MCP server"
    return json.loads(line)


def main():
    script = sys.argv[1]
    lib_path = sys.argv[2]
    sent_path = sys.argv[3]
    exp_path = sys.argv[4]

    proc = subprocess.Popen(
        # "-" as the library path tests the engine inside the kanti-tts package
        [sys.executable, script] + ([] if lib_path == "-" else ["--lib", lib_path]),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        # 1) initialize & tools/list
        r = rpc(proc, 1, "initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}})
        assert r["result"]["serverInfo"]["name"] == "kanti-tts-mcp"

        proc.stdin.write('{"jsonrpc":"2.0","method":"notifications/cancelled","params":{"requestId":1}}\n')

        r = rpc(proc, 2, "tools/list")
        names = {t["name"] for t in r["result"]["tools"]}
        assert {"speak", "synthesize_wav", "voice_info"} <= names

        # 2) voice_info
        r = rpc(proc, 3, "tools/call", {"name": "voice_info", "arguments": {}})
        info = json.loads(r["result"]["content"][0]["text"])
        assert info["sample_rate"] == 24000

        # 3) empty text error
        r = rpc(proc, 4, "tools/call", {"name": "synthesize_wav", "arguments": {"text": "   "}})
        assert r["result"].get("isError") is True

        # 4) 50 reference sentences
        with open(sent_path, "r", encoding="utf-8") as fs, open(exp_path, "r", encoding="utf-8") as fe:
            sentences = [l.rstrip("\r\n") for l in fs]
            expected = [tuple(map(int, l.split())) for l in fe]
        assert len(sentences) == 50 and len(expected) == 50

        for i, (text, (idx, exp_n, exp_h)) in enumerate(zip(sentences, expected), start=10):
            r = rpc(proc, i, "tools/call", {"name": "synthesize_wav", "arguments": {"text": text}})
            assert not r["result"].get("isError"), f"MCP error on line {idx}: {r}"
            payload = json.loads(r["result"]["content"][0]["text"])
            wav = base64.b64decode(payload["wav_base64"])
            assert wav[:4] == b"RIFF" and len(wav) == 44 + exp_n * 2
            assert fnv1a(wav[44:]) == exp_h, f"MCP wav mismatch line {idx}"

        print("kanti-mcp: 50 of 50 sentences match sample for sample (JSON-RPC 2.0 stdio)")
    finally:
        proc.stdin.close()
        proc.wait(timeout=5)


if __name__ == "__main__":
    main()
