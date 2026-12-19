"""Windows Unicode SendInput does not touch the clipboard; other modes are explicit."""
import ctypes
import platform
import time


def _windows():
    return platform.system() == "Windows"


def focused_target():
    if not _windows():
        return None
    from ctypes import wintypes as w
    user = ctypes.WinDLL("user32", use_last_error=True)
    user.GetForegroundWindow.restype = w.HWND
    user.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.c_void_p]
    user.GetWindowThreadProcessId.restype = w.DWORD

    class GUIINFO(ctypes.Structure):
        _fields_ = [("cbSize", w.DWORD), ("flags", w.DWORD),
                    *[(name, w.HWND) for name in ("active", "focus", "capture",
                       "menu", "move", "caret")], ("rect", w.RECT)]

    hwnd = user.GetForegroundWindow()
    g = GUIINFO()
    g.cbSize = ctypes.sizeof(g)
    user.GetGUIThreadInfo.argtypes = [w.DWORD, ctypes.POINTER(GUIINFO)]
    ok = user.GetGUIThreadInfo(user.GetWindowThreadProcessId(hwnd, None), ctypes.byref(g))
    return (hwnd, g.focus if ok else None)


def utf16_units(text):
    data = text.encode("utf-16-le")
    return [int.from_bytes(data[i:i+2], "little") for i in range(0, len(data), 2)]


def windows_unicode(text):
    from ctypes import wintypes as w
    ptr = ctypes.c_size_t

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", w.WORD), ("wScan", w.WORD), ("dwFlags", w.DWORD),
                    ("time", w.DWORD), ("dwExtraInfo", ptr)]

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", w.LONG), ("dy", w.LONG), ("mouseData", w.DWORD),
                    ("dwFlags", w.DWORD), ("time", w.DWORD), ("dwExtraInfo", ptr)]

    class HARDWAREINPUT(ctypes.Structure):
        _fields_ = [("uMsg", w.DWORD), ("wParamL", w.WORD), ("wParamH", w.WORD)]

    class DATA(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT), ("hi", HARDWAREINPUT)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", w.DWORD), ("data", DATA)]

    user = ctypes.WinDLL("user32", use_last_error=True)
    user.SendInput.argtypes = [w.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
    user.SendInput.restype = w.UINT
    events = []
    for unit in utf16_units(text):
        for flags in (4, 6):
            event = INPUT()
            event.type = 1
            event.data.ki = KEYBDINPUT(0, unit, flags, 0, 0)
            events.append(event)
    if events:
        buffer = (INPUT * len(events))(*events)
        count = user.SendInput(len(events), buffer, ctypes.sizeof(INPUT))
        if count != len(events):
            raise RuntimeError(f"Windows accepted {count}/{len(events)} input events. "
                               "Target may be elevated or blocked; partial text is possible.")


def clipboard_sequence():
    return ctypes.WinDLL("user32").GetClipboardSequenceNumber() if _windows() else None


def windows_has_nontext_clipboard():
    user = ctypes.WinDLL("user32", use_last_error=True)
    if not user.OpenClipboard(None):
        raise RuntimeError("Clipboard is busy; retry or use Unicode mode.")
    try:
        fmt = 0
        while True:
            fmt = user.EnumClipboardFormats(fmt)
            if fmt == 0:
                return False
            if fmt not in (1, 7, 13, 16):  # text, OEM text, Unicode text, locale
                return True
    finally:
        user.CloseClipboard()


def paste_text(text, delay_sec=0.08, restore_clipboard=True, method="auto",
               target=None, target_getter=focused_target):
    if not text:
        return
    if target is not None and target_getter() != target:
        raise RuntimeError("Focus changed; no text sent. Re-focus the original field.")
    if method == "auto":
        method = "unicode" if _windows() else "clipboard"
    if method == "unicode":
        if not _windows():
            raise RuntimeError("Unicode injection is Windows-only.")
        windows_unicode(text)
        return
    import pyperclip
    from pynput.keyboard import Controller, Key
    if restore_clipboard and _windows() and windows_has_nontext_clipboard():
        raise RuntimeError("Clipboard contains non-text data. Use Unicode mode to preserve it.")
    previous = pyperclip.paste() if restore_clipboard else None
    pyperclip.copy(text)
    sequence = clipboard_sequence()
    try:
        time.sleep(delay_sec)
        if target is not None and target_getter() != target:
            raise RuntimeError("Focus changed before paste.")
        kb = Controller()
        mod = Key.cmd if platform.system() == "Darwin" else Key.ctrl
        with kb.pressed(mod):
            kb.press("v")
            kb.release("v")
        time.sleep(0.8)
    finally:
        # Do not overwrite a clipboard modified by the user/another application.
        if previous is not None and pyperclip.paste() == text and (
            sequence is None or clipboard_sequence() == sequence
        ):
            pyperclip.copy(previous)
