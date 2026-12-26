"""Bearer-token authentication.

Maps a token to the UserContext the rest of the workflow trusts. user_id,
roles, and permitted_data_sources are set here, from server-side
configuration, never read from the request body (spec 4.1).
"""
import json

from ..config import Settings
from ..models import UserContext


class TokenAuthenticator:
    def __init__(self, settings: Settings):
        self._users = self._load(settings.api_tokens)

    @staticmethod
    def _load(raw: str) -> dict[str, UserContext]:
        if not raw:
            return {}
        return {token: UserContext.model_validate(fields)
                for token, fields in json.loads(raw).items()}

    def authenticate(self, authorization_header: str | None) -> UserContext:
        if not authorization_header or not authorization_header.startswith("Bearer "):
            raise PermissionError("Missing or malformed Authorization header.")
        token = authorization_header.removeprefix("Bearer ")
        user = self._users.get(token)
        if user is None:
            raise PermissionError("Invalid API token.")
        return user
