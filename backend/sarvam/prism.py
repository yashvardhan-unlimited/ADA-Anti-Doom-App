"""Sarvam Prism: is this video for studying?"""
from . import client, options, time_limit

QUESTION = {
    "type": "noul",
    "instructions": "Is this video useful for studying or learning a skill?",
    "criteria": {
        "true": "Teaches an academic, technical or career skill",
        "false": "Entertainment, gossip, memes, gaming or fan debates",
    },
}


@time_limit(12)
def study_probability(title, channel, task):
    """0 (distraction) to 1 (study). Raises if Sarvam can't be reached."""
    response = client().decisions.create(
        model="sarvam-prism",
        state={"title": title, "channel": channel, "current_task": task},
        questions={"is_study": QUESTION},
        request_options=options(8),
    )
    return float(response.answers["is_study"].noul)
