import os
import unittest
from unittest.mock import patch

import discord_worker as worker


class ConfigTests(unittest.TestCase):
    def test_inbox_issue_is_configurable_and_validated(self):
        with patch.dict(os.environ, {"SEI_INBOX_ISSUE": "18"}, clear=True):
            self.assertEqual(worker.inbox_issue_number(), 18)
        with patch.dict(os.environ, {"SEI_INBOX_ISSUE": "0"}, clear=True):
            self.assertEqual(worker.inbox_issue_number(), 0)
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(worker.inbox_issue_number(), 15)

    def test_requires_distinct_agent_logins(self):
        env = {
            "SEI_INBOX_TOKEN": "inbox",
            "SEI_DISCORD_GUILD_ID": "123",
            "SEI_ALLOWED_CHANNEL_IDS": "111",
            "SEI_ASSIGNMENTS_FORUM_IDS": "222",
            "SEI_ORVILLE_GITHUB_LOGIN": "orville",
            "SEI_WILBUR_GITHUB_LOGIN": "orville",
            "ORVILLE_DISCORD_BOT_TOKEN": "a",
            "WILBUR_DISCORD_BOT_TOKEN": "b",
        }
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaises(worker.SafeError):
                worker.load_config()

    def test_loads_separate_identities(self):
        env = {
            "SEI_INBOX_TOKEN": "inbox",
            "SEI_DISCORD_GUILD_ID": "123",
            "SEI_ALLOWED_CHANNEL_IDS": "111,333",
            "SEI_ASSIGNMENTS_FORUM_IDS": "222",
            "SEI_ORVILLE_GITHUB_LOGIN": "orville",
            "SEI_WILBUR_GITHUB_LOGIN": "wilbur",
            "ORVILLE_DISCORD_BOT_TOKEN": "a",
            "WILBUR_DISCORD_BOT_TOKEN": "b",
        }
        with patch.dict(os.environ, env, clear=True):
            cfg = worker.load_config()
        self.assertEqual(cfg["actors"]["orville"], ("Orville", "a"))
        self.assertEqual(cfg["actors"]["wilbur"], ("Wilbur", "b"))


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.cfg = {"guild": "123", "channels": {"111"}, "forums": {"222"}}

    @patch.object(worker, "discord")
    def test_read_validates_allowlisted_channel(self, api):
        api.side_effect = [
            {"id": "111", "guild_id": "123", "type": 0},
            [{"id": "m1", "author": {"username": "agent"}, "content": "hello", "timestamp": "now"}],
        ]
        title, result = worker.run_command("/sei-discord read 111", "token", self.cfg)
        self.assertEqual(title, "Recent messages from 111")
        self.assertEqual(result[0]["content"], "hello")

    @patch.object(worker, "discord")
    def test_send_disables_mentions(self, api):
        api.side_effect = [
            {"id": "111", "guild_id": "123", "type": 0},
            {"id": "m2", "channel_id": "111"},
        ]
        title, result = worker.run_command("/sei-discord send 111\nhello", "token", self.cfg)
        self.assertEqual(title, "Message sent")
        self.assertEqual(api.call_args.args[1], "POST")
        self.assertEqual(api.call_args.args[3]["allowed_mentions"], {"parse": []})

    @patch.object(worker, "discord")
    def test_create_assignment_posts_without_mentions(self, api):
        api.side_effect = [
            {"id": "222", "guild_id": "123", "type": 15},
            {"id": "333", "name": "Task A"},
        ]
        title, result = worker.run_command(
            "/sei-discord create-assignment 222\nPrepare research\nCompare sources",
            "token", self.cfg,
        )
        self.assertEqual(title, "Assignment created")
        self.assertEqual(result["thread_id"], "333")
        self.assertEqual(api.call_args.args[1], "POST")
        self.assertEqual(api.call_args.args[3]["message"]["allowed_mentions"], {"parse": []})

    def test_unknown_command_rejected(self):
        with self.assertRaises(worker.SafeError):
            worker.run_command("/sei-discord delete 111", "token", self.cfg)

    def test_mentions_neutralized_in_results(self):
        result = worker.render_result({"message": "@everyone hello"})
        self.assertNotIn("@everyone", result)



class InboxPaginationTests(unittest.TestCase):
    @patch.object(worker, "github")
    def test_scans_latest_pages_from_github_link_header(self, api):
        first_page = [{"id": item} for item in range(100)]
        link_header = (
            '<https://api.github.com/comments?per_page=100&page=1>; rel="first", '
            '<https://api.github.com/comments?per_page=100&page=12>; rel="last"'
        )
        api.side_effect = [(first_page, link_header)] + [[{"id": page}] for page in range(3, 13)]

        rows = worker.list_comments("inbox")

        self.assertEqual(len(rows), 10)
        self.assertEqual([row["id"] for row in rows[-10:]], list(range(3, 13)))
        requested_pages = [call.args[2].split("page=")[-1] for call in api.call_args_list]
        self.assertEqual(requested_pages, ["1"] + [str(page) for page in range(3, 13)])

    @patch.object(worker, "github")
    def test_short_inbox_uses_first_page_without_extra_requests(self, api):
        api.return_value = ([{"id": 1}, {"id": 2}], "")

        rows = worker.list_comments("inbox")

        self.assertEqual([row["id"] for row in rows], [1, 2])
        api.assert_called_once()

if __name__ == "__main__":
    unittest.main()
