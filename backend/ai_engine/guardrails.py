"""Checks that model text claims nothing the verified data does not."""
import re

_UNITS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
          "fifteen sixteen seventeen eighteen nineteen").split()
_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
WORDS = {w: i for i, w in enumerate(_UNITS)}
WORDS.update({w: (i + 2) * 10 for i, w in enumerate(_TENS)})
WORDS["hundred"] = 100
ORDINALS = ("first second third fourth fifth sixth seventh eighth ninth tenth").split()


def numbers(text):
    """All numeric claims, with simple number words normalised to digits."""
    text = text.lower()
    # "one six" or "3 fours" name a shot, not a second number.
    text = re.sub(r"\b(sixes|fours)\b", "", text)
    text = re.sub(r"\b(a|one|1)\s+(six|four)\b", r"\1", text)
    text = re.sub(rf"\b({'|'.join(_TENS)})[- ]({'|'.join(_UNITS[1:10])})\b",
                  lambda m: str(WORDS[m[1]] + WORDS[m[2]]), text)
    for index, word in enumerate(ORDINALS, 1):
        text = re.sub(rf"\b{word}\b", str(index), text)
    text = re.sub(rf"\b({'|'.join(WORDS)})\b", lambda m: str(WORDS[m[1]]), text)
    return {float(n) for n in re.findall(r"\d+(?:\.\d+)?", text)}


def known_names():
    from matches.teams import TEAMS

    names = set(TEAMS)
    for team in TEAMS.values():
        names.update(team["players"])
    return names


def names_in(text):
    lowered = text.lower()
    return {n for n in known_names()
            if n.lower() in lowered or re.search(rf"\b{re.escape(n.split()[-1].lower())}\b", lowered)}


def answer_is_supported(candidate, verified):
    """A rephrasing must keep exactly the verified numbers and names."""
    return (0 < len(candidate) <= 500 and numbers(candidate) == numbers(verified)
            and names_in(candidate) == names_in(verified))


def commentary_is_supported(line, ball):
    if not line or "\n" in line.strip() or len(line) > 220:
        return False
    allowed = {float(x) for x in (ball.runs_batsman, ball.extras, ball.total_runs,
                                  ball.over_number, ball.ball_number, 1)}
    allowed.add(float(f"{ball.over_number - 1}.{ball.ball_number}"))
    if ball.runs_batsman in (4, 6):
        allowed.add(float(ball.runs_batsman))
    if not numbers(line) <= allowed:
        return False
    if not names_in(line) <= names_in(f"{ball.batsman} {ball.bowler} {ball.dismissed}"):
        return False
    text = line.lower()
    if re.search(r"\b(century|fifty|hat-?trick|record|milestone|partnership|career|season)\b", text):
        return False
    if not ball.is_wicket and re.search(r"\b(wicket!|is out|out!|bowled him|caught|lbw|stumped|dismiss\w*|run out)", text):
        return False
    if ball.is_wicket and not re.search(r"\b(out|wicket|gone|dismiss\w*|caught|bowled|lbw|stumped)\b", text):
        return False
    if ball.runs_batsman != 6 and re.search(r"\b(six!|sixer|maximum|over the rope)", text):
        return False
    if ball.runs_batsman != 4 and re.search(r"\b(four!|boundary)", text) and ball.runs_batsman != 6:
        return False
    return True
