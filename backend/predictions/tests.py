from config.testing import ApiTestCase
from matches.models import Match
from predictions.models import Prediction, PredictionScore
from predictions.services import points_for, score_over

URL = "/api/matches/demo/predictions"


class PredictionTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.user = self.make_user()
        self.login_as(self.user)

    def predict(self, over=1, bucket="6-10", innings=1):
        return self.client.post(URL, {"innings": innings, "over": over, "bucket": bucket}, format="json")

    def test_successful_prediction_requires_auth(self):
        self.assertEqual(self.predict().status_code, 201)
        self.client.force_authenticate(None)
        self.assertEqual(self.predict().status_code, 401)

    def test_duplicate_rejected(self):
        self.predict()
        self.assertEqual(self.predict(bucket="11+").status_code, 409)
        self.assertEqual(Prediction.objects.count(), 1)

    def test_late_prediction_rejected_once_first_ball_bowled(self):
        self.bowl((0, 1, "wide", ""))  # even an illegal delivery starts the over
        self.assertEqual(self.predict(over=1).status_code, 409)
        self.assertEqual(self.predict(over=2).status_code, 201)

    def test_far_future_and_invalid_bucket_rejected(self):
        self.assertEqual(self.predict(over=5).status_code, 400)
        self.assertEqual(self.predict(bucket="7").status_code, 400)

    def test_scoring_table(self):
        self.assertEqual([points_for(b, 8) for b in ("0-5", "6-10", "11+")], [3, 10, 3])
        self.assertEqual([points_for(b, 3) for b in ("0-5", "6-10", "11+")], [10, 3, 0])
        self.assertEqual([points_for(b, 11) for b in ("0-5", "6-10", "11+")], [0, 3, 10])
        self.assertEqual((points_for("0-5", 5), points_for("6-10", 6), points_for("6-10", 10)), (10, 10, 10))

    def test_scored_when_over_finishes_and_shown_on_leaderboard(self):
        self.predict(bucket="6-10")
        other = self.make_user("two@example.com", name="Second Fan")
        self.login_as(other)
        self.predict(bucket="0-5")
        self.bowl_over(8)
        board = self.client.get("/api/matches/demo/leaderboard").json()["leaderboard"]
        self.assertEqual([(r["rank"], r["username"], r["total_points"], r["correct_predictions"],
                           r["prediction_count"]) for r in board],
                         [(1, "Cricket Fan", 10, 1, 1), (2, "Second Fan", 3, 0, 1)])

    def test_no_double_scoring(self):
        self.predict()
        self.bowl_over(8)
        match = Match.objects.get(pk="demo")
        innings = match.innings_set.get(number=1)
        self.assertEqual(score_over(match, innings, 1), 0)
        self.assertEqual(PredictionScore.objects.count(), 1)

    def test_first_over_of_the_next_loop_is_predictable(self):
        Match.objects.filter(pk="demo").update(overs=1)
        self.bowl_over(8)
        self.bowl((0, 0, "", ""))  # last over of the chase is under way
        self.assertEqual(self.predict(over=1, innings=1).status_code, 201)
        self.assertEqual(Prediction.objects.get().cycle, 2)
        self.bowl((12, 0, "", ""))  # one hit completes the chase
        self.bowl_over(8)
        self.assertEqual(PredictionScore.objects.get().points, 10)

    def test_same_over_can_be_predicted_again_in_the_next_loop(self):
        Match.objects.filter(pk="demo").update(overs=1)
        self.predict()
        self.bowl_over(8)
        self.bowl_over(20)  # chase completes, the match ends
        self.bowl()         # new cycle starts
        self.assertEqual(Match.objects.get(pk="demo").cycle, 2)
