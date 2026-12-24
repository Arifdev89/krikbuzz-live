"""Fictional squads for the demo match. The last five of each XI bowl."""

TEAMS = {
    "Bengaluru Blazers": {
        "short": "BLZ",
        "color": "#22c55e",
        "players": ["A. Rao", "K. Menon", "V. Shetty", "R. Iyer", "S. Gowda", "M. Fernandes",
                    "D. Kulkarni", "P. Naidu", "H. Qureshi", "T. Bhat", "N. Reddy"],
    },
    "Mumbai Mariners": {
        "short": "MAR",
        "color": "#38bdf8",
        "players": ["J. Desai", "O. Pinto", "S. Sawant", "Y. Malhotra", "B. Chawla", "F. Mistry",
                    "G. Patil", "L. D'Souza", "Z. Sheikh", "C. Joshi", "E. Thomas"],
    },
}


def players(team):
    return TEAMS[team]["players"]


def bowlers(team):
    return TEAMS[team]["players"][-5:]
