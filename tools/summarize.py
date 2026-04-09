"""Summarization tool for the Smart Local File Assistant.

Follows the no-raise contract: every error condition is caught internally
and returned as a descriptive string.
"""

import requests


_OLLAMA_URL = "http://localhost:11434/api/generate"
_MODEL = "llama3.2:3b"


def summarize_text(content: str) -> str:
    """Summarize content using the local Ollama qwen3:4b model.

    Returns a concise summary string on success, or an error string if:
    - content is empty
    - the Ollama service is unreachable or times out
    """
    if not content:
        return "Error: no content to summarize"

    payload = {
        "model": _MODEL,
        "prompt": f"Summarize the following text concisely:\n\n{content}",
        "stream": False,
    }

    try:
        response = requests.post(_OLLAMA_URL, json=payload, timeout=60)
        response.raise_for_status()
        data = response.json()
        return data["response"]
    except (requests.ConnectionError, requests.Timeout):
        return "Error: Ollama service could not be reached"
    except Exception as exc:
        return f"Error: summarization failed: {exc}"
