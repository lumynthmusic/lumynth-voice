import platform
import time
import pyperclip
from pynput.keyboard import Controller, Key

keyboard = Controller()


def _paste_modifier() -> Key:
    return Key.cmd if platform.system() == "Darwin" else Key.ctrl


def paste_text(
    text: str,
    delay_sec: float = 0.08,
    restore_clipboard: bool = True,
) -> None:
    if not text:
        return

    previous_clipboard = None
    if restore_clipboard:
        try:
            previous_clipboard = pyperclip.paste()
        except Exception:
            previous_clipboard = None

    pyperclip.copy(text)
    time.sleep(delay_sec)

    mod = _paste_modifier()
    with keyboard.pressed(mod):
        keyboard.press("v")
        keyboard.release("v")

    if restore_clipboard and previous_clipboard is not None:
        time.sleep(0.25)
        try:
            pyperclip.copy(previous_clipboard)
        except Exception:
            pass
