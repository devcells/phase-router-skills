import requests
from dify_plugin import ModelProvider
from dify_plugin.errors.model import CredentialsValidateFailedError

ENDPOINT_URL = "https://router.phase.xyz/v1"


class PhaseRouterProvider(ModelProvider):
    def validate_provider_credentials(self, credentials: dict) -> None:
        # GET /v1/key describes the key itself: 200 for a key Phase Router accepts,
        # 401 otherwise, and it is never billed. (/v1/models is public, so it
        # cannot tell a good key from a bad one.)
        try:
            response = requests.get(
                f"{ENDPOINT_URL}/key",
                headers={"Authorization": f"Bearer {credentials['api_key']}"},
                timeout=(10, 60),
            )
        except requests.RequestException as e:
            raise CredentialsValidateFailedError(f"Could not reach Phase Router: {e}") from e
        if response.status_code != 200:
            raise CredentialsValidateFailedError(
                f"Phase Router rejected the key: {response.status_code} {response.text[:200]}"
            )
