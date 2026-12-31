#!/usr/bin/env python3
"""MCP (Model Context Protocol) stdio server for Kanti Tiny TTS.
Uses the Python standard library and the engine in the kanti-tts package.
With --lib or KANTI_LIB it uses a libkanti shared library instead.
"""
from __future__ import annotations

import argparse
import base64
import ctypes
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SAMPLE_RATE = 24000
DEFAULT_SEED = 0x5EED1234
PROTOCOL_VERSION = "2024-11-05"


def find_libkanti() -> str:
    env_path = os.environ.get("KANTI_LIB")
    if env_path and os.path.exists(env_path):
        return env_path
    here = Path(__file__).resolve().parent
    candidates = [
        here.parent / "c" / "build" / "libkanti.dylib",
        here.parent / "c" / "build" / "libkanti.so",
        Path("/usr/local/lib/libkanti.dylib"),
        Path("/usr/local/lib/libkanti.so.1"),
        Path("/usr/local/lib/libkanti.so"),
    ]
    for p in candidates:
        if p.exists():
            return str(p)
    return "libkanti.so.1" if sys.platform.startswith("linux") else "libkanti.dylib"


class KantiLib:
    def __init__(self, lib_path: str):
        self.lib = ctypes.CDLL(lib_path)
        self.lib.kanti_version.restype = ctypes.c_char_p
        self.lib.kanti_init.restype = ctypes.c_int
        self.lib.kanti_strerror.argtypes = [ctypes.c_int]
        self.lib.kanti_strerror.restype = ctypes.c_char_p
        self.lib.kanti_wav.argtypes = [
            ctypes.c_char_p,
            ctypes.c_uint32,
            ctypes.POINTER(ctypes.POINTER(ctypes.c_uint8)),
            ctypes.POINTER(ctypes.c_size_t),
        ]
        self.lib.kanti_wav.restype = ctypes.c_int
        self.lib.kanti_free.argtypes = [ctypes.c_void_p]
        self.lib.kanti_init()
        self.version = self.lib.kanti_version().decode("utf-8")

    def wav(self, text: str, seed: int = DEFAULT_SEED) -> bytes:
        if not text or not text.strip():
            raise ValueError("text must not be empty")
        out_ptr = ctypes.POINTER(ctypes.c_uint8)()
        out_len = ctypes.c_size_t(0)
        err = self.lib.kanti_wav(
            text.encode("utf-8"),
            ctypes.c_uint32(seed),
            ctypes.byref(out_ptr),
            ctypes.byref(out_len),
        )
        if err != 0:
            msg = self.lib.kanti_strerror(err).decode("utf-8")
            raise RuntimeError(f"kanti error {err}: {msg}")
        try:
            return ctypes.string_at(out_ptr, out_len.value)
        finally:
            self.lib.kanti_free(out_ptr)


class KantiPackage:
    """The engine and voice inside the kanti-tts package from PyPI."""

    def __init__(self):
        import kanti_tts
        from importlib.metadata import version

        self.voice = kanti_tts
        self.version = version("kanti-tts")

    def wav(self, text: str, seed: int = DEFAULT_SEED) -> bytes:
        if not text or not text.strip():
            raise ValueError("text must not be empty")
        out = io.BytesIO()
        self.voice.write_wav(out, text, seed)
        return out.getvalue()


def open_engine(lib_path: str | None):
    if lib_path or os.environ.get("KANTI_LIB"):
        return KantiLib(lib_path or find_libkanti())
    try:
        return KantiPackage()
    except ImportError:
        return KantiLib(find_libkanti())


def play_wav_bytes(wav_bytes: bytes) -> str:
    if sys.platform == "win32":
        import winsound

        winsound.PlaySound(wav_bytes, winsound.SND_MEMORY)
        return "winsound"
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(wav_bytes)
        tmp = f.name
    try:
        for cmd in (["afplay", tmp], ["paplay", tmp], ["aplay", "-q", tmp]):
            if shutil.which(cmd[0]):
                subprocess.run(cmd, check=True)
                return cmd[0]
        return "none"
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass


TOOLS = [
    {
        "name": "speak",
        "description": "Say English text out loud on this computer. Works offline with the Kanti Tiny voice.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "English text to speak."},
                "seed": {"type": "integer", "description": "Optional deterministic seed (default 1592594996)."},
                "dry_run": {"type": "boolean", "description": "If true, synthesize without audio playback."},
            },
            "required": ["text"],
        },
    },
    {
        "name": "synthesize_wav",
        "description": "Turn English text into speech and save it as a 24 kHz mono WAV file, or return the WAV as base64.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "English text to synthesize."},
                "output_path": {"type": "string", "description": "Optional file path to save the WAV."},
                "seed": {"type": "integer", "description": "Optional deterministic seed (default 1592594996)."},
            },
            "required": ["text"],
        },
    },
    {
        "name": "voice_info",
        "description": "Return Kanti Tiny voice metadata (sample rate, version, default seed).",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def send_msg(msg: dict):
    sys.stdout.write(json.dumps(msg, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def handle_request(engine: "KantiLib | KantiPackage", req: dict) -> dict | None:
    req_id = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}

    if "id" not in req:  # a notification gets no answer
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "kanti-tts-mcp", "version": engine.version},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "voice_info":
                info = {
                    "voice": "Kanti Tiny",
                    "package": "kanti-tts",
                    "sample_rate": SAMPLE_RATE,
                    "default_seed": DEFAULT_SEED,
                    "version": engine.version,
                }
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"content": [{"type": "text", "text": json.dumps(info)}]},
                }
            if name == "speak":
                text = args.get("text", "")
                seed = int(args.get("seed", DEFAULT_SEED))
                dry_run = bool(args.get("dry_run", False))
                wav = engine.wav(text, seed)
                samples = (len(wav) - 44) // 2
                player = "dry_run" if dry_run else play_wav_bytes(wav)
                summary = json.dumps({
                    "samples": samples,
                    "duration_seconds": round(samples / SAMPLE_RATE, 3),
                    "player": player,
                })
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"content": [{"type": "text", "text": summary}]},
                }
            if name == "synthesize_wav":
                text = args.get("text", "")
                seed = int(args.get("seed", DEFAULT_SEED))
                output_path = args.get("output_path")
                wav = engine.wav(text, seed)
                samples = (len(wav) - 44) // 2
                if output_path:
                    part = output_path + ".part"
                    with open(part, "wb") as f:
                        f.write(wav)
                    os.replace(part, output_path)
                    payload = {"output_path": output_path, "samples": samples, "bytes": len(wav)}
                else:
                    payload = {
                        "samples": samples,
                        "sample_rate": SAMPLE_RATE,
                        "wav_base64": base64.b64encode(wav).decode("ascii"),
                    }
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"content": [{"type": "text", "text": json.dumps(payload)}]},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"unknown tool: {name}"},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "isError": True,
                    "content": [{"type": "text", "text": str(exc)}],
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"method not found: {method}"},
    }


def main():
    parser = argparse.ArgumentParser(description="Kanti Tiny MCP stdio server")
    parser.add_argument("--lib", default=None, help="Path to libkanti shared library")
    args = parser.parse_args()

    engine = open_engine(args.lib)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        resp = handle_request(engine, req)
        if resp is not None:
            send_msg(resp)


if __name__ == "__main__":
    main()
