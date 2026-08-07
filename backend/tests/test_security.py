import uuid
from datetime import timedelta
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from app.models import Role
from app.security import create_token, decode_refresh_token, hash_password, verify_password


def test_password_is_hashed_and_verifiable():
    encoded = hash_password("a-strong-test-password")
    assert encoded != "a-strong-test-password"
    assert verify_password("a-strong-test-password", encoded)
    assert not verify_password("incorrect-password", encoded)


def test_refresh_token_contains_tenant_and_role():
    user = SimpleNamespace(id=uuid.uuid4(), branch_id=uuid.uuid4(), role=Role.owner)
    payload = decode_refresh_token(create_token(user, "refresh", timedelta(minutes=5)))
    assert payload["sub"] == str(user.id)
    assert payload["branch"] == str(user.branch_id)
    assert payload["role"] == "owner"


def test_access_token_cannot_be_used_as_refresh():
    user = SimpleNamespace(id=uuid.uuid4(), branch_id=uuid.uuid4(), role=Role.owner)
    with pytest.raises(HTTPException) as error:
        decode_refresh_token(create_token(user, "access", timedelta(minutes=5)))
    assert error.value.status_code == 401

