from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
import yaml
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

import drex_api
from provider.drex import DrexProvider
from tools.choose import ChooseTool
from tools.yes_no import YesNoTool


@pytest.fixture
def api(monkeypatch):
    """Record requests; answer each with the next queued httpx.Response."""
    api = SimpleNamespace(calls=[], replies=[])

    def request(method, url, **kwargs):
        api.calls.append({"method": method, "url": url, **kwargs})
        return api.replies.pop(0)

    monkeypatch.setattr(drex_api.httpx, "request", request)
    return api


def answer(**fields):
    return httpx.Response(200, json={"model": "drex-max-v1.2", "answers": {"q": fields}})


def outputs(tool, parameters):
    """Map each variable message to its value; text messages under "text"."""
    result = {}
    for message in tool.from_credentials({"api_key": "nace_sk_test"}).invoke(parameters):
        if message.type == message.MessageType.VARIABLE:
            result[message.message.variable_name] = message.message.variable_value
        else:
            result["text"] = message.message.text
    return result


@pytest.mark.parametrize(("probability", "expected"), [(0.8, "yes"), (0.5, "yes"), (0.2, "no")])
def test_yes_no(api, probability, expected):
    api.replies.append(answer(type="noul", noul=probability, confidence=0.9))
    result = outputs(YesNoTool, {"state": "Refund me now", "question": "Is it a refund request?"})

    assert result == {"answer": expected, "probability": probability, "text": expected}
    assert api.calls[0]["json"] == {
        "model": "drex-latest",
        "state": "Refund me now",
        "questions": {"q": {"type": "noul", "instructions": "Is it a refund request?"}},
    }


def test_choose(api):
    probabilities = {"Billing": 0.9, "Shipping": 0.1}
    api.replies.append(
        answer(type="choice", choice="Billing", confidence=0.8, probabilities=probabilities)
    )
    result = outputs(
        ChooseTool,
        {"state": "Charged twice", "question": "Which team?", "options": " Billing\n\nShipping \n"},
    )

    assert result == {
        "choice": "Billing",
        "confidence": 0.8,
        "probabilities": probabilities,
        "text": "Billing",
    }
    assert api.calls[0]["json"]["questions"]["q"] == {
        "type": "choice",
        "instructions": "Which team?",
        "criteria": {"Billing": None, "Shipping": None},
    }


def test_choose_needs_two_options(api):
    with pytest.raises(ValueError, match="at least two"):
        outputs(ChooseTool, {"state": "s", "question": "q", "options": "Billing\nBilling"})
    assert api.calls == []


def test_client_header_names_this_package(api):
    manifest = yaml.safe_load((Path(__file__).parents[1] / "manifest.yaml").read_text())
    api.replies.append(answer(type="noul", noul=0.9, confidence=0.9))
    outputs(YesNoTool, {"state": "s", "question": "q"})

    client = f"{manifest['name']}/{manifest['version']}"
    assert client == "drex-dify-tools/" + manifest["version"]
    headers = api.calls[0]["headers"]
    assert headers["X-Nace-Client"] == headers["User-Agent"] == client
    assert headers["Authorization"] == "Bearer nace_sk_test"


def test_drex_error_message_reaches_the_user(api):
    api.replies.append(httpx.Response(402, json={"error": {"message": "Add credit"}}))
    with pytest.raises(drex_api.DrexError, match="Drex HTTP 402: Add credit"):
        outputs(YesNoTool, {"state": "s", "question": "q"})


def test_validate_credentials(api):
    provider = DrexProvider()
    api.replies.append(httpx.Response(200, json={"models": []}))
    provider._validate_credentials({"api_key": "nace_sk_test"})
    assert api.calls[0]["method"] == "GET" and api.calls[0]["url"].endswith("/v1/models")

    api.replies.append(httpx.Response(401, json={"error": {"message": "Invalid API key"}}))
    with pytest.raises(ToolProviderCredentialValidationError, match="401"):
        provider._validate_credentials({"api_key": "bad"})
