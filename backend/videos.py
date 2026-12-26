"""Is this YouTube video study or a distraction? Prism decides once for each video and task, and I can overrule it."""
import logging
import re
from dataclasses import dataclass

from . import background, rules, sarvam
from .sarvam import prism

STUDY, DISTRACTION, UNSURE = "study", "distraction", "unsure"
ASIDE = "aside"  # study, but not for the current task
STUDY_FROM, DISTRACTION_UP_TO = 0.70, 0.30

SETTLE_SECONDS = 2     # after the address changes, the window shows the old title for a moment
CHANNEL_SECONDS = 15   # how long to wait for the channel, which is hidden while an ad plays
RETRY_SECONDS = 60
NO_KEY_SECONDS = 5     # look again soon, because I may just have added one


def video_id(url):
    """The ID in a YouTube video or Shorts address, or None for any other page. Reels have none."""
    match = re.match(r"(?:https?://)?(?:www\.|m\.)?youtube\.com/watch\?(?:[^#]*&)?v=([\w-]+)", url)
    found = match[1] if match else rules.short_id(url)
    return found if found and not found.startswith(rules.REEL) else None


def clean_title(window_title):
    """'(3) Some video - YouTube - Google Chrome' -> 'Some video'. Empty while the page is loading."""
    title, found, _ = window_title.rpartition(" - YouTube")
    return re.sub(r"^\(\d+\+?\) ", "", title).strip() if found else ""


def label_of(video):
    if video["mine"] is not None:
        return STUDY if video["mine"] else DISTRACTION
    if video["study"] >= STUDY_FROM:
        return STUDY
    return DISTRACTION if video["study"] <= DISTRACTION_UP_TO else UNSURE


def task_key(title):
    return " ".join(title.lower().split())


def is_aside(store, video, task):
    """Is this a lesson that has nothing to do with my task? Never if I corrected it myself."""
    answer = store.answer(video["id"], task_key(task))
    return bool(video["mine"] is None and answer and answer[1] is not None and answer[1] <= DISTRACTION_UP_TO
                and label_of(video) == STUDY)


@dataclass
class Visit:
    video: tuple  # the video and the task
    title: str
    since: float
    done: bool = False  # this visit has had its card, or doesn't need one


class Judge:
    def __init__(self, store, ask=prism.study_probability, run=background.run):
        self.store, self.ask, self.run = store, ask, run
        self.visits = {}  # tab -> Visit
        self.busy = set()
        self.retry_at = 0.0

    def label(self, video):
        row = self.store.video(video)
        return label_of(row) if row else None

    def correct(self, video, study):
        self.store.correct_video(video, study)

    def leave(self, tab):
        self.visits.pop(tab, None)

    def see(self, tab, video, title, get_channel, task, now):
        """This tab shows this video. Returns the card to show: 'distraction', 'unsure', 'aside' or None."""
        visit, about = self.visits.get(tab), (video, task_key(task))
        if not visit or visit.video != about:
            since = visit.since if visit and visit.video[0] == video else now  # only my task changed
            visit = self.visits[tab] = Visit(about, title, since)
        elif visit.title != title:
            visit.title, visit.since = title, now
        if visit.done:
            return None

        row, answer = self.store.video(video), self.store.answer(*about)
        if row and (row["mine"] is not None or answer):
            visit.done = True
            if answer and row["study"] != answer[0]:  # it was about another task last time
                self.store.add_video(video, row["title"], row["channel"], answer[0])
                row["study"] = answer[0]
            label = label_of(row)
            if label == DISTRACTION:
                return DISTRACTION
            if label == UNSURE and not row["asked"]:
                self.store.mark_asked(video)
                return UNSURE
            return ASIDE if is_aside(self.store, row, task) else None

        waited = now - visit.since
        if not title or waited < SETTLE_SECONDS or video in self.busy or now < self.retry_at:
            return None
        channel = get_channel()
        if channel or waited >= CHANNEL_SECONDS:
            self.busy.add(video)
            self.run(self._check, video, title, channel, task, now)
        return None

    def _check(self, video, title, channel, task, now):
        try:
            study, fits = self.ask(title, channel, task)
            study = max(study, fits or 0)  # what my task needs is study, whatever it is
            self.store.add_video(video, title, channel, study)
            self.store.add_answer(video, task_key(task), study, fits)
        except sarvam.NoKey:
            self.retry_at = now + NO_KEY_SECONDS
        except Exception as error:
            logging.warning("Prism: %s", sarvam.describe(error))
            self.retry_at = now + RETRY_SECONDS
        finally:
            self.busy.discard(video)
