"""Minimal Ollama client: one chat call, constrained to a JSON schema."""

from __future__ import annotations

import json
import os
import urllib.request

HOST = os.environ.get("OLLAMA_HOST_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("QURAN_RAG_MODEL", "qwen2.5:7b")
NUM_CTX = 8192


def chat(system: str, user: str, schema: dict, max_tokens: int = 350) -> dict:
    """Return the parsed JSON reply. Raises if the prompt overflowed or the reply was cut off."""
    body = {
        "model": MODEL,
        "stream": False,
        "format": schema,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "options": {"temperature": 0, "seed": 7, "num_ctx": NUM_CTX, "num_predict": max_tokens},
    }
    req = urllib.request.Request(f"{HOST}/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        reply = json.load(resp)
    if reply.get("prompt_eval_count", 0) + max_tokens > NUM_CTX:
        raise RuntimeError("prompt too long for the context window")
    if reply.get("done_reason") == "length":
        raise RuntimeError("reply hit the token limit")
    return json.loads(reply["message"]["content"])
