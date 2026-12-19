"""Interactive, exact-text desktop verification (no microphone or model)."""
import queue
import threading
import tkinter as tk
from tkinter import ttk
from src.typer import paste_text, focused_target

EXPECTED = "سلام، الان در حال تست هستیم. Lumynth Voice 123"


def main():
    root = tk.Tk()
    root.title("Lumynth Voice — Exact insertion test")
    root.geometry("620x260")
    ttk.Label(root, text="Click Run and keep this window focused.").pack(pady=10)
    field = tk.Text(root, height=4, wrap="word", font=("Segoe UI", 14))
    field.pack(fill="x", padx=15)
    status = tk.StringVar(value="This tests typing only, not speech recognition.")
    ttk.Label(root, textvariable=status, wraplength=580).pack(pady=10)
    events = queue.Queue()

    def run():
        button.configure(state="disabled")
        field.delete("1.0", "end")
        field.focus_set()
        root.after(250, start)

    def start():
        if root.focus_get() != field:
            status.set("Focus lost; click Run again.")
            button.configure(state="normal")
            return
        target = focused_target()
        def task():
            try:
                paste_text(EXPECTED, target=target)
                events.put(None)
            except Exception as exc:
                events.put(str(exc))
        threading.Thread(target=task, daemon=True).start()

    def poll():
        try:
            result = events.get_nowait()
        except queue.Empty:
            pass
        else:
            actual = field.get("1.0", "end-1c")
            if result:
                status.set("ERROR: " + result)
            elif actual == EXPECTED:
                status.set("PASS — exact match, including Persian and 123.")
            else:
                status.set("FAIL — text does not match. Actual: " + repr(actual))
            print(status.get(), flush=True)
            button.configure(state="normal")
        root.after(100, poll)

    button = ttk.Button(root, text="Run exact test", command=run)
    button.pack()
    root.after(100, poll)
    root.mainloop()


if __name__ == "__main__":
    main()
