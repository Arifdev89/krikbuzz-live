from .models import Notification


def record_wicket(ball):
    return Notification.objects.create(
        match_id=ball.match_id, ball=ball, title="Wicket!",
        body=f"{ball.dismissed} is out {ball.wicket_type} (bowler {ball.bowler}).")
