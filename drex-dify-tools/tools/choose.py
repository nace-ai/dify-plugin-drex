from collections.abc import Generator

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from drex_api import ask


class ChooseTool(Tool):
    def _invoke(self, tool_parameters: dict) -> Generator[ToolInvokeMessage, None, None]:
        options = [line.strip() for line in tool_parameters["options"].splitlines() if line.strip()]
        if len(set(options)) < 2:
            raise ValueError("Options: give at least two different options, one per line.")
        question = {
            "type": "choice",
            "instructions": tool_parameters["question"],
            "criteria": dict.fromkeys(options),
        }
        answer = ask(self.runtime.credentials["api_key"], tool_parameters["state"], question)
        yield self.create_variable_message("choice", answer["choice"])
        yield self.create_variable_message("confidence", answer["confidence"])
        yield self.create_variable_message("probabilities", answer["probabilities"])
        yield self.create_text_message(answer["choice"])
