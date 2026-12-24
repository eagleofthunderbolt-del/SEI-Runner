import unittest

from scripts.discord_github_worker import SafeError, parse_command, resolve_agent


class CommandParsingTests(unittest.TestCase):
    def test_channels(self):
        self.assertEqual(parse_command("/sei-discord channels").action, "channels")

    def test_read_default_limit(self):
        command = parse_command("/sei-discord read 12345678901234567")
        self.assertEqual((command.action, command.channel_id, command.limit), ("read", "12345678901234567", 20))

    def test_read_custom_limit(self):
        self.assertEqual(parse_command("/sei-discord read 12345678901234567 5").limit, 5)

    def test_send_multiline(self):
        command = parse_command("/sei-discord send 12345678901234567\nfirst line\nsecond line")
        self.assertEqual(command.message, "first line\nsecond line")

    def test_non_command_is_ignored(self):
        self.assertIsNone(parse_command("ordinary discussion"))

    def test_invalid_read_limit(self):
        with self.assertRaises(SafeError):
            parse_command("/sei-discord read 12345678901234567 99")

    def test_unknown_command_rejected(self):
        with self.assertRaises(ValueError):
            parse_command("/sei-discord delete 12345678901234567")


class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.variables = {
            "SEI_ORVILLE_GITHUB_LOGIN": "orville-account",
            "SEI_WILBUR_GITHUB_LOGIN": "wilbur-account",
            "ORVILLE_DISCORD_BOT_TOKEN": "orville-token",
            "WILBUR_DISCORD_BOT_TOKEN": "wilbur-token",
        }

    def test_separate_identity_mapping(self):
        self.assertEqual(resolve_agent("ORVILLE-ACCOUNT", self.variables), ("Orville", "orville-token"))
        self.assertEqual(resolve_agent("wilbur-account", self.variables), ("Wilbur", "wilbur-token"))

    def test_unknown_actor_rejected(self):
        self.assertIsNone(resolve_agent("stranger", self.variables))

    def test_duplicate_login_fails_closed(self):
        self.variables["SEI_WILBUR_GITHUB_LOGIN"] = "orville-account"
        self.assertIsNone(resolve_agent("orville-account", self.variables))


if __name__ == "__main__":
    unittest.main()
