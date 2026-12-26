"""Sarvam Prism: is this video for studying, and does it help with my task?"""
from . import client, options, time_limit

QUESTION = {
    "type": "noul",
    "instructions": "Is this video useful for studying or learning a skill? Judge the video alone, whatever current_task says.",
    "criteria": {
        "true": "Teaches an academic, technical or career skill",
        "false": "Entertainment, gossip, memes, gaming or fan debates",
    },
}


FITS = {
    "type": "noul",
    "instructions": "current_task is the short name a student gave to a task. It can be a course, a chapter, a tool or a project. "
                    "Does the video belong to the same field, so that it could help with the task?",
    "criteria": {
        "true": "Same field as current_task, or what current_task needs, even if the words differ",
        "false": "Clearly another school subject or field, or only entertainment",
    },
}


@time_limit(12, "Prism")
def study_probability(title, channel, task):
    """(is it study, does it help with this task), each from 0 to 1. The second is None without a task.

    Raises if Sarvam can't be reached."""
    response = client().decisions.create(
        model="sarvam-prism",
        state={"title": title, "channel": channel, "current_task": task},
        questions={"is_study": QUESTION, **({"fits_task": FITS} if task else {})},
        request_options=options(8),
    )
    return float(response.answers["is_study"].noul), float(response.answers["fits_task"].noul) if task else None
