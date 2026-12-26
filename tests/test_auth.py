import json

import pytest

from app.api.auth import TokenAuthenticator
from app.config import Settings


def make_settings():
    tokens = json.dumps({
        "tok_alice": {"user_id": "alice", "roles": ["employee"],
                      "permitted_data_sources": ["sales"]},
        "tok_admin": {"user_id": "admin1", "roles": ["admin"],
                      "permitted_data_sources": ["all"]},
    })
    return Settings(api_tokens=tokens)


def test_valid_bearer_token_resolves_to_its_user_context():
    auth = TokenAuthenticator(make_settings())
    user = auth.authenticate("Bearer tok_alice")
    assert user.user_id == "alice"
    assert user.roles == ["employee"]
    assert user.permitted_data_sources == ["sales"]


def test_unknown_token_is_rejected():
    auth = TokenAuthenticator(make_settings())
    with pytest.raises(PermissionError):
        auth.authenticate("Bearer not-a-real-token")


@pytest.mark.parametrize("header", [None, "", "tok_alice", "Basic tok_alice"])
def test_missing_or_malformed_header_is_rejected(header):
    auth = TokenAuthenticator(make_settings())
    with pytest.raises(PermissionError):
        auth.authenticate(header)


def test_no_configured_tokens_rejects_everything():
    auth = TokenAuthenticator(Settings())
    with pytest.raises(PermissionError):
        auth.authenticate("Bearer anything")
