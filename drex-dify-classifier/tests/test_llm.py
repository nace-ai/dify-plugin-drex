import json
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
import yaml
from dify_plugin.entities.model import AIModelEntity
from dify_plugin.entities.model.message import (
    AssistantPromptMessage,
    SystemPromptMessage,
    UserPromptMessage,
)
from dify_plugin.errors.model import (
    CredentialsValidateFailedError,
    InvokeAuthorizationError,
    InvokeBadRequestError,
    InvokeConnectionError,
    InvokeRateLimitError,
    InvokeServerUnavailableError,
)

from models.llm import llm

ROOT = Path(__file__).parents[1]

# Verbatim from graphon 0.9.0, nodes/question_classifier/template_prompts.py.
SYSTEM = "\n### Job Description',\nYou are a text classification engine that analyzes text data and assigns categories based on user input or automatically determined categories.\n### Task\nYour task is to assign one categories ONLY to the input text and only one category may be assigned returned in the output.\nAdditionally, you need to extract the key words from the text that are related to the classification.\n### Format\nThe input text is in the variable input_text. Categories are specified as a category list with two filed category_id and category_name in the variable categories. Classification instructions may be included to improve the classification accuracy.\n### Constraint\nDO NOT include anything other than the JSON array in your response.\n### Memory\nHere are the chat histories between human and assistant, inside <histories></histories> XML tags.\n<histories>\n{histories}\n</histories>\n"
USER_3 = '\n    {{"input_text": ["{input_text}"],\n    "categories": {categories},\n    "classification_instructions": ["{classification_instructions}"]}}\n'
CATEGORIES = [
    {"category_id": "1", "category_name": "Refund"},
    {"category_id": "2", "category_name": "Card arrival"},
]


def prompt(query="Where is my card?", instruction="", history="", categories=CATEGORIES):
    return [
        SystemPromptMessage(content=SYSTEM.format(histories=history)),
        UserPromptMessage(content="example 1"),
        AssistantPromptMessage(content="answer 1"),
        UserPromptMessage(content="example 2"),
        AssistantPromptMessage(content="answer 2"),
        UserPromptMessage(
            content=USER_3.format(
                input_text=query,
                categories=json.dumps(categories, ensure_ascii=False),
                classification_instructions=instruction,
            )
        ),
    ]


def schemas():
    return [
        AIModelEntity.model_validate(yaml.safe_load(path.read_text()))
        for path in sorted((ROOT / "models/llm").glob("*.yaml"))
        if path.name != "_position.yaml"
    ]


@pytest.fixture
def model():
    return llm.DrexLargeLanguageModel(schemas())


@pytest.fixture
def api(monkeypatch):
    """Record requests; answer each with the next queued httpx.Response."""
    api = SimpleNamespace(calls=[], replies=[])

    def request(method, url, **kwargs):
        api.calls.append({"method": method, "url": url, **kwargs})
        return api.replies.pop(0)

    monkeypatch.setattr(llm.httpx, "request", request)
    return api


def answer(choice):
    body = {
        "model": "drex-max-v2",
        "answers": {"category": {"type": "choice", "choice": choice, "confidence": 0.9}},
        "usage": {"input_tokens": 100, "output_tokens": 7},
    }
    return httpx.Response(200, json=body)


def invoke(model, messages, name=llm.MODEL):
    chunks = list(model.invoke(name, {"api_key": "nace_sk_test"}, messages, {}, stream=True))
    assert len(chunks) == 1
    return chunks[0]


def test_classifies_with_one_choice_question(model, api):
    api.replies.append(answer("2"))
    chunk = invoke(model, prompt(instruction="Use the customer's intent", history="Human: hi"))

    assert json.loads(chunk.delta.message.content) == {
        "category_id": "2",
        "category_name": "Card arrival",
    }
    usage = chunk.delta.usage
    assert (usage.prompt_tokens, usage.completion_tokens) == (100, 7)
    assert usage.total_price == Decimal("0.000004")
    [call] = api.calls
    assert (call["method"], call["url"]) == ("POST", "https://console.nace.ai/v1/systemone")
    assert call["json"] == {
        "model": "drex-latest",
        "state": {"query": "Where is my card?", "conversation": "Human: hi"},
        "questions": {
            "category": {
                "type": "choice",
                "instructions": "Which category does state.query belong to?\n"
                "Classification instructions: Use the customer's intent",
                "criteria": {"1": "Refund", "2": "Card arrival"},
            }
        },
    }


def test_drex_latest_is_offered_first_and_drex_max_v1_2_stays_a_pin():
    position = yaml.safe_load((ROOT / "models/llm/_position.yaml").read_text())
    assert llm.MODEL == "drex-latest"
    assert position == ["drex-latest", "drex-max-v1.2"]
    assert sorted(s.model for s in schemas()) == sorted(position)


def test_a_workflow_saved_with_drex_max_v1_2_still_sends_it(model, api):
    api.replies.append(answer("1"))
    invoke(model, prompt(), name="drex-max-v1.2")
    assert api.calls[0]["json"]["model"] == "drex-max-v1.2"


def test_client_header_names_this_package(model, api):
    manifest = yaml.safe_load((ROOT / "manifest.yaml").read_text())
    api.replies.append(answer("1"))
    invoke(model, prompt())

    client = f"{manifest['name']}/{manifest['version']}"
    assert client == "drex-dify-classifier/" + manifest["version"]
    assert api.calls[0]["headers"]["X-Nace-Client"] == client
    assert api.calls[0]["headers"]["User-Agent"] == client
    assert api.calls[0]["headers"]["Authorization"] == "Bearer nace_sk_test"


def test_raw_text_fields_round_trip():
    query = 'He said "refund" \\ C:\\tmp\n"], not a boundary'
    instruction = 'Prefer "Refund" when money is mentioned'
    categories = [{"category_id": "a", "category_name": '退款 "money back"'}, *CATEGORIES]

    assert llm.parse_classifier_prompt(prompt(query, instruction, "", categories)) == (
        query,
        "",
        instruction,
        {"a": '退款 "money back"', "1": "Refund", "2": "Card arrival"},
    )


def test_single_category_needs_no_call(model, api):
    chunk = invoke(model, prompt(categories=CATEGORIES[:1]))

    assert json.loads(chunk.delta.message.content)["category_id"] == "1"
    assert api.calls == []


@pytest.mark.parametrize(
    "messages", [[UserPromptMessage(content="Write me a poem")], prompt(categories=[])]
)
def test_other_prompts_are_refused(model, api, messages):
    with pytest.raises(InvokeBadRequestError, match="Question Classifier"):
        invoke(model, messages)
    assert api.calls == []


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (401, InvokeAuthorizationError),
        (402, InvokeBadRequestError),
        (422, InvokeBadRequestError),
        (429, InvokeRateLimitError),
        (529, InvokeServerUnavailableError),
    ],
)
def test_http_errors(model, api, status, error):
    api.replies.append(httpx.Response(status, json={"error": {"message": "Drex says no"}}))
    with pytest.raises(error):
        invoke(model, prompt())


def test_out_of_credit_message_reaches_the_user(model, api):
    api.replies.append(httpx.Response(402, json={"error": {"message": "Add credit"}}))
    with pytest.raises(InvokeBadRequestError, match="Drex HTTP 402: Add credit"):
        invoke(model, prompt())


def test_network_failure_is_a_connection_error(model, monkeypatch):
    def fail(*args, **kwargs):
        raise httpx.ConnectTimeout("timed out")

    monkeypatch.setattr(llm.httpx, "request", fail)
    with pytest.raises(InvokeConnectionError):
        invoke(model, prompt())


def test_unknown_category_is_an_error(model, api):
    api.replies.append(answer("9"))
    with pytest.raises(InvokeServerUnavailableError, match="unknown category"):
        invoke(model, prompt())


def test_validate_credentials(model, api):
    api.replies.append(httpx.Response(200, json={"models": []}))
    model.validate_credentials(llm.MODEL, {"api_key": "nace_sk_test"})
    assert api.calls[0]["method"] == "GET" and api.calls[0]["url"].endswith("/v1/models")

    api.replies.append(httpx.Response(401, json={"error": {"message": "Invalid API key"}}))
    with pytest.raises(CredentialsValidateFailedError, match="401"):
        model.validate_credentials(llm.MODEL, {"api_key": "bad"})
