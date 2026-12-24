import json
from unittest.mock import patch

from django.test import override_settings

from chat.models import ChatMessage, ModerationLog
from chat.moderation import moderate
from config.testing import ApiTestCase

URL = "/api/matches/demo/chat"


class ChatTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.login_as(self.make_user())

    def send(self, text):
        return self.client.post(URL, {"text": text}, format="json")

    def test_message_is_persisted_and_listed(self):
        self.assertEqual(self.send("Great shot!").status_code, 201)
        self.assertEqual(self.client.get(URL).data["messages"][0]["username"], "Cricket Fan")

    def test_requires_authentication(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.send("hi").status_code, 401)

    def test_sixth_message_in_ten_seconds_is_rejected(self):
        codes = [self.send(f"ball {i}").status_code for i in range(6)]
        self.assertEqual(codes, [201] * 5 + [429])
        self.assertEqual(ChatMessage.objects.count(), 5)

    def test_abuse_returns_422_is_logged_and_not_broadcast(self):
        with patch("chat.services.group_send") as send:
            for text in ["you are an idiot", "f.u.c.k this", "I will kill you", "buy at www.spam.com"]:
                self.assertEqual(self.send(text).status_code, 422, text)
            send.assert_not_called()
        self.assertEqual((ChatMessage.objects.count(), ModerationLog.objects.count()), (0, 4))

    def test_cricket_talk_is_allowed_without_ai(self):
        for text in ["What a killer yorker!", "He bowled terribly", "Scunthorpe fans assemble"]:
            self.assertEqual(moderate(text)[0], True, text)

    @override_settings(GROQ_API_KEY="test-key")
    def test_ai_verdict_rejects_what_rules_pass(self):
        verdict = json.dumps({"allowed": False, "category": "harassment"})
        with patch("chat.moderation.complete", return_value=verdict):
            self.assertEqual(self.send("your family should be ashamed").status_code, 422)

    @override_settings(GROQ_API_KEY="test-key")
    def test_ai_outage_falls_back_and_still_blocks_abuse(self):
        with patch("groq.Groq", side_effect=ConnectionError):
            self.assertEqual(self.send("Great cover drive").status_code, 201)
            self.assertEqual(self.send("shut up loser").status_code, 422)
            self.assertEqual(self.send("WHAT IS THIS UMPIRE DOING OUT THERE TODAY").status_code, 422)
