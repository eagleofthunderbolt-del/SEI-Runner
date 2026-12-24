import pytest

from sei_discord_mcp.server import _allowed_channel, _allowed_forum, _csv_env


def test_csv_env_parses_and_trims(monkeypatch):
    monkeypatch.setenv("SEI_ALLOWED_CHANNEL_IDS", " 123, 456 ,,")
    assert _csv_env("SEI_ALLOWED_CHANNEL_IDS") == {"123", "456"}


def test_rejects_channel_not_in_allowlist(monkeypatch):
    monkeypatch.setenv("DISCORD_BOT_TOKEN", "test-token")
    monkeypatch.setenv("SEI_DISCORD_GUILD_ID", "guild")
    monkeypatch.setenv("SEI_ALLOWED_CHANNEL_IDS", "123")
    with pytest.raises(ValueError, match="allowlist"):
        _allowed_channel("999", [])


def test_rejects_channel_outside_configured_guild(monkeypatch):
    monkeypatch.setenv("DISCORD_BOT_TOKEN", "test-token")
    monkeypatch.setenv("SEI_DISCORD_GUILD_ID", "guild")
    monkeypatch.setenv("SEI_ALLOWED_CHANNEL_IDS", "123")
    with pytest.raises(ValueError, match="configured SEI server"):
        _allowed_channel("123", [])


def test_rejects_forum_not_on_forum_allowlist(monkeypatch):
    monkeypatch.setenv("DISCORD_BOT_TOKEN", "test-token")
    monkeypatch.setenv("SEI_DISCORD_GUILD_ID", "guild")
    monkeypatch.setenv("SEI_ALLOWED_CHANNEL_IDS", "123,456")
    monkeypatch.setenv("SEI_ASSIGNMENTS_FORUM_IDS", "123")
    with pytest.raises(ValueError, match="assignments allowlist"):
        _allowed_forum("456")
