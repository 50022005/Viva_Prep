import base64
from types import SimpleNamespace

import pytest
from cryptography.fernet import Fernet

from app.config import settings
from app.ingest.github import clone_or_fetch_repo
from app.security import decrypt_github_token, encrypt_github_token


def test_github_token_is_encrypted_and_requires_the_same_key(monkeypatch):
    first_key = Fernet.generate_key().decode("ascii")
    monkeypatch.setattr(settings, "GITHUB_TOKEN_ENCRYPTION_KEY", first_key)
    token = "github_pat_example_secret_value_123456789"
    ciphertext = encrypt_github_token(token)
    assert ciphertext != token
    assert token not in ciphertext
    assert decrypt_github_token(ciphertext) == token

    monkeypatch.setattr(settings, "GITHUB_TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode("ascii"))
    with pytest.raises(RuntimeError, match="cannot be decrypted"):
        decrypt_github_token(ciphertext)


def test_clone_uses_github_extraheader_without_embedding_token(monkeypatch, tmp_path, caplog):
    token = "github_pat_do_not_log_this_value_123456"
    calls = {}

    def fake_clone_from(url, target, *, depth=None, env=None):
        calls.update(url=url, target=target, depth=depth, env=env)
        return SimpleNamespace(head=SimpleNamespace(commit=SimpleNamespace(hexsha="a" * 40)))

    monkeypatch.setattr("app.ingest.github.git.Repo.clone_from", fake_clone_from)
    _, sha = clone_or_fetch_repo(
        "https://github.com/example/private-repo.git",
        dest_dir=str(tmp_path / "checkout"),
        github_token=token,
    )
    assert sha == "a" * 40
    assert calls["url"] == "https://github.com/example/private-repo.git"
    header = calls["env"]["GIT_CONFIG_VALUE_0"].split(": ", 1)[1]
    decoded = base64.b64decode(header.split(" ", 1)[1]).decode()
    assert token in decoded
    assert token not in caplog.text
    assert token not in calls["url"]


def test_clone_failure_does_not_log_or_return_the_token(monkeypatch, tmp_path, caplog):
    token = "github_pat_failure_secret_123456789"

    def fail_clone(*args, **kwargs):
        raise RuntimeError(f"provider diagnostic contained {token}")

    monkeypatch.setattr("app.ingest.github.git.Repo.clone_from", fail_clone)
    with pytest.raises(RuntimeError) as exc:
        clone_or_fetch_repo(
            "https://github.com/example/private-repo.git",
            dest_dir=str(tmp_path / "failed-checkout"),
            github_token=token,
        )
    assert token not in str(exc.value)
    assert token not in caplog.text
