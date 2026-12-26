"""Keeps the Sarvam key in Windows Credential Manager, where Windows encrypts it for my account.

The website in cloud/ runs on Linux, where there is none. There read() finds nothing."""
import ctypes
import os
import sys
from ctypes import wintypes

NAME = "ADA Sarvam API key" + (" of a test copy" if os.environ.get("ADA_DATA_DIR") else "")
GENERIC, LOCAL_MACHINE = 1, 2


class CREDENTIAL(ctypes.Structure):
    _fields_ = [("Flags", wintypes.DWORD), ("Type", wintypes.DWORD), ("TargetName", wintypes.LPWSTR),
                ("Comment", wintypes.LPWSTR), ("LastWritten", wintypes.FILETIME),
                ("CredentialBlobSize", wintypes.DWORD), ("CredentialBlob", ctypes.c_void_p),
                ("Persist", wintypes.DWORD), ("AttributeCount", wintypes.DWORD), ("Attributes", ctypes.c_void_p),
                ("TargetAlias", wintypes.LPWSTR), ("UserName", wintypes.LPWSTR)]


advapi32 = None
if sys.platform == "win32":
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    advapi32.CredReadW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(ctypes.POINTER(CREDENTIAL))]
    advapi32.CredWriteW.argtypes = [ctypes.POINTER(CREDENTIAL), wintypes.DWORD]
    advapi32.CredDeleteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
    advapi32.CredFree.argtypes = [ctypes.c_void_p]


def read():
    """The saved key, or '' if there is none."""
    if not advapi32:
        return ""
    found = ctypes.POINTER(CREDENTIAL)()
    if not advapi32.CredReadW(NAME, GENERIC, 0, ctypes.byref(found)):
        return ""
    try:
        return ctypes.string_at(found[0].CredentialBlob, found[0].CredentialBlobSize).decode("utf-8")
    finally:
        advapi32.CredFree(found)


def write(key):
    blob = key.encode("utf-8")
    buffer = ctypes.create_string_buffer(blob, len(blob))
    credential = CREDENTIAL(Type=GENERIC, TargetName=NAME, UserName="ADA", Persist=LOCAL_MACHINE,
                            CredentialBlobSize=len(blob), CredentialBlob=ctypes.cast(buffer, ctypes.c_void_p))
    if not advapi32.CredWriteW(ctypes.byref(credential), 0):
        raise ctypes.WinError(ctypes.get_last_error())


def delete():
    advapi32.CredDeleteW(NAME, GENERIC, 0)
