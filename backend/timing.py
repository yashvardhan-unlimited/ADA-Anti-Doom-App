"""How long things take. ADA_DEMO=1 makes the waits shorter for a demo, and changes nothing else."""
import os

DEMO = os.environ.get("ADA_DEMO") == "1"


def _pick(normal, demo):
    return demo if DEMO else normal


LOCK_SECONDS = _pick(60 * 60, 2 * 60)       # the Shorts feed stays locked
BREAK_SECONDS = _pick(5 * 60, 60)           # a longer break is a distraction
DRIFT_SECONDS = _pick(60, 15)               # distracted this long after pausing a study video: remind me
NUDGE_GAP_SECONDS = _pick(10 * 60, 60)      # and not again before this

ANSWER_SECONDS = _pick(5 * 60, 30)          # how long ADA waits for "Did you finish?"
SNOOZE_SECONDS = _pick(10 * 60, 60)         # "In 10 minutes"
MORE_SECONDS = _pick(15 * 60, 2 * 60)       # "Still working"
MOMENT_SECONDS = _pick(30 * 60, 2 * 60)     # a moment that isn't ticked after this is missed
PREPARE_SECONDS = _pick(60, 20)             # make the voice this long before it's needed
STEP_SECONDS = _pick(5 * 60, 60)            # ADA starts tasks at :00, :05, :10...
SHORTEST_TASK = _pick(5, 1)                 # minutes


def minutes_text(seconds):
    minutes = round(seconds / 60)
    return f"{minutes} minute" + ("" if minutes == 1 else "s")
