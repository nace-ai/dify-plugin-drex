"""Drex behind Dify's Question Classifier node.

The node renders Graphon's fixed Chat template and reads the reply as
{"category_id", "category_name"}. This recovers the query, history, instruction
and categories from that template and asks Drex one choice question.
"""

import json
from pathlib import Path

import httpx
import yaml
from dify_plugin import LargeLanguageModel
from dify_plugin.entities.model.llm import LLMResult
from dify_plugin.entities.model.message import (
    AssistantPromptMessage,
    PromptMessage,
    PromptMessageTool,
    TextPromptMessageContent,
)
from dify_plugin.errors.model import (
    CredentialsValidateFailedError,
    InvokeAuthorizationError,
    InvokeBadRequestError,
    InvokeConnectionError,
    InvokeError,
    InvokeRateLimitError,
    InvokeServerUnavailableError,
)

# drex-latest serves the newest Drex Max (drex-max-v2 since 14 December 2026). drex-max-v1.2 stays
# selectable as a pinned version, so workflows saved with it keep working.
MODEL = "drex-latest"
BASE_URL = "https://console.nace.ai/v1"
_manifest = yaml.safe_load((Path(__file__).parents[2] / "manifest.yaml").read_text())
CLIENT = f"{_manifest['name']}/{_manifest['version']}"

# QUESTION_CLASSIFIER_USER_PROMPT_3, stripped. Only the categories are JSON-encoded;
# the query and the instruction are inserted as raw text.
_QUERY = '{"input_text": ["'
_CATEGORIES = '"],\n    "categories": '
_INSTRUCTION = ',\n    "classification_instructions": ["'
_END = '"]}'
_NOT_CLASSIFIER = "Drex only answers Question Classifier nodes"
# 402 (out of credit) is not a credential error: Dify would hide its message.
_ERRORS = {
    400: InvokeBadRequestError,
    401: InvokeAuthorizationError,
    402: InvokeBadRequestError,
    403: InvokeAuthorizationError,
    404: InvokeBadRequestError,
    422: InvokeBadRequestError,
    429: InvokeRateLimitError,
}


def _text(message: PromptMessage) -> str:
    if isinstance(message.content, str):
        return message.content
    return "".join(c.data for c in message.content or [] if isinstance(c, TextPromptMessageContent))


def parse_classifier_prompt(messages: list[PromptMessage]) -> tuple[str, str, str, dict[str, str]]:
    """Return (query, history, instruction, {category_id: category_name})."""
    body = _text(messages[-1]).strip() if messages else ""
    if not (body.startswith(_QUERY) and body.endswith(_END) and _CATEGORIES in body):
        raise InvokeBadRequestError(_NOT_CLASSIFIER)
    query, rest = body[len(_QUERY) : -len(_END)].split(_CATEGORIES, 1)
    try:
        categories, end = json.JSONDecoder().raw_decode(rest)
        categories = {c["category_id"]: c["category_name"] for c in categories}
    except (ValueError, KeyError, TypeError):
        raise InvokeBadRequestError(_NOT_CLASSIFIER) from None
    if not categories or not rest[end:].startswith(_INSTRUCTION):
        raise InvokeBadRequestError(_NOT_CLASSIFIER)
    instruction = rest[end + len(_INSTRUCTION) :]
    history = _text(messages[0]).partition("<histories>\n")[2].rpartition("\n</histories>")[0]
    return query, history.strip(), instruction.strip(), categories


def call(method: str, path: str, api_key: str, body: dict | None = None) -> dict:
    headers = {"Authorization": f"Bearer {api_key}", "X-Nace-Client": CLIENT, "User-Agent": CLIENT}
    response = httpx.request(method, BASE_URL + path, json=body, headers=headers, timeout=30)
    if response.status_code == 200:
        return response.json()
    try:
        message = response.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        message = response.reason_phrase
    error = _ERRORS.get(response.status_code, InvokeServerUnavailableError)
    raise error(f"Drex HTTP {response.status_code}: {message}")


class DrexLargeLanguageModel(LargeLanguageModel):
    def _invoke(
        self,
        model: str,
        credentials: dict,
        prompt_messages: list[PromptMessage],
        model_parameters: dict,
        tools: list[PromptMessageTool] | None = None,
        stop: list[str] | None = None,
        stream: bool = True,
        user: str | None = None,
    ) -> LLMResult:
        query, history, instruction, categories = parse_classifier_prompt(prompt_messages)
        input_tokens = output_tokens = 0
        if len(categories) == 1:
            choice = next(iter(categories))
        else:
            state = {"query": query, "conversation": history} if history else {"query": query}
            question = "Which category does state.query belong to?"
            if instruction:
                question += f"\nClassification instructions: {instruction}"
            result = call(
                "POST",
                "/systemone",
                credentials.get("api_key", ""),
                {
                    "model": model,
                    "state": state,
                    "questions": {
                        "category": {
                            "type": "choice",
                            "instructions": question,
                            "criteria": categories,
                        }
                    },
                },
            )
            choice = result["answers"]["category"]["choice"]
            if choice not in categories:
                raise InvokeServerUnavailableError(f"Drex returned unknown category {choice!r}")
            input_tokens = result["usage"]["input_tokens"]
            output_tokens = result["usage"]["output_tokens"]
        reply = {"category_id": choice, "category_name": categories[choice]}
        usage = self._calc_response_usage(model, credentials, input_tokens, output_tokens)
        return LLMResult(
            model=model,
            prompt_messages=prompt_messages,
            message=AssistantPromptMessage(content=json.dumps(reply, ensure_ascii=False)),
            usage=usage,
        )

    def get_num_tokens(
        self,
        model: str,
        credentials: dict,
        prompt_messages: list[PromptMessage],
        tools: list[PromptMessageTool] | None = None,
    ) -> int:
        # Local estimate for Dify's budget check; Drex bills its own count.
        return self._get_num_tokens_by_gpt2("\n".join(_text(m) for m in prompt_messages))

    def validate_credentials(self, model: str, credentials: dict) -> None:
        try:
            call("GET", "/models", credentials.get("api_key", ""))
        except (InvokeError, httpx.HTTPError) as error:
            raise CredentialsValidateFailedError(str(error)) from None

    @property
    def _invoke_error_mapping(self) -> dict[type[InvokeError], list[type[Exception]]]:
        return {
            InvokeConnectionError: [httpx.TransportError],
            InvokeAuthorizationError: [InvokeAuthorizationError],
            InvokeBadRequestError: [InvokeBadRequestError],
            InvokeRateLimitError: [InvokeRateLimitError],
            InvokeServerUnavailableError: [InvokeServerUnavailableError],
        }
