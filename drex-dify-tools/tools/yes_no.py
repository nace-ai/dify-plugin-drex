from collections.abc import Generator

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from drex_api import ask


class YesNoTool(Tool):
    def _invoke(self, tool_parameters: dict) -> Generator[ToolInvokeMessage, None, None]:
        question = {"type": "noul", "instructions": tool_parameters["question"]}
        probability = ask(self.runtime.credentials["api_key"], tool_parameters["state"], question)[
            "noul"
        ]
        answer = "yes" if probability >= 0.5 else "no"
        yield self.create_variable_message("answer", answer)
        yield self.create_variable_message("probability", probability)
        yield self.create_text_message(answer)
