import os
import unittest
from unittest.mock import patch

from scripts import github_private_inbox_worker as worker


class CommandParsingTests(unittest.TestCase):
    def test_channels(self):
        self.assertEqual(worker.parse_command("/sei-discord channels"), ("discord.channels", {}))

    def test_assignments(self):
        self.assertEqual(worker.parse_command("/sei-discord assignments"), ("discord.assignments", {}))

    def test_read_default_limit(self):
        self.assertEqual(
            worker.parse_command("/sei-discord read 12345678901234567"),
            ("discord.read", {"channel_id": "12345678901234567", "limit": 20}),
        )

    def test_read_custom_limit(self):
        self.assertEqual(
            worker.parse_command("/sei-discord read 12345678901234567 5"),
            ("discord.read", {"channel_id": "12345678901234567", "limit": 5}),
        )

    def test_invalid_read_limit_returns_helpful_error(self):
        result = worker.parse_command("/sei-discord read 12345678901234567 99")
        self.assertIsInstance(result, str)
        self.assertIn("between 1 and 50", result)

    def test_send_multiline(self):
        self.assertEqual(
            worker.parse_command("/sei-discord send 12345678901234567\nfirst line\nsecond line"),
            ("discord.send", {"channel_id": "12345678901234567", "content": "first line\nsecond line"}),
        )

    def test_empty_send_is_rejected(self):
        result = worker.parse_command("/sei-discord send 12345678901234567\n")
        self.assertIsInstance(result, str)
        self.assertIn("Add the message", result)

    def test_non_command_is_ignored(self):
        self.assertIsNone(worker.parse_command("ordinary discussion"))

    def test_unknown_command_is_rejected(self):
        result = worker.parse_command("/sei-discord delete 12345678901234567")
        self.assertIsInstance(result, str)
        self.assertIn("Unknown or malformed", result)


class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.env = {
            "SEI_ORVILLE_GITHUB_ID": "243991956",
            "SEI_WILBUR_GITHUB_ID": "368555799",
        }

    def test_separate_immutable_identity_mapping(self):
        with patch.dict(os.environ, self.env, clear=False):
            self.assertEqual(worker.resolve_agent("243991956"), "orville")
            self.assertEqual(worker.resolve_agent("368555799"), "wilbur")

    def test_unknown_actor_is_ignored(self):
        with patch.dict(os.environ, self.env, clear=False):
            self.assertIsNone(worker.resolve_agent("12345"))

    def test_duplicate_identity_configuration_fails_closed(self):
        env = dict(self.env, SEI_WILBUR_GITHUB_ID=self.env["SEI_ORVILLE_GITHUB_ID"])
        with patch.dict(os.environ, env, clear=False):
            self.assertIsNone(worker.resolve_agent("243991956"))


class QueueBridgeTests(unittest.TestCase):
    def setUp(self):
        self.env = {
            "SEI_ORVILLE_GITHUB_ID": "243991956",
            "SEI_WILBUR_GITHUB_ID": "368555799",
        }

    def test_github_write_check_removes_its_temporary_marker(self):
        with patch.object(worker, "list_comments") as list_comments, patch.object(
            worker, "github_api", side_effect=[{"id": 987654}, {}]
        ) as github_api:
            worker.check_github_write()
        list_comments.assert_called_once_with()
        self.assertEqual(github_api.call_args_list[0].args, (
            "/repos/eagleofthunderbolt-del/SEI/issues/24/comments",
            "POST",
            {"body": "<!-- sei-bridge-permission-check -->"},
        ))
        self.assertEqual(github_api.call_args_list[1].args, (
            "/repos/eagleofthunderbolt-del/SEI/issues/comments/987654",
            "DELETE",
        ))

    def test_github_write_check_reports_cleanup_failure(self):
        with patch.object(worker, "list_comments"), patch.object(
            worker, "github_api", side_effect=[{"id": 987654}, worker.SafeError("denied")]
        ):
            with self.assertRaises(worker.SafeError):
                worker.check_github_write()

    def test_ingest_submits_only_authenticated_agent_commands(self):
        comments = [
            {
                "id": 123,
                "user": {"id": 243991956, "login": "eagleofthunderbolt-del"},
                "body": "/sei-discord channels",
            },
            {
                "id": 124,
                "user": {"id": 999, "login": "unknown"},
                "body": "/sei-discord channels",
            },
        ]
        with patch.dict(os.environ, self.env, clear=False), patch.object(worker, "queue_api") as queue_api:
            count = worker.ingest(comments)
        self.assertEqual(count, 1)
        queue_api.assert_called_once_with(
            "/runner/submit",
            {
                "agent_id": "orville",
                "operation": "discord.channels",
                "payload": {},
                "request_id": "123",
            },
        )

    def test_result_delivery_ignores_orphaned_legacy_queue_items(self):
        request_id = "123"
        expected_id = worker.command_queue_id("orville", request_id)
        orphan_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        comments = [
            {
                "id": int(request_id),
                "user": {"id": 243991956, "login": "eagleofthunderbolt-del"},
                "body": "/sei-discord channels",
            }
        ]
        acknowledged = []
        posted = []

        def fake_queue_api(path, payload):
            if path == "/runner/inbox" and payload["agent_id"] == "orville":
                return {
                    "items": [
                        {
                            "operation": "discord.channels",
                            "payload": {
                                "queue_id": expected_id,
                                "operation": "discord.channels",
                                "status": "done",
                                "result": [{"id": "12345678901234567", "name": "team-chat"}],
                            },
                        },
                        {
                            "operation": "discord.channels",
                            "payload": {
                                "queue_id": orphan_id,
                                "operation": "discord.channels",
                                "status": "done",
                                "result": [{"id": "99999999999999999", "name": "unrelated"}],
                            },
                        },
                    ]
                }
            if path == "/runner/inbox":
                return {"items": []}
            if path == "/runner/ack-inbox":
                acknowledged.append(payload)
                return {"updated": True}
            self.fail(f"Unexpected queue endpoint: {path}")

        with (
            patch.dict(os.environ, self.env, clear=False),
            patch.object(worker, "queue_api", side_effect=fake_queue_api),
            patch.object(worker, "post_private_comment", side_effect=posted.append),
        ):
            delivered = worker.deliver(comments)

        self.assertEqual(delivered, 1)
        self.assertEqual(len(posted), 1)
        self.assertIn(expected_id, posted[0])
        self.assertNotIn(orphan_id, posted[0])
        self.assertEqual(acknowledged, [{"agent_id": "orville", "queue_id": expected_id}])


if __name__ == "__main__":
    unittest.main()
