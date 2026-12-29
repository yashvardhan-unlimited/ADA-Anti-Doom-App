"""All of my data in one file that I can keep or take to another laptop. The Sarvam key is never in it."""
import time

from .alarms import AlarmForm
from .goals import NewGoal
from .planner.planner import Refused
from .roadmap import Road
from .rules import clean_link

FORMAT = 1
WRONG = "That file isn't a backup from ADA, or it is damaged. Nothing was changed."


def make(store):
    return {"program": "ADA", "format": FORMAT, "made": time.strftime("%Y-%m-%d %H:%M"), **store.dump()}


def restore(store, data, check):
    """Put the data of this file in the place of mine. check() uses it, and raises an error if ADA can't work with it."""
    if data.get("program") != "ADA":
        raise Refused(WRONG)
    if data.get("format") != FORMAT:
        raise Refused("That backup is from a newer ADA. Update ADA first.")
    mine = store.dump(all_of_it=True)
    try:
        store.load(data)
        _look_through(store)
        check()
    except Exception as error:
        store.load(mine, all_of_it=True)
        check()
        raise Refused(WRONG) from error


def _look_through(store):
    """What the rest of ADA trusts, because normally only ADA writes it."""
    for alarm in store.get("alarms", []):
        AlarmForm(**{part: alarm[part] for part in ("time", "label", "days", "sound")})
        if not (isinstance(alarm["next"], (int, float)) and isinstance(alarm["on"], bool) and isinstance(alarm["id"], str)):
            raise ValueError("alarm")
    for goal in store.get("goals", []):
        NewGoal(**{part: goal[part] for part in ("kind", "text", "day")})
    for road in store.get("roadmaps", []):
        Road(**road)
    links = [task.get("link", "") for task in store.load_plan()[0]] + [store.get("task", {}).get("link", "")]
    if any(link and clean_link(link) != link for link in links):
        raise ValueError("link")
