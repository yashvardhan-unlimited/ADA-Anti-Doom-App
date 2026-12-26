"""ADA's two windows: a card that goes away by itself, and the cover for a Short that isn't allowed.

Neither one ever takes the focus, so the browser stays in front and typing elsewhere is never interrupted.
"""
import ctypes
import math
import time
import tkinter as tk
from ctypes import wintypes
from tkinter.font import Font

from PIL import Image, ImageDraw, ImageTk

from . import logo
from .timing import SNOOZE_SECONDS, minutes_text

NO_TASK = "No task set. Add one from ADA's dashboard."
DARK, BOX, TEXT, SOFT, MAIN = "#0b120f", "#141d19", "#eff4f1", "#abb9b2", "#3bd982"  # as in style.css
CLEAR = "#010302"  # what is painted in this colour is see-through
SILVER = "#dfe7e3", "#5b6b64"
# (fill, edge) as it is, and with the pointer on it
FIRST_BUTTON = (("#168350", "#0a5933"), ("#6fe0a5", "#1f8a56")), (("#1b9a5f", "#0d6b3e"), ("#9af0c3", "#2aa56a"))
OTHER_BUTTONS = (("#2b3833", "#1d2824"), ("#74877e", "#3b4943")), (("#394841", "#28352f"), ("#a9b8b0", "#55675e"))
HEAD = "Bahnschrift SemiBold"

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.GetDpiForWindow.argtypes = [wintypes.HWND]
user32.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
SPI_GETWORKAREA = 0x0030
GWL_EXSTYLE = -20
COVER_WIDTH = 480
NO_ACTIVATE, TOOL_WINDOW = 0x08000000, 0x00000080


def clock(ms):
    return time.strftime("%I:%M %p", time.localtime(ms / 1000)).lstrip("0")


def countdown(seconds):
    minutes, seconds = divmod(max(0, math.ceil(seconds)), 60)
    return f"{minutes // 60}:{minutes % 60:02}:{seconds:02}" if minutes >= 60 else f"{minutes}:{seconds:02}"


def place_for(view):
    """(area, scale) for a card: the window in front, or the main monitor if there is no usable window."""
    if view:
        x1, y1, x2, y2 = view.area
        if x2 - x1 >= 200 and y2 - y1 >= 200:  # not the empty desktop or a minimised window
            return view.area, (user32.GetDpiForWindow(view.hwnd) or 96) / 96
    work = wintypes.RECT()  # the main monitor without the taskbar
    user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(work), 0)
    return (work.left, work.top, work.right, work.bottom), user32.GetDpiForSystem() / 96


def next_line(task_title):
    return f"Next: {task_title}" if task_title else NO_TASK


def panel(size, cut, fill, edge, behind):
    """A plate with two corners cut off and a thin bright edge. fill and edge are (top colour, bottom colour)."""
    w, h = size
    image = Image.new("RGB", (w * 4, h * 4), behind)  # drawn larger and made small, for smooth edges
    for colours, i in ((edge, 0), (fill, 1.3)):
        c = cut + i * 0.41  # keeps the edge equally thick along the cut
        corners = [(c, i), (w - i, i), (w - i, h - c), (w - c, h - i), (i, h - i), (i, c)]
        mask = Image.new("L", image.size)
        ImageDraw.Draw(mask).polygon([(x * 4, y * 4) for x, y in corners], fill=255)
        image.paste(logo.fade(image.size, *colours), mask=mask)
    return image.resize(size, Image.LANCZOS)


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
    behind = DARK if cover else CLEAR
    window = bare_window(root, title, behind)

    def picture(image):
        window.images.append(ImageTk.PhotoImage(image, master=window))
        return window.images[-1]

    card = tk.Frame(window, bg=behind)
    if cover:
        card.place(relx=0.5, rely=0.5, anchor="center")
    else:
        card.pack()
    box = tk.Frame(card, bg=BOX)
    box.pack(padx=px(22), pady=px(20))
    badge = Image.new("RGB", (px(56), px(56)), BOX)
    badge.paste(arrow := logo.draw(px(56)), mask=arrow)
    tk.Label(box, image=picture(badge), bd=0, bg=BOX).pack(side="left", anchor="n", padx=(0, px(18)))
    words = tk.Frame(box, bg=BOX)
    words.pack(side="left")

    def line(text, colour, size, font="Segoe UI", below=2):
        label = tk.Label(words, text=text, bg=BOX, fg=colour, font=(font, -px(size)), bd=0, padx=0, pady=0,
                         anchor="w", justify="left", wraplength=px(340))
        label.pack(fill="x", pady=(0, px(below)))
        return label

    line(title, TEXT, 21, HEAD, 4)
    window.big = line(big, MAIN, 46, HEAD) if big else None
    if detail:
        line(detail, SOFT, 15)
    if note:
        line(note, SOFT if note == NO_TASK else TEXT, 15)
    row = tk.Frame(words, bg=BOX)
    row.pack(fill="x", pady=(px(14), 0))
    font = Font(window, ("Segoe UI", -px(15), "bold"))
    for i, (text, command) in enumerate(buttons):
        size = font.measure(text) + px(30), px(38)
        still, lit = (picture(panel(size, px(9), *colours, BOX)) for colours in (OTHER_BUTTONS if i else FIRST_BUTTON))
        button = tk.Button(row, text=text, command=command, image=still, compound="center", relief="flat", bd=0,
                           highlightthickness=0, padx=0, pady=0, cursor="hand2", font=font,
                           bg=BOX, activebackground=BOX, fg="white", activeforeground="white")
        button.bind("<Enter>", lambda _, button=button, lit=str(lit): button.config(image=lit))
        button.bind("<Leave>", lambda _, button=button, still=str(still): button.config(image=still))
        button.pack(side="left", padx=(0, px(8)))

    window.update_idletasks()
    size = card.winfo_reqwidth(), card.winfo_reqheight()
    frame = tk.Label(card, image=picture(panel(size, px(16), (BOX, BOX), SILVER, behind)), bd=0)
    frame.place(x=0, y=0)
    frame.lower()
    window.bar = tk.Frame(card, bg=MAIN)  # the time that is left, on the lower edge
    window.show_left = lambda part: window.bar.place(x=2, y=size[1] - px(3) - 2, height=px(3), width=max(1, round((size[0] - px(20)) * part)))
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
        self.card = self.cover = self.alarm = None
        self.alarm_id = None
        self.cover_area = None
        self.locked_until = 0

    def hide_card(self):
        if self.card:
            close(self.card)
            self.card = None

    def hide_cover(self):
        if self.cover:
            close(self.cover)
            self.cover = self.cover_area = None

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
        self.alarm = open_window(self.root, scale * 1.25, first["label"] or "Alarm", clock(first["at"] * 1000), "", "", [
            ("Stop", lambda: on_stop(first["id"])),
            (f"Snooze {minutes_text(SNOOZE_SECONDS)}", lambda: on_snooze(first["id"]))])
        self.alarm.geometry(f"+{(x1 + x2 - self.alarm.winfo_reqwidth()) // 2}+{(y1 + y2 - self.alarm.winfo_reqheight()) // 2}")
        self.alarm.deiconify()

    def show_cover(self, view, task_title, locked_until):
        """Cover the locked Short. The rest of YouTube stays usable, so I can always leave."""
        self.hide_card()
        scale = (user32.GetDpiForWindow(view.hwnd) or 96) / 96
        self.locked_until = locked_until
        if not self.cover:
            self.cover = open_window(
                self.root, scale, "Feed locked", "0:00", f"The Shorts feed opens again at {clock(locked_until)}.",
                next_line(task_title), [("Back to my task", lambda: self.on_start_task(view.hwnd)),
                             ("Close this tab", lambda: self.on_close_tab(view.hwnd))], cover=True)
            self.run_cover(self.cover)
        if view.covered != self.cover_area:
            x1, y1, x2, y2 = self.cover_area = view.covered
            wider = max(0, round(COVER_WIDTH * scale) - (x2 - x1)) // 2  # room for the words over a small video
            x1, x2 = x1 - wider, x2 + wider
            self.cover.geometry(f"{x2 - x1}x{y2 - y1}+{x1}+{y1}")
            self.cover.deiconify()
            if self.alarm:
                self.alarm.lift()  # or I couldn't stop it
