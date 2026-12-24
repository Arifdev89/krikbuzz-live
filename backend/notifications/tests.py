from config.testing import ApiTestCase


class NotificationTests(ApiTestCase):
    def test_wicket_creates_one_notification(self):
        self.bowl((0, 0, "", "lbw"))
        self.bowl()
        data = self.client.get("/api/matches/demo/notifications").json()["notifications"]
        self.assertEqual(len(data), 1)
        self.assertIn("lbw", data[0]["body"])
