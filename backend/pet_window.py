"""ADA's robot on the screen: its drawings, its place and its small menu. Tk thread only.

It never takes the focus. Clicks next to it go through to the app behind it."""
import ctypes
import time
import tkinter as tk
from ctypes import wintypes

from PIL import Image, ImageDraw, ImageTk

from .pet import HIDDEN
from .ui import BOX, CLEAR, DARK, MAIN, SILVER, TEXT, bare_window, close, panel

GRID = 24  # the robot is drawn on this many squares, 4 pixels each at 100% scaling: 96 in all
LIGHT, SHADE = SILVER
STEEL, PUPIL, LIT = "#a9b8b0", "#168350", "#28352f"
SLOW = 0.2  # seconds between two pictures while it sits
AWAY = 0.8  # the menu closes when the pointer has been elsewhere for so long

user32, shcore = ctypes.WinDLL("user32"), ctypes.WinDLL("shcore")
user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
user32.MonitorFromPoint.restype = wintypes.HMONITOR
user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.c_void_p]
shcore.GetDpiForMonitor.argtypes = [wintypes.HMONITOR, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("whole", wintypes.RECT), ("work", wintypes.RECT), ("flags", wintypes.DWORD)]


NOTHING, MAIN_ONE, NEAREST = 0, 1, 2  # what to answer if there is no monitor there


def monitor_at(x, y, otherwise=NOTHING):
    """(area without the taskbar, scale) of the monitor there, or None."""
    monitor = user32.MonitorFromPoint(wintypes.POINT(x, y), otherwise)
    if not monitor:
        return None
    info, dpi = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO)), wintypes.UINT(96)
    user32.GetMonitorInfoW(monitor, ctypes.byref(info))
    shcore.GetDpiForMonitor(monitor, 0, ctypes.byref(dpi), ctypes.byref(wintypes.UINT()))
    return (info.work.left, info.work.top, info.work.right, info.work.bottom), dpi.value / 96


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


# --- Drawing ---

def draw(battery, look=(0, 0), eyes="open"):
    """One picture of the robot, one pixel per square. look: where the eyes point, -1 to 1 each way."""
    image = Image.new("RGB", (GRID, GRID), CLEAR)
    pen = ImageDraw.Draw(image)
    down = 2  # it sits

    def box(x1, y1, x2, y2, colour):
        pen.rectangle((x1, y1 + down, x2, y2 + down), fill=colour)

    # On its head an arrow that points up, as in the logo
    box(11, 0, 12, 0, MAIN)
    box(10, 1, 13, 1, MAIN)
    box(11, 2, 12, 2, SHADE)
    # The head: a square without its corners, and a dark screen for a face
    box(4, 4, 19, 12, STEEL)
    box(5, 3, 18, 3, LIGHT)
    box(4, 4, 4, 12, LIGHT)
    box(5, 13, 18, 13, SHADE)
    box(19, 4, 19, 12, SHADE)
    box(3, 7, 3, 9, SHADE)
    box(20, 7, 20, 9, SHADE)
    box(6, 5, 17, 11, DARK)
    for x in (7, 13):
        if eyes == "open":
            box(x, 6, x + 3, 9, LIGHT)
            box(x + 1 + look[0], 7 + look[1], x + 2 + look[0], 8 + look[1], PUPIL)
        else:
            box(x, 8, x + 3, 8, MAIN)
    # The body, with a battery on its chest that drains from the right
    box(6, 14, 17, 20, STEEL)
    box(6, 14, 17, 14, SHADE)
    box(17, 15, 17, 20, SHADE)
    box(4, 15, 5, 18, SHADE)
    box(18, 15, 19, 18, SHADE)
    box(8, 15, 14, 20, DARK)
    box(15, 17, 15, 18, DARK)
    for cell in range(battery):
        x, y = 9 + cell // 4, 19 - cell % 4
        box(x, y, x, y, MAIN)
    # Short legs. It sits, so they point forward
    for x in (5, 14):
        box(x, 20, x + 4, 21, SHADE)
        box(x + 1, 20, x + 3, 20, STEEL)
    return image


# --- The window ---

class Pet:
    def __init__(self, root, get_place, save_place, menu):
        """get_place() -> my (x, y) or None. menu() -> [(text, what to do)]"""
        self.root, self.get_place, self.save_place, self.menu = root, get_place, save_place, menu
        self.window = bare_window(root, "ADA's robot")
        self.plate = tk.Label(self.window, bg=BOX, fg=TEXT, bd=0, highlightthickness=1, highlightbackground=SHADE)
        self.robot = tk.Label(self.window, bg=CLEAR, bd=0, cursor="hand2")
        for part in (self.plate, self.robot):
            part.bind("<ButtonPress-1>", self.press)
            part.bind("<B1-Motion>", self.drag)
            part.bind("<ButtonRelease-1>", self.release)
        self.feet = self.shown = self.grab = self.choices = None
        self.pictures, self.next, self.near = {}, 0.0, 0.0
        self.last = 0, ""

    def close(self):
        self.close_menu()
        close(self.window)
        self.pictures.clear()

    def hide(self):
        if self.shown:
            self.close_menu()
            self.window.withdraw()
            self.shown = self.grab = self.feet = None

    def update(self, state, battery, task, card=None):
        """Called all the time. card: ADA's card on screen, which always stays on top."""
        if state == HIDDEN:
            return self.hide()
        now = time.monotonic()
        if self.shown and now < self.next:
            return
        self.next = now + SLOW
        self.last = battery, task
        new = not self.shown
        if new:
            self.feet = self.get_place()
        self.show(now)
        if new:
            self.window.deiconify()
            if card:
                card.lift()
        if self.choices:
            self.watch_menu(now)

    def show(self, now):
        """Draw it again, but only what changed."""
        battery, task = self.last
        found = self.feet and monitor_at(self.feet[0], self.feet[1] - 1, NEAREST if self.grab else NOTHING)
        area, scale = found or monitor_at(0, 0, MAIN_ONE)
        k = max(1, round(4 * scale))
        size = GRID * k
        if not found:  # no place yet, or that monitor is gone
            self.feet = home(area, size)
        self.feet = inside(self.feet, area, size)
        x, y = self.root.winfo_pointerxy()
        aside, up = x - self.feet[0], y - (self.feet[1] - size * 5 // 8)
        look = tuple((d > size // 3) - (d < -size // 3) for d in (aside, up))
        picture = battery, look, "shut" if now % 4 < SLOW else "open"
        shown = picture, task, self.feet, k, area
        if shown == self.shown:
            return
        before, self.shown = self.shown, shown
        if not before or before[0] != picture or before[3] != k:
            self.robot.config(image=self.picture(picture, k))
        if not before or before[1:] != shown[1:]:
            self.arrange(task, area, size, scale)

    def picture(self, what, k):
        if (what, k) not in self.pictures:
            if len(self.pictures) > 300:
                self.pictures.clear()
            image = draw(*what).resize((GRID * k, GRID * k), Image.NEAREST)  # hard edges, or a dark rim would show
            self.pictures[what, k] = ImageTk.PhotoImage(image, master=self.window)
        self.window.images[:] = [self.pictures[what, k]]  # the one on screen has to stay
        return self.pictures[what, k]

    def arrange(self, task, area, size, scale):
        """The task above the head. At the edge of the screen the words move aside, and the robot stays."""
        width = high = 0
        if task:
            text = task if len(task) <= 28 else task[:27].rstrip() + "…"
            self.plate.config(text=text, font=("Segoe UI", -round(12 * scale)), padx=round(6 * scale), pady=round(2 * scale))
            width, high = self.plate.winfo_reqwidth(), self.plate.winfo_reqheight()
        whole = max(width, size)
        x, y = self.feet
        left = beside(x, whole, area)
        if task:
            self.plate.place(x=max(0, min(x - left - width // 2, whole - width)), y=0)
        else:
            self.plate.place_forget()
        self.robot.place(x=x - left - size // 2, y=high)
        self.window.geometry(f"{whole}x{high + size}+{left}+{y - size - high}")

    # --- The mouse ---

    def press(self, event):
        self.grab = (event.x_root, event.y_root), self.feet, False

    def drag(self, event):
        if not self.grab:
            return
        (x, y), feet, moving = self.grab
        dx, dy = event.x_root - x, event.y_root - y
        if moving or max(abs(dx), abs(dy)) > 5:  # a hand that shakes a little still clicks
            self.close_menu()
            self.grab = (x, y), feet, True
            self.feet = feet[0] + dx, feet[1] + dy
            self.show(time.monotonic())

    def release(self, _event):
        moved, self.grab = self.grab and self.grab[2], None
        if moved:
            self.save_place(self.feet)
        elif self.choices:
            self.close_menu()
        else:
            self.open_menu()

    # --- The menu ---

    def open_menu(self):
        area, scale = monitor_at(self.feet[0], self.feet[1] - 1, MAIN_ONE)
        px = lambda n: round(n * scale)
        self.choices = window = bare_window(self.root, "ADA's menu")
        card = tk.Frame(window, bg=CLEAR)
        card.pack()
        rows = tk.Frame(card, bg=BOX)
        rows.pack(padx=px(9), pady=px(12))

        def choose(command):
            def pressed():
                self.close_menu()
                command()
            return pressed

        for text, command in self.menu():
            button = tk.Button(rows, text=text, command=choose(command), anchor="w", relief="flat", bd=0, cursor="hand2",
                               highlightthickness=0, padx=px(12), pady=px(6), font=("Segoe UI", -px(14), "bold"),
                               bg=BOX, fg=TEXT, activebackground=LIT, activeforeground=TEXT)
            button.bind("<Enter>", lambda _, button=button: button.config(bg=LIT))
            button.bind("<Leave>", lambda _, button=button: button.config(bg=BOX))
            button.pack(fill="x")
        window.update_idletasks()
        size = card.winfo_reqwidth(), card.winfo_reqheight()
        window.images.append(ImageTk.PhotoImage(panel(size, px(10), (BOX, BOX), SILVER, CLEAR), master=window))
        frame = tk.Label(card, image=window.images[0], bd=0)
        frame.place(x=0, y=0)
        frame.lower()
        top = self.window.winfo_y() - size[1] - px(4)
        if top < area[1]:
            top = self.feet[1] + px(4) if self.feet[1] + px(4) + size[1] <= area[3] else area[1]
        window.geometry(f"+{beside(self.feet[0], size[0], area)}+{top}")
        window.deiconify()
        self.near = time.monotonic()

    def watch_menu(self, now):
        """It can't notice a click elsewhere, because it never has the focus. So it goes when the pointer goes."""
        x, y = self.root.winfo_pointerxy()
        for window in (self.window, self.choices):
            left, top, room = window.winfo_x(), window.winfo_y(), 24
            if left - room <= x <= left + window.winfo_width() + room and top - room <= y <= top + window.winfo_height() + room:
                self.near = now
        if now - self.near > AWAY:
            self.close_menu()

    def close_menu(self):
        if self.choices:
            close(self.choices)
            self.choices = None
