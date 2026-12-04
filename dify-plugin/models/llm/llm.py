from collections.abc import Generator

from dify_plugin import OAICompatLargeLanguageModel
from dify_plugin.entities.model import AIModelEntity, ModelFeature
from dify_plugin.entities.model.llm import LLMResult
from dify_plugin.entities.model.message import PromptMessage, PromptMessageTool

ENDPOINT_URL = "https://router.phase.xyz/v1"


def _prepare_credentials(credentials: dict) -> None:
    credentials["endpoint_url"] = ENDPOINT_URL
    credentials["mode"] = "chat"


class PhaseRouterLargeLanguageModel(OAICompatLargeLanguageModel):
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
    ) -> LLMResult | Generator:
        _prepare_credentials(credentials)
        # The base class sends `tools` only when function_calling_type is "tool_call".
        # Customizable models set it in their credential form; predefined models
        # declare tool support in their YAML features.
        if "function_calling_type" not in credentials:
            schema = self.get_model_schema(model, credentials)
            if schema and ModelFeature.MULTI_TOOL_CALL in (schema.features or []):
                credentials["function_calling_type"] = "tool_call"
        return super()._invoke(model, credentials, prompt_messages, model_parameters, tools, stop, stream, user)

    def validate_credentials(self, model: str, credentials: dict) -> None:
        _prepare_credentials(credentials)
        super().validate_credentials(model, credentials)

    def get_customizable_model_schema(self, model: str, credentials: dict) -> AIModelEntity:
        _prepare_credentials(credentials)
        return super().get_customizable_model_schema(model, credentials)
