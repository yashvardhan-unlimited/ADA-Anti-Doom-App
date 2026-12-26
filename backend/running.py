"""Only one ADA runs at a time, and the one I just started wins.

An older ADA that kept running used to stay: opening the new one only brought back the old one's window,
with the new page and none of the parts that page needs. Now the older one is stopped. Nothing is lost,
because ADA saves everything as it happens, a running lock included.
"""
import ctypes
import hashlib
import json
import subprocess
import sys
import time
import urllib.request
from ctypes import wintypes
from pathlib import Path

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.c_void_p]


def version_of(folder):
    """Changes whenever a file of the program changes."""
    found = hashlib.sha256()
    for path in sorted(Path(folder).rglob("*")):
        if path.suffix in (".py", ".html", ".css", ".js"):
            found.update(path.read_bytes())
    return found.hexdigest()[:12]


def _version():
    if getattr(sys, "frozen", False):
        program = Path(sys.executable).stat()
        return f"{program.st_mtime_ns}-{program.st_size}"
    return version_of(Path(__file__).parent)


VERSION = _version()  # as this process started, whatever happens to the files later


def program_path(pid):
    """The whole path of its file, or '' if Windows won't say."""
    path = ctypes.create_unicode_buffer(1024)
    size = wintypes.DWORD(len(path))
    process = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if process:
        kernel32.QueryFullProcessImageNameW(process, 0, path, ctypes.byref(size))
        kernel32.CloseHandle(process)
    return path.value


def program_name(pid):
    """'code.exe', or '' if Windows won't say."""
    return program_path(pid).rsplit("\\", 1)[-1].lower()


def ask(port):
    """What the program on this port says about itself, or None."""
    request = urllib.request.Request(f"http://127.0.0.1:{port}/api/status", headers={"X-ADA-Client": "start"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=3) as reply:
            answer = json.load(reply)
    except (OSError, ValueError):
        return None
    return answer if isinstance(answer, dict) else None


def listener(port):
    """The process that has this port open, or None."""
    lines = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, errors="replace",
                           creationflags=subprocess.CREATE_NO_WINDOW).stdout.splitlines()
    for parts in map(str.split, lines):
        if len(parts) >= 5 and parts[1] == f"127.0.0.1:{port}" and parts[2] == "0.0.0.0:0":
            return int(parts[-1])
    return None


def stop(pid):
    process = kernel32.OpenProcess(0x100001, False, pid)  # SYNCHRONIZE | PROCESS_TERMINATE
    if not process:
        return False
    kernel32.TerminateProcess(process, 0)
    over = kernel32.WaitForSingleObject(process, 5000) == 0
    kernel32.CloseHandle(process)
    return over


def make_room(port):
    """ADA runs already. If it is another version, stop it and return True. If it's this one, leave it alone."""
    for _ in range(20):  # it may only just be starting
        answer = ask(port)
        if answer is not None:
            break
        time.sleep(0.5)
    if not answer or "scrolls_left" not in answer or answer.get("version") == VERSION:
        return False
    pid = listener(port)
    if not pid or program_name(pid) not in ("ada.exe", "python.exe", "pythonw.exe"):
        return False
    return stop(pid)
