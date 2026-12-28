#!/usr/bin/env python3
"""
ollama_adapter.py — Minimaler HTTP-Adapter für Ollama als modell_fn.
Erfüllt die Signatur: modell_fn(prompt: str) -> str

Behandelt deterministisch:
  - Reguläre Antwort -> Text-String
  - Timeout / Verbindungsfehler -> ValueError (als ZTI-Interferenz)
  - Leere Antwort / ungültiges JSON -> ValueError
"""

import json
import urllib.request
import urllib.error
from typing import Callable

DEFAULT_OLLAMA_URL = "http://localhost:11434/api/chat"
DEFAULT_MODEL = "phi3:3.8b"
DEFAULT_TIMEOUT = 30


def make_ollama_fn(
    url: str = DEFAULT_OLLAMA_URL,
    model: str = DEFAULT_MODEL,
    timeout: int = DEFAULT_TIMEOUT
) -> Callable[[str], str]:
    """Erzeugt eine modell_fn(prompt: str) -> str für die ZTI-Kette."""
    
    def ollama_fn(prompt: str) -> str:
        prompt_clean = prompt.strip()
        if not prompt_clean:
            return ""

        payload = json.dumps({
            "model": model,
            "messages": [{"role": "user", "content": prompt_clean}],
            "stream": False
        }).encode("utf-8")

        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"}
        )

        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                msg = data.get("message", {}).get("content", "").strip()
                if not msg:
                    return ""
                return msg
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise ConnectionError(f"Ollama-Verbindungsfehler ({url}): {e}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Ollama lieferte ungültiges JSON: {e}")

    return ollama_fn
