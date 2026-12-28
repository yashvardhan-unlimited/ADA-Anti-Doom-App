"""The website where anyone can try ADA: the pages in web/ and two requests. One small service on one address.

It has no database and no log of what visitors write. The Sarvam key comes from the host's environment and stays here.
"""
import logging
import os
import threading
import time
from datetime import datetime
from pathlib import Path

if hasattr(time, "tzset"):  # hosts run on UTC, and "6 baje" is a time in India. Windows can't do this and needn't
    os.environ["TZ"] = "Asia/Kolkata"
    time.tzset()

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from backend import sarvam, themes
from backend.planner.planner import Refused
from backend.sarvam import planner_llm
from scripts import make_site

from . import trial

LOGO = Path(__file__).parents[1] / "backend" / "dashboard" / "logo.svg"
SITE = "https://anti-doom-app.vercel.app"  # its Try page asks this service too. No other website may
FILES = {"/": ("try.html", "text/html"), "/style.css": ("style.css", "text/css"), "/app.js": ("app.js", "text/javascript"),
         "/look.js": ("look.js", "text/javascript"), "/server.js": ("server.js", "text/javascript"), "/examples.js": ("examples.js", "text/javascript")}
HEADERS = {"X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-cache",
           "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; "
                                      "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"}
LARGEST = 150_000  # bytes in one request
AI_SECONDS = 25    # for one answer in all. After that the rules take over

WHY = {"visitor": "You have used today's Sarvam tries on this page, so ADA's own rules did this.",
       "day": "This page has used up Sarvam for today, so ADA's own rules did this.",
       "failed": "Sarvam didn't answer, so ADA's own rules did this.",
       "off": "Sarvam is off on this page, so ADA's own rules did this."}


class Limits:
    """Counts until midnight, in memory only.

    ponytail: the counts start again when the host restarts the service. A database would keep them, and visitors' addresses too.
    """

    def __init__(self, asks=10, asks_in_all=200, requests=300, requests_in_all=20_000, clock=time.time):
        self.most, self.clock, self.lock = (asks, asks_in_all, requests, requests_in_all), clock, threading.Lock()
        self.day, self.asked, self.came, self.closed_until = None, {}, {}, 0

    def _count(self, counts, who, most, in_all):
        """"" if there is room, or else whose limit is reached."""
        with self.lock:
            today = datetime.fromtimestamp(self.clock()).date()
            if today != self.day:
                self.day, self.asked, self.came = today, {}, {}
            counts = getattr(self, counts)
            if counts.get("", 0) >= in_all:
                return "day"
            if counts.get(who, 0) >= most:
                return "visitor"
            counts[who], counts[""] = counts.get(who, 0) + 1, counts.get("", 0) + 1
            return ""

    def request(self, who):
        return self._count("came", who, self.most[2], self.most[3])

    def ask(self, who):
        if self.clock() < self.closed_until:
            return "failed"
        return self._count("asked", who, self.most[0], self.most[1])

    def refused(self, error):
        """The key or the credits are the problem: asking again at once is pointless."""
        if getattr(error, "status_code", None) in sarvam.REFUSED:
            self.closed_until = self.clock() + 600


def visitor(request):
    """The host's proxy writes the address of the visitor here. It can be forged, so there is a limit for everybody too."""
    sent = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return (sent or (request.client.host if request.client else "") or "?")[:64]


class Words(BaseModel):
    text: str = Field(min_length=1, max_length=600)


class Missed(BaseModel):
    plan: trial.Saved
    block: trial.Id


def create_app(limits=None, understand=planner_llm.understand, choose=planner_llm.choose, clock=time.time):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    limits = limits or Limits(asks_in_all=int(os.environ.get("ADA_ASKS_PER_DAY", 200)))
    files = {path: (make_site.page(name, on=True).encode(), kind)  # also while the switch is off, to look at it here first
             for path, (name, kind) in FILES.items()}
    files["/logo.svg"] = LOGO.read_bytes(), "image/svg+xml"
    files["/theme.css"] = themes.website().encode(), "text/css"

    def with_sarvam(request, job, *args):
        """(the answer or None, why there is none)"""
        if not os.environ.get("SARVAM_API_KEY"):
            return None, "off"
        full = limits.ask(visitor(request))
        if full:
            return None, full
        try:
            return sarvam.time_limit(AI_SECONDS)(job)(*args), ""
        except Exception as error:
            logging.warning("Sarvam: %s", sarvam.describe(error))  # never the words
            limits.refused(error)
            return None, "failed"

    @app.middleware("http")
    async def guard(request: Request, go_on):
        size = request.headers.get("content-length", "")
        if request.method == "POST" and not (size.isdigit() and int(size) <= LARGEST):
            answer = JSONResponse({"detail": "That is too much for this page."}, status_code=413)
        elif request.method == "POST" and limits.request(visitor(request)):
            answer = JSONResponse({"detail": "That was a lot for one day. Please come back tomorrow, or try the Windows app."}, status_code=429)
        else:
            answer = await go_on(request)
        answer.headers.update(HEADERS)
        return answer

    app.add_middleware(CORSMiddleware, allow_origins=[SITE], allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

    @app.exception_handler(Refused)
    async def refused(request: Request, why: Refused):
        return JSONResponse({"detail": str(why)}, status_code=422)

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.post("/api/plan")
    def plan(words: Words, request: Request):
        now = clock()
        forms, why = with_sarvam(request, understand, words.text, now)
        by = sarvam.who(forms) if forms else "ADA's rules"
        made = trial.make(forms or trial.by_rules(words.text, now), now)
        return {**made, "by": by, "rules": WHY.get(why, "")}

    @app.post("/api/missed")
    def missed(what: Missed, request: Request):
        why = []

        def ask(*situation):
            choices, reason = with_sarvam(request, choose, *situation)
            why.append(reason)
            return choices or []
        found = trial.missed(what.plan, what.block, ask)
        return {**found, "by": found["by"] or "ADA's rules", "rules": WHY.get(why[0], "") if why else ""}

    def page(path):
        body, kind = files[path]
        return lambda: Response(body, media_type=kind)
    for path in files:
        app.get(path)(page(path))
        app.head(path)(page(path))
    return app


app = create_app()
