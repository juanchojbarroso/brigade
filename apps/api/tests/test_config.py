import pytest

from app.config import Settings


def test_demo_mode_is_off_by_default_so_demo_shortcuts_fail_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    # Arrange
    monkeypatch.delenv("DEMO_MODE", raising=False)

    # Act
    settings = Settings(_env_file=None)

    # Assert
    assert settings.demo_mode is False


def test_settings_are_read_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    # Arrange
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("CORS_ORIGINS", '["https://example.test"]')

    # Act
    settings = Settings(_env_file=None)

    # Assert
    assert settings.demo_mode is True
    assert settings.cors_origins == ["https://example.test"]
