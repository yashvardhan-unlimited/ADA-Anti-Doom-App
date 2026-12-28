"""What the uninstaller asks of ADA.exe: stop the ADA that runs, and delete my data if I want that."""
import ctypes
import os
import shutil
import sys
import time
from ctypes import wintypes

from . import credentials, running, startup
from .store import data_dir

STOP, DELETE = "--stop", "--delete-data"
OURS = ("ada.db*", "ada.log*", "errors.json", "window.place", "audio", "backups", "update", "window")  # everything ADA puts in her folder


def processes_of(program):
    """Every process of this file, without the one that asks."""
    psapi, ids, size = ctypes.WinDLL("psapi"), (wintypes.DWORD * 8192)(), wintypes.DWORD()
    psapi.EnumProcesses(ids, ctypes.sizeof(ids), ctypes.byref(size))
    wanted = os.path.normcase(os.path.abspath(program))
    return [pid for pid in ids[:size.value // 4] if pid != os.getpid() and os.path.normcase(running.program_path(pid)) == wanted]


def stop():
    """Nothing gets lost, because ADA saves everything as it happens."""
    if getattr(sys, "frozen", False):  # from source it would be every program of this Python
        for pid in processes_of(sys.executable):
            running.stop(pid)


def delete_data(folder=None, seconds=10):
    """Only what ADA made, so a folder that holds other files keeps them. True if all of it is gone."""
    folder = folder or data_dir()
    credentials.delete()
    startup.turn(False)
    gone = clear(folder, OURS, seconds)
    try:
        folder.rmdir()
    except OSError:
        pass
    return gone


def clear(folder, names, seconds=10):
    """Delete these in the folder. True if all of it is gone."""
    end = time.monotonic() + seconds
    while found := [path for name in names for path in folder.glob(name)]:
        for path in found:
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path, ignore_errors=True)
            else:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass  # the window that was just stopped still lets go of it
        if time.monotonic() > end:
            return False
        time.sleep(0.2)
    return True
