"""ADA's two windows: a card that goes away by itself, and the cover for a Short that isn't allowed.

Neither one ever takes the focus, so the browser stays in front and typing elsewhere is never interrupted.
"""
import ctypes
import math
import time
import tkinter as tk
from ctypes import wintypes
from tkinter.font import Font
from types import SimpleNamespace

from PIL import Image, ImageDraw, ImageTk

from . import lines, logo, themes
from .logo import CLEAR
from .microphone import SECONDS
from .talk import ANSWER, LISTENING, THINKING
from .timing import SNOOZE_SECONDS

look = SimpleNamespace(language=lines.ENGLISH, man=False)  # the colours and the language of the next window, and is ADA a man?


def say(key, **blanks):
    """A line of a card in my language."""
    return lines.say(look.language, key, look.man, **blanks)


def font_for(text, size, font="Segoe UI", style="normal"):
    """Indian scripts get Windows' own font for them. With the others their signs above and below the line are cut off."""
    if any("\u0900" <= letter <= "\u0d7f" for letter in text):
        return "Nirmala UI", -size, "bold" if font != "Segoe UI" else style
    return font, -size, style


def wear(name):
    """Take the colours of this theme, such as "light-blue"."""
    if getattr(look, "name", "") == name:
        return
    c = themes.look(name)
    look.name = name
    look.behind, look.box, look.text, look.soft, look.main, look.link = c["bg"], c["box"], c["text"], c["soft"], c["main"], c["blue"]
    look.entry, look.field, look.lit = c["rail"], c["field"], c["grey"]
    look.armour = classic = name.startswith("classic")  # cut corners, or else round ones
    look.head = "Bahnschrift SemiBold" if classic else "Segoe UI Semibold"
    look.edge = (c["text"], c["edge"]) if classic else (c["edge"], c["edge"])
    # (fill, edge) as it is, and with the pointer on it. Each is (top colour, bottom colour)
    look.first = (((c["plate"], c["plate-end"]), (c["plate-shine"], c["plate-rim"])),
                  ((c["plate-lit"], c["plate-lit-end"]), (c["plate-shine"], c["plate-rim"])))
    look.other = (((c["grey"], c["raised"] if classic else c["grey"]), (c["field"], c["edge"]) if classic else (c["grey"], c["grey"])),
                  ((c["edge"], c["grey"]) if classic else (c["edge"], c["edge"]), (c["title"], c["shine"]) if classic else (c["edge"], c["edge"])))


wear("classic-green")

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.GetDpiForWindow.argtypes = [wintypes.HWND]
user32.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
SPI_GETWORKAREA = 0x0030
GWL_EXSTYLE = -20
COVER_WIDTH = 480
MICROPHONE = "#e5484d"  # red while it is on
NO_ACTIVATE, TOOL_WINDOW = 0x08000000, 0x00000080


def clock(ms):
    return time.strftime("%I:%M %p", time.localtime(ms / 1000)).lstrip("0")


def countdown(seconds):
    minutes, seconds = divmod(max(0, math.ceil(seconds)), 60)
    return f"{minutes // 60}:{minutes % 60:02}:{seconds:02}" if minutes >= 60 else f"{minutes}:{seconds:02}"


def scale_of(hwnd):
    return (user32.GetDpiForWindow(hwnd) or 96) / 96


def place_for(view):
    """(area, scale) for a card: the window in front, or the main monitor if there is no usable window."""
    if view:
        x1, y1, x2, y2 = view.area
        if x2 - x1 >= 200 and y2 - y1 >= 200:  # not the empty desktop or a minimised window
            return view.area, scale_of(view.hwnd)
    work = wintypes.RECT()  # the main monitor without the taskbar
    user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(work), 0)
    return (work.left, work.top, work.right, work.bottom), user32.GetDpiForSystem() / 96


def next_line(task_title):
    return say("next", task=task_title) if task_title else say("no_task")


def panel(size, cut, fill, edge, behind):
    """A plate with a thin edge, and two corners cut off or all of them round. fill and edge are (top colour, bottom colour)."""
    (w, h), whole = size, None
    if not look.armour:
        cut = min(cut * 0.7, h / 2)
    image = Image.new("RGB", (w * 4, h * 4), behind if look.armour or behind != CLEAR else edge[0])  # drawn larger and made small, for smooth edges
    for colours, i in ((edge, 0), (fill, 1.3)):
        c = cut + i * 0.41  # keeps the edge equally thick along the cut
        corners = [(c, i), (w - i, i), (w - i, h - c), (w - c, h - i), (i, h - i), (i, c)]
        mask = Image.new("L", image.size)
        if look.armour:
            ImageDraw.Draw(mask).polygon([(x * 4, y * 4) for x, y in corners], fill=255)
        else:
            ImageDraw.Draw(mask).rounded_rectangle([round(n * 4) for n in (i, i, w - i, h - i)], round((cut - i) * 4), fill=255)
        whole = whole or mask
        image.paste(logo.fade(image.size, *colours), mask=mask)
    image = image.resize(size, Image.LANCZOS)
    if behind == CLEAR and not look.armour:  # a see-through colour can't be mixed in, or a light card gets dark corners
        image.paste(behind, mask=whole.resize(size, Image.BOX).point(lambda part: 255 * (part < 128)))
    return image


def bare_window(root, title, behind=CLEAR):
    """A borderless window on top of the others that never takes the focus. It stays hidden until it is placed."""
    window = tk.Toplevel(root, bg=behind)
    window.withdraw()
    window.overrideredirect(True)
    window.attributes("-topmost", True)
    if behind == CLEAR:
        window.attributes("-transparentcolor", CLEAR)
    window.title(title)
    window.images = []  # Tk doesn't keep them alive by itself
    window.update_idletasks()
    handle = int(window.wm_frame(), 16)
    style = user32.GetWindowLongPtrW(handle, GWL_EXSTYLE)
    user32.SetWindowLongPtrW(handle, GWL_EXSTYLE, style | NO_ACTIVATE | TOOL_WINDOW)
    return window


def open_window(root, scale, title, big, detail, note, buttons, cover=False):
    """A card: the logo, then the words."""
    px = lambda n: round(n * scale)
    behind = look.behind if cover else CLEAR
    window = bare_window(root, title, behind)

    def picture(image):
        window.images.append(ImageTk.PhotoImage(image, master=window))
        return window.images[-1]

    card = tk.Frame(window, bg=behind)
    if cover:
        card.place(relx=0.5, rely=0.5, anchor="center")
    else:
        card.pack()
    box = tk.Frame(card, bg=look.box)
    box.pack(padx=px(22), pady=px(20))
    badge = Image.new("RGB", (px(56), px(56)), look.box)
    badge.paste(arrow := logo.draw(px(56)), mask=arrow)
    tk.Label(box, image=picture(badge), bd=0, bg=look.box).pack(side="left", anchor="n", padx=(0, px(18)))
    words = tk.Frame(box, bg=look.box)
    words.pack(side="left")

    def line(text, colour, size, font="Segoe UI", below=2):
        label = tk.Label(words, text=text, bg=look.box, fg=colour, font=font_for(text, px(size), font), bd=0, padx=0, pady=0,
                         anchor="w", justify="left", wraplength=px(340))
        label.pack(fill="x", pady=(0, px(below)))
        return label

    line(title, look.text, 21, look.head, 4)
    window.big = line(big, look.main, 46, look.head) if big else None
    if detail:
        line(detail, look.soft, 15)
    if note:
        line(note, look.soft if note == say("no_task") else look.text, 15)
    row, room = None, 0
    for i, (text, command) in enumerate(buttons):
        font = Font(window, font_for(text, px(15), style="bold"))
        size = font.measure(text) + px(30), px(38)
        if size[0] > room:  # long words, as in Tamil, go on in a second row
            row, room = tk.Frame(words, bg=look.box), px(500)
            row.pack(fill="x", pady=(px(8 if i else 14), 0))
        room -= size[0] + px(8)
        still, lit = (picture(panel(size, px(9), *colours, look.box)) for colours in (look.other if i else look.first))
        button = tk.Button(row, text=text, command=command, image=still, compound="center", relief="flat", bd=0,
                           highlightthickness=0, padx=0, pady=0, cursor="hand2", font=font,
                           bg=look.box, activebackground=look.box, fg=look.text if i else "white", activeforeground=look.text if i else "white")
        button.bind("<Enter>", lambda _, button=button, lit=str(lit): button.config(image=lit))
        button.bind("<Leave>", lambda _, button=button, still=str(still): button.config(image=still))
        button.pack(side="left", padx=(0, px(8)))

    window.update_idletasks()
    window.needs, _ = size = card.winfo_reqwidth(), card.winfo_reqheight()
    frame = tk.Label(card, image=picture(panel(size, px(16), (look.box, look.box), look.edge, behind)), bd=0)
    frame.place(x=0, y=0)
    frame.lower()
    window.bar = tk.Frame(card, bg=look.main)  # the time that is left, on the lower edge
    start, end = (2, px(18)) if look.armour else (px(12), px(12))
    window.show_left = lambda part: window.bar.place(x=start, y=size[1] - px(3) - 2, height=px(3), width=max(1, round((size[0] - start - end) * part)))
    return window


def close(window):
    window.destroy()
    window.images.clear()  # here, on Tk's own thread, and not whenever Python tidies up


class Overlay:
    """Call these from the Tk thread only."""

    def __init__(self, root, on_start_task, on_close_tab):
        self.root = root
        self.on_start_task = on_start_task
        self.on_close_tab = on_close_tab
        self.card = self.cover = self.alarm = self.talk = None
        self.talked = None  # what the talk window says
        self.reply = None   # (text, what to do) for the button "Reply", if the next card has one
        self.words = ""     # the title and the detail of the last card
        self.alarm_id = None
        self.cover_area = self.cover_for = None  # where it is, and what it says
        self.locked_until = 0

    def hide_card(self):
        if self.card:
            close(self.card)
            self.card = None

    def hide_cover(self):
        if self.cover:
            close(self.cover)
            self.cover = self.cover_area = self.cover_for = None

    def run_card(self, card, start, seconds):
        """Fade in, shorten the line, and go away when it is used up."""
        if card is not self.card:
            return
        age = time.monotonic() - start
        if age >= seconds:
            return self.hide_card()
        card.attributes("-alpha", min(1, 0.2 + age / 0.15))
        card.show_left(1 - age / seconds)
        self.root.after(30 if age < 0.2 else 100, self.run_card, card, start, seconds)

    def run_cover(self, cover):
        """The countdown on the lock."""
        if cover is self.cover:
            cover.big.config(text=countdown(self.locked_until / 1000 - time.time()))
            self.root.after(500, self.run_cover, cover)

    def show_card(self, view, title, detail, note, buttons, seconds):
        """buttons = [(text, what to do)]. Every button also closes the card."""
        self.hide_card()
        self.words = f"{title}\n{detail}"
        buttons = [*buttons, *filter(None, [self.reply])]
        (x1, y1, x2, _), scale = place_for(view)

        def then_close(command):
            def pressed():
                self.hide_card()
                command()
            return pressed

        self.card = open_window(self.root, scale, title, "", detail, note,
                                [(text, then_close(command)) for text, command in buttons])
        width = self.card.winfo_reqwidth()
        self.card.geometry(f"+{(x1 + x2 - width) // 2}+{y1 + round(16 * scale)}")
        self.run_card(self.card, time.monotonic(), seconds)
        self.card.deiconify()

    def show_alarm(self, ringing, on_stop, on_snooze):
        """The first alarm that rings, in the middle of the screen until I answer. Nothing hides it, not even the cover."""
        first = ringing[0] if ringing else None
        if (first and first["id"]) == self.alarm_id:
            return
        if self.alarm:
            close(self.alarm)
        self.alarm, self.alarm_id = None, first and first["id"]
        if not first:
            return
        (x1, y1, x2, y2), scale = place_for(None)
        self.alarm = open_window(self.root, scale * 1.25, first["label"] or say("alarm"), clock(first["at"] * 1000), "", "", [
            (say("alarm.stop"), lambda: on_stop(first["id"])),
            (say("alarm.snooze", length=lines.length(look.language, SNOOZE_SECONDS)), lambda: on_snooze(first["id"]))])
        self.alarm.geometry(f"+{(x1 + x2 - self.alarm.winfo_reqwidth()) // 2}+{(y1 + y2 - self.alarm.winfo_reqheight()) // 2}")
        self.alarm.deiconify()

    def show_talk(self, view, shown, talk, on_settings):
        """The talk with ADA, where the cards are. shown: from talk.py, or None."""
        if shown is self.talked:
            if self.talk:
                self._talk_clock(shown)
            return
        if self.talk:
            close(self.talk)
        self.talk, self.talked = None, shown
        if not shown:
            return
        self.hide_card()
        (x1, y1, x2, _), scale = place_for(view)
        cancel = (say("talk.close" if shown.stage == ANSWER else "talk.cancel"), talk.close)
        if shown.stage == LISTENING:
            words = say("talk.listening"), "\u25cf 0:00", say("talk.mic", count=SECONDS), "", [(say("talk.send"), talk.send), cancel]
        elif shown.stage == THINKING:
            words = say("talk.thinking"), "", say("talk.you", text=shown.heard) if shown.heard else "", "", [cancel]
        else:
            buttons = [(label, lambda n=n: talk.choose(n)) for n, (label, _) in enumerate(shown.choices)]
            if shown.choices:
                cancel = say("talk.leave"), talk.close
            elif shown.settings:
                buttons = [(say("talk.settings"), on_settings)]
            else:
                buttons = [(say("talk.again"), talk.start)]
            if shown.undo is not None:
                buttons.append((say("undo"), talk.undo))
            words = shown.text or shown.fact, "", say("talk.you", text=shown.heard) if shown.heard else "", shown.fact if shown.text else "", [*buttons, cancel]
        self.talk = open_window(self.root, scale, *words)
        if self.talk.big:
            self.talk.big.config(fg=MICROPHONE)
        self._talk_clock(shown)
        self.talk.geometry(f"+{(x1 + x2 - self.talk.winfo_reqwidth()) // 2}+{y1 + round(16 * scale)}")
        self.talk.deiconify()

    def _talk_clock(self, shown):
        if shown.stage != THINKING:
            left = max(0, shown.until - time.monotonic())
            self.talk.show_left(left / (shown.until - shown.since))
            if self.talk.big and self.talk.big.cget("text") != (text := f"\u25cf {countdown(left)}"):
                self.talk.big.config(text=text)

    def show_cover(self, view, task_title, locked_until):
        """Cover the locked Short. The rest of YouTube stays usable, so I can always leave."""
        self.show_block(view, view.covered, ("lock", view.hwnd), say("lock.title"), say("lock.until", time=clock(locked_until)),
                        next_line(task_title), [(say("lock.back"), lambda: self.on_start_task(view.hwnd)),
                             (say("lock.close"), lambda: self.on_close_tab(view.hwnd))], locked_until / 1000)

    def show_block(self, view, area, words_for, title, detail, note, buttons, until=0):
        """Cover this area. words_for: it is drawn again when this changes. until: count down to this moment."""
        self.hide_card()
        scale = scale_of(view.hwnd)
        self.locked_until = until * 1000
        if words_for != self.cover_for:
            self.hide_cover()
            self.cover_for = words_for
            self.cover = open_window(self.root, scale, title, "0:00" if until else "", detail, note, buttons, cover=True)
            if until:
                self.run_cover(self.cover)
        if area != self.cover_area:
            x1, y1, x2, y2 = self.cover_area = area
            wider = -(min(0, x2 - x1 - max(round(COVER_WIDTH * scale), self.cover.needs)) // 2)  # room for the words over a small video
            x1, x2 = x1 - wider, x2 + wider
            self.cover.geometry(f"{x2 - x1}x{y2 - y1}+{x1}+{y1}")
            self.cover.deiconify()
            for window in (self.talk, self.alarm):
                if window:
                    window.lift()  # or I couldn't use it
