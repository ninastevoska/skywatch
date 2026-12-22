from app.security import (
    hash_password,
    verify_password,
    generate_session_token,
    hash_session_token,
)


def test_password_hashing():
    password = "TestPassword123!"
    password_hash = hash_password(password)

    assert password_hash != password
    assert password_hash.startswith("$argon2id$")
    assert verify_password(password, password_hash)


def test_incorrect_password():
    password_hash = hash_password("TestPassword123!")

    assert not verify_password("WrongPassword", password_hash)


def test_password_hashes_use_unique_salts():
    password = "TestPassword123!"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash
    assert verify_password(password, first_hash)
    assert verify_password(password, second_hash)


def test_invalid_password_hash():
    assert not verify_password("TestPassword123!", "invalid-hash")


def test_session_token_generation():
    first_token = generate_session_token()
    second_token = generate_session_token()

    assert first_token
    assert second_token
    assert first_token != second_token


def test_session_token_hashing():
    token = generate_session_token()
    token_hash = hash_session_token(token)

    assert token_hash != token
    assert len(token_hash) == 64
    assert hash_session_token(token) == token_hash