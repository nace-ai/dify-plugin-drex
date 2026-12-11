import httpx
from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from drex_api import DrexError, call


class DrexProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict) -> None:
        try:
            call("GET", "/models", credentials.get("api_key", ""))
        except (DrexError, httpx.HTTPError) as error:
            raise ToolProviderCredentialValidationError(str(error)) from None
