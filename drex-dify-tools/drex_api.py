"""The one Drex call both tools make."""

from pathlib import Path

import httpx
import yaml

BASE_URL = "https://console.nace.ai/v1"
_manifest = yaml.safe_load((Path(__file__).parent / "manifest.yaml").read_text())
CLIENT = f"{_manifest['name']}/{_manifest['version']}"


class DrexError(Exception):
    pass


def call(method: str, path: str, api_key: str, body: dict | None = None) -> dict:
    headers = {"Authorization": f"Bearer {api_key}", "X-Nace-Client": CLIENT, "User-Agent": CLIENT}
    response = httpx.request(method, BASE_URL + path, json=body, headers=headers, timeout=30)
    if response.status_code == 200:
        return response.json()
    try:
        message = response.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        message = response.reason_phrase
    raise DrexError(f"Drex HTTP {response.status_code}: {message}")


def ask(api_key: str, state: str, question: dict) -> dict:
    """Ask one question about the state and return Drex's answer to it."""
    body = {"model": "drex-latest", "state": state, "questions": {"q": question}}
    result = call("POST", "/systemone", api_key, body)
    return result["answers"]["q"]
