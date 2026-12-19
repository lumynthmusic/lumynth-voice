"""Optional original desktop control panel; the dictation engine stays separate."""
import subprocess
import sys
import threading
import queue
import tkinter as tk
from tkinter import ttk
from pathlib import Path
from src.languages import LANGUAGES, MODELS, language_choices


class ControlPanel:
    def __init__(self, root):
        self.root = root
        root.title("Lumynth Voice — Control")
        root.geometry("760x585")
        root.minsize(530, 420)
        self.proc = None
        self.events = queue.Queue()
        self.vars = {name: tk.StringVar(value=value) for name, value in (
            ("Language", "fa — " + LANGUAGES["fa"]), ("Model", "large-v3"), ("Device", "cpu"),
            ("Input method", "auto"), ("Microphone", ""), ("Channel", "1"))}
        panel = ttk.Frame(root, padding=20)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="Lumynth Voice", font=("Segoe UI", 21, "bold")).pack(anchor="w")
        ttk.Label(panel, text="Local dictation • Ctrl+Alt+H to speak", font=("Segoe UI", 11)).pack(anchor="w", pady=(0, 14))
        settings = ttk.Frame(panel)
        settings.pack(fill="x")
        choices = {"Language": language_choices(),
                   "Model": MODELS,
                   "Device": ("cpu","cuda"), "Input method": ("auto","unicode","clipboard")}
        for i, (name, var) in enumerate(self.vars.items()):
            ttk.Label(settings, text=name).grid(row=i, column=0, sticky="w", pady=4)
            widget = ttk.Combobox(settings, textvariable=var, values=choices[name], state="readonly") if name in choices else ttk.Entry(settings, textvariable=var)
            widget.grid(row=i, column=1, sticky="ew", padx=12)
        settings.columnconfigure(1, weight=1)
        buttons = ttk.Frame(panel)
        buttons.pack(fill="x", pady=12)
        self.start_button = ttk.Button(buttons, text="Start", command=self.start)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(buttons, text="Stop", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=5)
        ttk.Button(buttons, text="List microphones", command=lambda:self.launch(["--list-mics"])).pack(side="left", padx=5)
        ttk.Button(buttons, text="Test typing", command=lambda:self.launch(["--test-paste","--paste-method",self.vars["Input method"].get()])).pack(side="left", padx=5)
        ttk.Button(buttons, text="Download model", command=self.download).pack(side="left", padx=5)
        ttk.Label(panel, text="One multilingual model covers all supported languages. Choose another model to download it.").pack(anchor="w")
        self.status = tk.StringVar(value="Stopped")
        ttk.Label(panel, textvariable=self.status).pack(anchor="w")
        self.output = tk.Text(panel, height=9, wrap="word", font=("Consolas",10), state="disabled")
        self.output.pack(fill="both", expand=True, pady=(6,0))
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(75, self.poll)

    def download(self):
        self.launch(["--download-model", "--language", self.language_code(), "--model", self.vars["Model"].get()])

    def language_code(self):
        return self.vars["Language"].get().split(" — ", 1)[0]

    def start(self):
        v = self.vars
        args = ["--language",self.language_code(),"--model",v["Model"].get(),
                "--device",v["Device"].get(),"--paste-method",v["Input method"].get(),
                "--channel",v["Channel"].get()]
        if v["Microphone"].get().strip():
            args += ["--mic",v["Microphone"].get().strip()]
        self.launch(args)

    def launch(self, args):
        if self.proc is not None and self.proc.poll() is None:
            self.status.set("Stop the current operation first.")
            return
        import os
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
        try:
            self.proc = subprocess.Popen([sys.executable,"-m","src.main",*args],
                cwd=Path(__file__).resolve().parent.parent, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
                env=env, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        except OSError as exc:
            self.status.set(str(exc))
            return
        proc = self.proc
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.status.set("Running / loading model…")
        def read():
            for line in proc.stdout:
                self.events.put((proc, line))
            proc.wait()
            self.events.put((proc, None))
        threading.Thread(target=read, daemon=True).start()

    def poll(self):
        try:
            while True:
                proc, line = self.events.get_nowait()
                if proc is not self.proc:
                    continue
                if line is None:
                    self.status.set(f"Stopped (exit {proc.returncode})")
                    self.start_button.configure(state="normal")
                    self.stop_button.configure(state="disabled")
                else:
                    self.output.configure(state="normal")
                    self.output.insert("end",line)
                    # Keep bounded, visible session log; no disk history.
                    if int(self.output.index("end-1c").split(".")[0]) > 300:
                        self.output.delete("1.0","50.0")
                    self.output.see("end")
                    self.output.configure(state="disabled")
                    self.status.set(line.strip()[:140])
        except queue.Empty:
            pass
        self.root.after(75,self.poll)

    def stop(self):
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
            self.status.set("Stopping…")

    def close(self):
        self.stop()
        self.root.destroy()


def main():
    root = tk.Tk()
    ControlPanel(root)
    root.mainloop()


if __name__ == "__main__":
    main()
