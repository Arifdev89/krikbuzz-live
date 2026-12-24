"""Deterministic commentary built only from the delivery's own fields."""

DOT = ["No run, {bat} is kept quiet by {bowl}.", "Dot ball. {bowl} gives nothing away to {bat}."]
RUNS = {
    1: ["{bat} takes a single off {bowl}.", "One run for {bat}, strike rotated."],
    2: ["{bat} comes back for two.", "Two runs to {bat} off {bowl}."],
    3: ["Three runs for {bat}, hard running."],
    4: ["FOUR! {bat} finds the boundary off {bowl}."],
    6: ["SIX! {bat} launches {bowl} over the rope."],
}


def fallback_commentary(ball):
    bat, bowl = ball.batsman, ball.bowler
    if ball.is_wicket:
        text = f"WICKET! {ball.dismissed} is out {ball.wicket_type}, bowler {bowl}."
        if ball.total_runs:
            text += f" {ball.total_runs} run(s) taken."
        return text
    if ball.extra_type == "wide":
        return f"Wide from {bowl}, {ball.extras} extra run(s)."
    if ball.extra_type == "noball":
        return f"No-ball from {bowl}. {ball.total_runs} run(s) in total, free hit coming."
    if ball.extra_type in ("bye", "legbye"):
        label = "Byes" if ball.extra_type == "bye" else "Leg byes"
        return f"{label}: {ball.extras} run(s) added, none off {bat}'s bat."
    options = RUNS.get(ball.runs_batsman, DOT)
    return options[ball.seq % len(options)].format(bat=bat, bowl=bowl)
