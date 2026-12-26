"""ADA's two windows: a card that goes away by itself, and the cover for a Short that isn't allowed.

Neither one ever takes the focus, so the browser stays in front and typing elsewhere is never interrupted.
"""
import ctypes
import time
import tkinter as tk
from ctypes import wintypes

from .timing import SNOOZE_SECONDS, minutes_text

NO_TASK = "No task set. Add one from ADA's dashboard."
DARK, BOX, TEXT, SOFT, MAIN, INK, GREY = "#0f1c16", "#182b21", "#eefaf3", "#a9c9b8", "#46d483", "#04210f", "#264637"

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.GetDpiForWindow.argtypes = [wintypes.HWND]
user32.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
SPI_GETWORKAREA = 0x0030
GWL_EXSTYLE = -20
COVER_WIDTH = 420
NO_ACTIVATE, TOOL_WINDOW = 0x08000000, 0x00000080


def clock(ms):
    return time.strftime("%I:%M %p", time.localtime(ms / 1000)).lstrip("0")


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


def open_window(root, scale, background, title, detail, note, buttons, centred):
    """A borderless window on top of the others. It stays hidden until it is placed."""
    px = lambda n: round(n * scale)
    window = tk.Toplevel(root, bg=background)
    window.withdraw()
    window.overrideredirect(True)
    window.attributes("-topmost", True)
    window.title(title)

    box = tk.Frame(window, bg=BOX, padx=px(22), pady=px(20))
    if centred:
        box.place(relx=0.5, rely=0.5, anchor="center")
    else:
        box.pack(fill="both", expand=True)
    label = lambda text, colour, size, weight="normal": tk.Label(
        box, text=text, bg=BOX, fg=colour, font=("Segoe UI", -px(size), weight),
        anchor="w", justify="left", wraplength=px(360))
    label(title, TEXT, 19, "bold").pack(fill="x", pady=(0, px(4)))
    label(detail, SOFT, 15).pack(fill="x")
    label(note, SOFT if note == NO_TASK else TEXT, 15).pack(fill="x", pady=(0, px(16)))
    row = tk.Frame(box, bg=BOX)
    row.pack(fill="x")
    for i, (text, command) in enumerate(buttons):
        tk.Button(row, text=text, command=command, relief="flat", bd=0, cursor="hand2",
                  bg=MAIN if i == 0 else GREY, fg=INK if i == 0 else TEXT,
                  activebackground=MAIN if i == 0 else GREY, activeforeground=INK if i == 0 else TEXT,
                  font=("Segoe UI", -px(15), "bold"), padx=px(14), pady=px(7)).pack(side="left", padx=(0, px(8)))

    window.update_idletasks()
    handle = int(window.wm_frame(), 16)
    style = user32.GetWindowLongPtrW(handle, GWL_EXSTYLE)
    user32.SetWindowLongPtrW(handle, GWL_EXSTYLE, style | NO_ACTIVATE | TOOL_WINDOW)
    return window


class Overlay:
    """Call these from the Tk thread only."""

    def __init__(self, root, on_start_task, on_close_tab):
        self.root = root
        self.on_start_task = on_start_task
        self.on_close_tab = on_close_tab
        self.card = self.cover = self.alarm = None
        self.alarm_id = None
        self.cover_area = None
        self.card_timer = None

    def hide_card(self):
        if self.card:
            self.root.after_cancel(self.card_timer)
            self.card.destroy()
            self.card = None

    def hide_cover(self):
        if self.cover:
            self.cover.destroy()
            self.cover = self.cover_area = None

    def show_card(self, view, title, detail, note, buttons, seconds):
        """buttons = [(text, what to do)]. Every button also closes the card."""
        self.hide_card()
        (x1, y1, x2, _), scale = place_for(view)

        def then_close(command):
            def pressed():
                self.hide_card()
                command()
            return pressed

        self.card = open_window(self.root, scale, BOX, title, detail, note,
                                [(text, then_close(command)) for text, command in buttons], False)
        width = self.card.winfo_reqwidth()
        self.card.geometry(f"+{(x1 + x2 - width) // 2}+{y1 + round(16 * scale)}")
        self.card.deiconify()
        self.card_timer = self.root.after(seconds * 1000, self.hide_card)

    def show_alarm(self, ringing, on_stop, on_snooze):
        """The first alarm that rings, in the middle of the screen until I answer. Nothing hides it, not even the cover."""
        first = ringing[0] if ringing else None
        if (first and first["id"]) == self.alarm_id:
            return
        if self.alarm:
            self.alarm.destroy()
        self.alarm, self.alarm_id = None, first and first["id"]
        if not first:
            return
        (x1, y1, x2, y2), scale = place_for(None)
        self.alarm = open_window(self.root, scale * 1.25, BOX, clock(first["at"] * 1000), first["label"] or "Alarm", "", [
            ("Stop", lambda: on_stop(first["id"])),
            (f"Snooze {minutes_text(SNOOZE_SECONDS)}", lambda: on_snooze(first["id"]))], False)
        self.alarm.geometry(f"+{(x1 + x2 - self.alarm.winfo_reqwidth()) // 2}+{(y1 + y2 - self.alarm.winfo_reqheight()) // 2}")
        self.alarm.deiconify()

    def show_cover(self, view, task_title, locked_until):
        """Cover the locked Short. The rest of YouTube stays usable, so I can always leave."""
        self.hide_card()
        scale = (user32.GetDpiForWindow(view.hwnd) or 96) / 96
        if not self.cover:
            self.cover = open_window(
                self.root, scale, DARK, "Feed locked", f"The Shorts feed opens again at {clock(locked_until)}.",
                next_line(task_title), [("Back to my task", lambda: self.on_start_task(view.hwnd)),
                             ("Close this tab", lambda: self.on_close_tab(view.hwnd))], True)
        if view.covered != self.cover_area:
            x1, y1, x2, y2 = self.cover_area = view.covered
            wider = max(0, round(COVER_WIDTH * scale) - (x2 - x1)) // 2  # room for the words over a small video
            x1, x2 = x1 - wider, x2 + wider
            self.cover.geometry(f"{x2 - x1}x{y2 - y1}+{x1}+{y1}")
            self.cover.deiconify()
            if self.alarm:
                self.alarm.lift()  # or I couldn't stop it
