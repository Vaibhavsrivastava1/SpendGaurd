
from auth import hash_password, create_access_token
from models import User
from jose import jwt
from auth import SECRET_KEY, ALGORITHM


def test_login_success(client, db_session):
    user = User(
        username="test_user",
        password_hash=hash_password("TestPass123!"),
        role="USER"
    )
    db_session.add(user)
    db_session.flush()

    response = client.post(
        "/auth/login",
        data={
            "username": "test_user",
            "password": "TestPass123!"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_invalid_password(client, db_session):
    user = User(
        username="wrong_password_user",
        password_hash=hash_password("CorrectPass123!"),
        role="USER"
    )
    db_session.add(user)
    db_session.flush()

    response = client.post(
        "/auth/login",
        data={
            "username": "wrong_password_user",
            "password": "WrongPass123!"
        }
    )

    assert response.status_code == 401


def test_login_nonexistent_user(client):
    response = client.post(
        "/auth/login",
        data={
            "username": "missing_user",
            "password": "SomePassword123!"
        }
    )

    assert response.status_code == 401


def test_generated_token_contains_user_identity():
    token = create_access_token({
        "sub": "123",
        "role": "APPROVER"
    })

    payload = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM]
    )

    assert payload["sub"] == "123"
    assert payload["role"] == "APPROVER"
    assert "exp" in payload
