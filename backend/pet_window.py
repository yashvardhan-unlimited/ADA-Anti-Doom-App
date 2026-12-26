"""ADA's robot on the screen: its place, its movements and the panel where I tell it what to do. Tk thread only.

The robot never takes the focus, and clicks next to it go through to the app behind it. Only the panel's text box
takes the focus, when I click into it.
"""
import ctypes
import time
import tkinter as tk
from ctypes import wintypes
from tkinter.font import Font

from PIL import Image, ImageTk

from . import background
from .logo import CLEAR
from .pet import HIDDEN, IDLE
from .pet_art import GRID, HIGH, SIT, TOP, WIDE, Design, draw, headroom
from .pet_moves import Motion, Mouse, aim, steady
from .ui import bare_window, close, font_for, look, panel
from .window import mark

FAST, SLOW = 1 / 15, 1 / 5     # seconds between two pictures: while something moves, and otherwise
LONGEST = 4.5                  # squares that its head can go up from where it sits
AWAY_SECONDS = 1.5             # the panel closes when the pointer has been elsewhere for so long
WALK_SPEED = 2.5               # times its own size per second
POLL = 0.05                    # how often it looks where the mouse is
OPEN_AFTER = 0.3               # after my click it bounces, and then its panel opens
STAY_SECONDS, MOST_STAY = 3, 15  # in the middle of the screen, when the feed locks

user32, shcore = ctypes.WinDLL("user32"), ctypes.WinDLL("shcore")
user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
user32.MonitorFromPoint.restype = wintypes.HMONITOR
user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.c_void_p]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.c_void_p]
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
shcore.GetDpiForMonitor.argtypes = [wintypes.HMONITOR, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p]
WS_CAPTION = 0x00C00000


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("whole", wintypes.RECT), ("work", wintypes.RECT), ("flags", wintypes.DWORD)]


NOTHING, MAIN_ONE, NEAREST = 0, 1, 2  # what to answer if there is no monitor there


def monitor_at(x, y, otherwise=NOTHING):
    """(area without the taskbar, scale, whole area) of the monitor there, or None."""
    monitor = user32.MonitorFromPoint(wintypes.POINT(x, y), otherwise)
    if not monitor:
        return None
    info, dpi = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO)), wintypes.UINT(96)
    user32.GetMonitorInfoW(monitor, ctypes.byref(info))
    shcore.GetDpiForMonitor(monitor, 0, ctypes.byref(dpi), ctypes.byref(wintypes.UINT()))
    area = lambda r: (r.left, r.top, r.right, r.bottom)
    return area(info.work), dpi.value / 96, area(info.whole)


def covers(window, screen):
    """Does this area fill the whole monitor?"""
    return window[0] <= screen[0] and window[1] <= screen[1] and window[2] >= screen[2] and window[3] >= screen[3]


def is_fullscreen(screen):
    """Does the window in front fill this monitor, as a film does? A maximised window has a title bar, so it doesn't count."""
    front, rect, kind = user32.GetForegroundWindow(), wintypes.RECT(), ctypes.create_unicode_buffer(32)
    if not front or user32.GetWindowLongW(front, -16) & WS_CAPTION == WS_CAPTION:
        return False
    user32.GetClassNameW(front, kind, 32)
    user32.GetWindowRect(front, ctypes.byref(rect))
    return kind.value not in ("Progman", "WorkerW") and covers((rect.left, rect.top, rect.right, rect.bottom), screen)


# --- Where things go. A place is where the robot's feet are: the middle of its lower edge ---

def home(area, size):
    return area[2] - size * 2 // 3, area[3]


def inside(feet, area, size):
    """The nearest place where the whole robot is on the screen."""
    x1, y1, x2, y2 = area
    return max(x1 + size // 2, min(feet[0], x2 - size // 2)), max(y1 + size, min(feet[1], y2))


def beside(middle, width, area):
    """The left edge of something this wide around the middle, without leaving the screen."""
    return max(area[0], min(middle - width // 2, area[2] - width))


class Pet:
    def __init__(self, root, get_place, save_place, helper, open_page, hide):
        """get_place() -> my (x, y) or None. helper: pet_talk.Helper. open_page(name) and hide() are for the panel."""
        self.root, self.get_place, self.save_place = root, get_place, save_place
        self.helper, self.open_page, self.on_hide = helper, open_page, hide
        self.window = bare_window(root, "ADA's robot")
        self.plate = tk.Label(self.window, bg=look.box, fg=look.text, bd=0, highlightthickness=1, justify="left")
        self.robot = tk.Label(self.window, bg=CLEAR, bd=0, cursor="hand2")
        for part in (self.plate, self.robot):
            part.bind("<ButtonPress-1>", self.press)
            part.bind("<B1-Motion>", self.drag)
            part.bind("<ButtonRelease-1>", self.release)
        self.feet = self.shown = self.placed = self.grab = self.talk = None
        self.photo = None
        self.photo_size, self.drawn, self.top, self.right = 0, 0.0, 0, True
        self.motion, self.mouse, self.opens = Motion(), Mouse(), None
        self.aimed, self.hunted, self.pull, self.pulls = (0.0, 0.0), 0.0, 0.0, []
        self.battery, self.line, self.task = 0, "", ""
        self.name, self.design, self.size, self.level = "ADA", Design(), 1, "normal"
        self.lost = False     # set by any thread: forget the place and go home
        self.stand_in = None  # (the panel, the window behind it) while I type. For the watcher: that window still counts
        self.trip = None  # (where from, when it began, when it arrived, when it left again)

    def close(self):
        self.close_talk()
        close(self.window)

    def hide(self):
        if self.shown:
            self.close_talk()
            self.window.withdraw()
            self.shown = self.placed = self.grab = self.feet = self.trip = self.opens = None

    def walk(self):
        """The feed just locked: go to the middle, wait there while ADA speaks, and go home."""
        if self.shown and not self.grab and not self.talk:
            self.trip = self.feet, time.monotonic(), None, None

    @property
    def walking(self):
        return bool(self.trip)

    @property
    def typing(self):
        """Am I typing in its own panel?"""
        return bool(self.talk and self.talk.is_typing())

    @property
    def working(self):
        """Is it busy with what I typed there?"""
        return bool(self.talk and self.talk.asked and not self.talk.answer)

    @property
    def held(self):
        return bool(self.grab and self.grab[2])

    def screen(self):
        """The whole area of the monitor it is on, for is_fullscreen."""
        return monitor_at(*(self.feet or (0, 0)), MAIN_ONE)[2]

    def update(self, act, battery, line, task, robot, card=None, studying=False, taps=0.0, worry=0.0):
        """Called all the time. Returns after how many seconds it wants the next call.

        act, taps and worry: from pet.py and pet_senses.py. line: what ADA says right now. robot: my choices on the Bot page. card: ADA's card on screen, which stays on top."""
        if act.does == HIDDEN:
            self.hide()
            return POLL
        now, new, motion = time.monotonic(), not self.shown, self.motion
        if self.talk:
            self.talk.watch(now)
        if new or self.lost:
            self.feet, self.lost = self.get_place(), False
        self.battery, self.line, self.task = battery, line, task
        self.name, self.size, self.level = robot["name"] or "ADA", robot["size"] / 100, robot["moves"]
        self.design = Design(*(robot[part] for part in Design._fields))
        self.feel(now)
        if self.opens and now >= self.opens:
            self.opens, self.talk = None, Talk(self)
        if act.does == IDLE and not (self.level == "calm" or studying or self.talk or self.grab or motion.move) and self.mouse.rushes() and now > self.hunted + 8:
            self.hunted = now
            motion.play("hunt", now, 1 if self.mouse.seen[-1][1] > 0 else -1)
        elif not motion.move:  # its next walk goes where there is room
            motion.side = -1 if self.right else 1
        changed = act != motion.act
        busy = motion.plan(now, act, self.aimed, self.level, studying, self.mouse.purrs(now), taps, self.pull if self.held else None,
                           bool(self.talk or self.grab), worry, "walk" if self.trip else "")
        wait = self.drawn + (FAST if busy or self.trip else SLOW) - now
        if wait > 0 and not (new or changed):
            return min(wait, POLL)
        self.show(now)
        if new:
            self.window.deiconify()
            if card:
                card.lift()
        return POLL

    def feel(self, now):
        """Where the mouse is."""
        pointer = self.root.winfo_pointerxy()
        size = round(GRID * max(1, self.photo_size))
        feet = self.feet or (0, 0)
        self.mouse.see(now, (pointer[0] - feet[0]) / size, (pointer[1] - feet[1]) / size)
        self.aimed = aim(pointer, (feet[0], feet[1] - size * 5 // 8), size)
        self.pull *= 0.8  # my hand slows down

    def show(self, now):
        """Draw it again, but only what changed."""
        found = self.feet and monitor_at(self.feet[0], self.feet[1] - 1, NEAREST if self.grab else NOTHING)
        area, scale, _ = found or monitor_at(0, 0, MAIN_ONE)
        size = max(GRID, round(GRID * 4 * scale * self.size))
        k = size / GRID
        if not found:  # no place yet, or that monitor is gone
            self.feet = home(area, size)
        self.feet = inside(self.feet, area, size)
        self.right = self.feet[0] > (area[0] + area[2]) // 2
        figure = self.motion.figure(now)
        self.drawn = now
        x, y = self.feet
        if self.trip:
            (x, y), stands = self.step_of_trip(now, area, size)
            if stands:
                figure = figure._replace(legs="stand", mouth="talk" if self.line else "sad")
        else:
            x = inside((x + round(self.motion.at["aside"] * size), y), area, size)[0]
            y -= round(self.motion.up * size)
        picture = self.design, self.battery, steady(figure, k), k
        if picture != self.shown:
            self.paint(draw(*picture), k)
            self.shown = picture
        words, room = self.line or self.task, headroom(self.design, figure.worn)
        rise = max(0, figure.neck - 0.5) + SIT - figure.down  # my task stays above its head
        placed = words, bool(self.line), (x, y), k, area, round(rise * k), room, look.name
        if placed != self.placed:
            self.placed = placed
            self.arrange(words, area, (x, y), k, room, round(rise * k), scale)

    def step_of_trip(self, now, area, size):
        """(its place on the way, is it standing)"""
        start, began, arrived, left = self.trip
        middle = (area[0] + area[2]) // 2, area[3]
        long = max(abs(middle[0] - start[0]), abs(middle[1] - start[1]), 1) / (WALK_SPEED * size)
        between = lambda a, b, part: tuple(round(m + (n - m) * part) for m, n in zip(a, b))
        if arrived is None:
            if now - began < long:
                return between(start, middle, (now - began) / long), False
            arrived = now
        if left is None:
            stayed = now - arrived
            if stayed < STAY_SECONDS or (self.line and stayed < MOST_STAY):
                self.trip = start, began, arrived, None
                return middle, True
            left = now
        self.trip = start, began, arrived, left
        if now - left < long:
            return between(middle, start, (now - left) / long), False
        self.trip = None
        return start, True

    def paint(self, image, k):
        flat = Image.new("RGB", image.size, CLEAR)
        flat.paste(image, (0, 0), image)
        if self.photo and self.photo_size == k and self.photo.height() == flat.height:
            self.photo.paste(flat)  # the same picture with other pixels, so nothing piles up
            return
        self.photo, self.photo_size = ImageTk.PhotoImage(flat, master=self.window), k
        self.robot.config(image=self.photo)
        self.window.images[:] = [self.photo]

    def arrange(self, words, area, feet, k, room, rise, scale):
        """The task or the bubble above the head. At the edge of the screen the words move aside, and the robot stays."""
        px, wide, high = lambda n: round(n * scale), round(WIDE * k), round(HIGH * k)
        free = round((TOP + 2.5 + SIT - room) * k) - px(2)  # the empty part of the picture above its hat
        left, right, above, plate = feet[0] - wide // 2, feet[0] - wide // 2 + wide, 0, 0
        if words:
            if not self.line and len(words) > 28:
                words = words[:27].rstrip() + "…"
            style = (15, 10, 7, look.main) if self.line else (12, 6, 2, look.edge[1])
            self.plate.config(text=words, font=font_for(words, px(style[0])), padx=px(style[1]), pady=px(style[2]),
                              highlightbackground=style[3], wraplength=px(260), bg=look.box, fg=look.text)
            broad, plate = self.plate.winfo_reqwidth(), self.plate.winfo_reqheight()
            at = beside(feet[0], broad, area)
            left, right = min(left, at), max(right, at + broad)
            above = max(0, plate + round(LONGEST * k) - free)  # so much more room than the picture has
        self.robot.place(x=feet[0] - wide // 2 - left, y=above)
        if words:
            self.plate.place(x=at - left, y=above + free - plate - rise)
            self.plate.lift()
        else:
            self.plate.place_forget()
        self.top = feet[1] - high + free - plate
        self.window.geometry(f"{right - left}x{above + high}+{left}+{feet[1] - high - above}")

    # --- The mouse ---

    def press(self, event):
        if not self.trip:
            self.grab = (event.x_root, event.y_root), self.feet, False

    def drag(self, event):
        if not self.grab:
            return
        (x, y), feet, moving = self.grab
        dx, dy = event.x_root - x, event.y_root - y
        if moving or max(abs(dx), abs(dy)) > 5:  # a hand that shakes a little still clicks
            self.close_talk()
            now = time.monotonic()
            was = self.feet[0]
            self.grab, self.feet = ((x, y), feet, True), (feet[0] + dx, feet[1] + dy)
            step = (self.feet[0] - was) / (GRID * max(1, self.photo_size))
            self.pull = max(-9, min(9, self.pull * 0.7 + step * 8))  # it swings behind my hand
            if abs(step) > 0.03 and (not self.pulls or step * self.pulls[-1][1] < 0):
                self.pulls = [p for p in self.pulls if now - p[0] < 1.5] + [(now, step)]
            self.motion.plan(now, self.motion.act, hold=self.pull)
            if now >= self.drawn + FAST:
                self.show(now)

    def release(self, _event):
        moved, was, self.grab = self.grab and self.grab[2], self.grab, None
        if moved:
            now = time.monotonic()
            self.motion.play("dizzy" if len(self.pulls) >= 5 else "land", now)  # I shook it
            self.pulls, self.pull = [], 0.0
            self.show(now)
            self.save_place(self.feet)
        elif self.talk:
            self.close_talk()
        elif was:
            now = time.monotonic()
            self.motion.play("bounce", now)
            self.opens = now + OPEN_AFTER

    def close_talk(self):
        if self.talk:
            talk, self.talk = self.talk, None
            talk.close()


class Talk:
    """The panel: one line to tell the robot something, the next tasks to tick off, and three buttons."""
    HINT = "Add a task, or tell me what to do"

    def __init__(self, pet):
        self.pet, self.helper = pet, pet.helper
        self.area, self.scale, _ = monitor_at(pet.feet[0], pet.feet[1] - 1, MAIN_ONE)
        self.window = bare_window(pet.root, "ADA's panel")
        self.handle = int(self.window.wm_frame(), 16)
        mark(self.handle)
        self.focused = False
        self.asked = self.answer = None
        self.near, self.typed = time.monotonic(), 0.0
        self.said, self.undo, self.rows = "", None, None
        self.build()

    def px(self, n):
        return round(n * self.scale)

    # --- Drawing ---

    def button(self, parent, text, command, first=False, small=False):
        px, font = self.px, Font(self.window, ("Segoe UI", -self.px(13), "bold"))
        size = font.measure(text) + px(24), px(32)
        still, lit = (self.picture(panel(size, px(8), *colours, look.box)) for colours in (look.first if first else look.other))
        button = tk.Button(parent, text=text, command=command, image=still, compound="center", relief="flat", bd=0, font=font,
                           highlightthickness=0, padx=0, pady=0, cursor="hand2", takefocus=0,
                           bg=look.box, activebackground=look.box, fg="white" if first else look.text, activeforeground="white" if first else look.text)
        button.bind("<Enter>", lambda _: button.config(image=str(lit)))
        button.bind("<Leave>", lambda _: button.config(image=str(still)))
        return button

    def picture(self, image):
        self.window.images.append(ImageTk.PhotoImage(image, master=self.window))
        return self.window.images[-1]

    def build(self):
        px, pet = self.px, self.pet
        self.card = tk.Frame(self.window, bg=CLEAR)
        self.card.pack()
        self.frame = tk.Label(self.card, bd=0, bg=CLEAR)
        self.frame.place(x=0, y=0)
        self.box = tk.Frame(self.card, bg=look.box)
        self.box.pack(padx=px(18), pady=px(16))
        tk.Label(self.box, text=pet.name, bg=look.box, fg=look.text, font=(look.head, -px(18)), anchor="w").pack(fill="x")
        tk.Label(self.box, text=self.helper.scrolls(), bg=look.box, fg=look.soft, font=("Segoe UI", -px(13)), anchor="w").pack(fill="x")
        self.entry = tk.Entry(self.box, width=34, bg=look.entry, fg=look.soft, insertbackground=look.main, relief="flat", bd=px(6),
                              font=("Segoe UI", -px(15)), highlightthickness=1, highlightbackground=look.field, highlightcolor=look.main)
        self.entry.insert(0, self.HINT)
        self.entry.hinting = True
        self.entry.pack(fill="x", pady=(px(10), px(6)))
        self.entry.bind("<Button-1>", self.take_focus)
        self.entry.bind("<Return>", self.send)
        self.entry.bind("<Escape>", lambda _: pet.close_talk())
        self.entry.bind("<Key>", self.key)
        self.reply = tk.Frame(self.box, bg=look.box)
        self.reply.pack(fill="x")
        self.list = tk.Frame(self.box, bg=look.box)
        self.list.pack(fill="x")
        row = tk.Frame(self.box, bg=look.box)
        row.pack(fill="x", pady=(px(10), 0))
        studying = self.helper.tracker.session
        for n, (text, command) in enumerate([
                ("Stop studying" if studying else "Start studying", lambda: self.order("stop studying" if studying else "start studying")),
                ("Open ADA", lambda: self.leave(lambda: pet.open_page(""))),
                ("Hide robot", lambda: self.leave(pet.on_hide))]):
            self.button(row, text, command, first=n == 0).pack(side="left", padx=(0, px(6)))
        self.fill()

    def fill(self):
        """What changes: the answer and the next tasks. Then the frame has to fit again."""
        px = self.px
        for part in (*self.reply.winfo_children(), *self.list.winfo_children()):
            part.destroy()
        if self.said:
            tk.Label(self.reply, text=self.said, bg=look.box, fg=look.main, font=font_for(self.said, px(14)), anchor="w", justify="left",
                     wraplength=px(300)).pack(side="left", fill="x")
            if self.undo is not None:
                self.word(self.reply, "Undo", lambda: self.order("undo")).pack(side="right", anchor="n")
        self.rows = self.helper.coming()[:3]
        for task in self.rows:
            line = tk.Frame(self.list, bg=look.box)
            line.pack(fill="x", pady=(px(4), 0))
            self.word(line, "\u2610", lambda task=task: self.tick(task), 18).pack(side="left", padx=(0, px(6)))
            title = task["title"] if len(task["title"]) <= 30 else task["title"][:29].rstrip() + "…"
            tk.Label(line, text=title, bg=look.box, fg=look.text, font=font_for(title, px(14)), bd=0).pack(side="left")
            tk.Label(line, text=self.helper.time_of(task), bg=look.box, fg=look.soft, font=("Segoe UI", -px(13)), bd=0).pack(side="right", padx=(px(12), 0))
        self.place()

    def word(self, parent, text, command, size=14):
        """A button that is only a word."""
        return tk.Button(parent, text=text, command=command, relief="flat", bd=0, highlightthickness=0, padx=self.px(3), pady=0, takefocus=0,
                         cursor="hand2", bg=look.box, fg=look.link, activebackground=look.lit, activeforeground=look.text, font=("Segoe UI", -self.px(size)))

    def place(self):
        self.window.update_idletasks()
        size, px, feet, area = (self.card.winfo_reqwidth(), self.card.winfo_reqheight()), self.px, self.pet.feet, self.area
        self.back = ImageTk.PhotoImage(panel(size, px(14), (look.box, look.box), look.edge, CLEAR), master=self.window)
        self.frame.config(image=self.back)
        self.frame.lower()
        top = self.pet.top - size[1] - px(4)
        if top < area[1]:  # no room above
            top = feet[1] + px(4) if feet[1] + px(4) + size[1] <= area[3] else area[1]
        self.window.geometry(f"+{beside(feet[0], size[0], area)}+{top}")
        self.window.deiconify()

    # --- The text box ---

    def take_focus(self, _event=None):
        """Only now: I clicked into the text box, so I want to type."""
        front = user32.GetForegroundWindow()
        if front != self.handle:
            self.pet.stand_in = self.handle, front
        if self.entry.hinting:
            self.entry.hinting = False
            self.entry.delete(0, "end")
            self.entry.config(fg=look.text)
        self.window.focus_force()
        self.entry.focus_set()

    def key(self, _event):
        self.typed = time.monotonic()  # for the robot, which types along. Which key it was doesn't matter

    def is_typing(self):
        return time.monotonic() - self.typed < 0.8

    def send(self, _event=None):
        text = "" if self.entry.hinting else self.entry.get()
        if text.strip():
            self.order(text)

    def order(self, text):
        """Sarvam may take a few seconds, so another thread does it. It only leaves its answer here."""
        if self.asked:
            return
        self.asked = text

        def work():
            self.answer = self.helper.do(text)
        background.run(work)

    def tick(self, task):
        try:
            self.helper.tick(task)
            self.said, self.undo = f"{task['title']} done.", (self.helper.planner.message() or {}).get("undo")
        except Exception as why:  # it changed a moment ago
            self.said, self.undo = str(why), None
        self.fill()

    def leave(self, command):
        self.pet.close_talk()
        command()

    # --- Every moment ---

    def watch(self, now):
        if self.answer:
            answer, self.asked, self.answer = self.answer, None, None
            if answer.page:
                return self.leave(lambda: self.pet.open_page(answer.page))
            if answer.hide:
                return self.leave(self.pet.on_hide)
            self.said, self.undo, self.near = answer.text, answer.undo, now
            if not self.entry.hinting:
                self.entry.delete(0, "end")
                self.entry.insert(0, answer.again)
            self.fill()
        front = user32.GetForegroundWindow()
        if self.focused and front != self.handle:  # I went on with something else
            return self.pet.close_talk()
        self.focused = front == self.handle
        x, y = self.pet.root.winfo_pointerxy()
        for one in (self.pet.window, self.window):
            left, top, room = one.winfo_x(), one.winfo_y(), 24
            if left - room <= x <= left + one.winfo_width() + room and top - room <= y <= top + one.winfo_height() + room:
                self.near = now
        if not self.focused and not self.asked and now - self.near > AWAY_SECONDS:
            self.pet.close_talk()

    def close(self):
        if self.pet.stand_in and user32.GetForegroundWindow() == self.handle:
            user32.SetForegroundWindow(self.pet.stand_in[1])  # back to where I was typing before
        self.pet.stand_in = None
        close(self.window)
        self.back = None
