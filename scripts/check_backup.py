"""Three live calls to Gemma 4, the backup for Sarvam 105B: planning from words, a missed task, and talking. Never prints the key.

    .venv\\Scripts\\python scripts\\check_backup.py

105B is told to fail here, on this laptop, and isn't asked. Everything happens in memory: your timetable stays as it is.
"""
import logging
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from backend import sarvam
from backend.planner.rearrange import clock, miss, rearrange
from backend.planner.schedule import SESSION, Hours, Plan, Task, settle
from backend.sarvam import companion, planner_llm

real = planner_llm._ask
NOON = datetime.now().replace(hour=12, minute=0, second=0, microsecond=0)
TODAY, HOURS = str(NOON.date()), Hours(("09:00", "23:30"), ("09:00", "23:30"))


def without_105b(messages, model=planner_llm.MODEL, **more):
    if model == planner_llm.MODEL:
        raise TimeoutError("told to fail")
    return real(messages, model=model, **more)


def planning():
    tasks = planner_llm.understand("Aaj DSA padhna hai 2 ghante, phir gym 7 baje. Kal 5 baje tak lab report submit karni hai", NOON.timestamp())
    dsa, gym, lab = tasks
    tomorrow = str((NOON + timedelta(days=1)).date())
    assert dsa["minutes"] == 120 and gym["start"] == "19:00" and lab["due"] == f"{tomorrow}T17:00", tasks
    return sarvam.who(tasks), "DSA for 2 hours, gym at 7 PM, lab report due tomorrow at 5 PM"


def a_missed_task():
    start = NOON.timestamp()
    plan = settle(Plan().with_task(Task("DSA", SESSION, TODAY, 60, start=start, priority="high"), Task("Gym", SESSION, TODAY, 60, start=start + 7 * 3600)), start, HOURS)
    now, lost = start + 3700, next(b for b in plan.blocks if b.start == start)
    plan = miss(plan, lost)
    choices = planner_llm.choose(plan, now, HOURS)
    after, changes = rearrange(plan, now, HOURS, choices)  # raises if a choice breaks one of ADA's rules
    return sarvam.who(choices), f"DSA moved to {clock(changes[0].start)}, because: {choices[0].reason}"


def talking():
    today = {"tasks": [{"id": "t1", "title": "DSA", "type": "session", "priority": "medium", "state": "planned", "time": "17:00 to 18:00"}],
             "free_minutes_left": 300, "app_in_front": "browser", "studied_minutes": 20, "study_session_running": False}
    answer = companion.reply("DSA kal karte hain", today)
    assert [(step.do, step.task) for step in answer.steps] == [("move_task", "t1")], answer
    return answer.by, f"moves DSA, and says: {answer.say}"


def main():
    if not sarvam.read_key():
        sys.exit("FAIL  No key found. Add it in ADA's settings first.")
    planner_llm._ask = without_105b
    companion._ask = without_105b
    passed = 0
    for job in (planning, a_missed_task, talking):
        start, name = time.perf_counter(), job.__name__.replace("_", " ")
        try:
            by, found = job()
            assert by == "Gemma 4", by
            passed += 1
            print(f"PASS  {name}: {found}. {by}, {time.perf_counter() - start:.1f} s")
        except Exception as error:
            print(f"FAIL  {name}: {sarvam.describe(error)} after {time.perf_counter() - start:.1f} s")
    sys.exit(passed != 3)


if __name__ == "__main__":
    logging.disable()  # the lines about 105B are expected here
    main()
