"""Original Lumynth desktop control panel for the native Rust backend."""
import json
import os
import queue
import signal
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path

from src.languages import LANGUAGES
from src.native_engine import NativeEngine, MODELS, DEFAULT_MODEL, display_engine_message


class Panel:
    def __init__(self, root, engine):
        self.root, self.engine = root, engine
        self.proc = None
        self.busy = False
        self.closing = False
        self.events = queue.Queue()
        self.profile_file = engine.root / "profile.json"
        try:
            profile = json.loads(self.profile_file.read_text(encoding="utf-8"))
            if not isinstance(profile, dict):
                profile = {}
        except (OSError, ValueError):
            profile = {}
        self.model = tk.StringVar(value=profile.get("model", DEFAULT_MODEL))
        if self.model.get() not in MODELS:
            self.model.set(DEFAULT_MODEL)
        self.language = tk.StringVar(value=profile.get("language", "fa"))
        self.device = tk.StringVar(value=profile.get("device", "auto"))
        if self.device.get() not in ("auto", "cpu", "gpu"):
            self.device.set("auto")
        self.mic = tk.StringVar(value=profile.get("mic", ""))
        self.hotkey = tk.StringVar(value=profile.get("hotkey", "ctrl+alt+h"))
        self.status = tk.StringVar(value="Ready to configure")
        root.title("Lumynth Voice • Native")
        root.geometry("760x650")
        root.minsize(620, 540)
        root.configure(bg="#11131a")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("Panel.TFrame", background="#11131a")
        style.configure("Panel.TLabel", background="#11131a", foreground="#e7e9f3", font=("Segoe UI", 10))
        style.configure("TButton", padding=8, font=("Segoe UI",10))
        style.configure("Accent.TButton", background="#7363df", foreground="white",
                        font=("Segoe UI",10,"bold"))
        box = ttk.Frame(root, padding=24, style="Panel.TFrame")
        box.pack(fill="both", expand=True)
        tk.Label(box, text="LUMYNTH  /  VOICE", bg="#11131a", fg="#c6baff",
                 font=("Segoe UI", 22, "bold")).pack(anchor="w")
        tk.Label(box, text="Native local dictation  •  Private & offline",
                 bg="#11131a", fg="#a4a9bd", font=("Segoe UI", 10)).pack(anchor="w", pady=(2,18))
        form = ttk.Frame(box, style="Panel.TFrame")
        form.pack(fill="x")
        fields = [("Speech engine", self.model, tuple(MODELS)),
                  ("Spoken language", self.language, ()),
                  ("Compute device", self.device, ("auto","gpu","cpu")),
                  ("Microphone (name fragment)", self.mic, None),
                  ("Push-to-talk shortcut", self.hotkey, ("ctrl+alt+h","ctrl+shift+space","ctrl+alt+d"))]
        self.editors = []
        for i,(label,var,choices) in enumerate(fields):
            ttk.Label(form,text=label,style="Panel.TLabel").grid(row=i,column=0,sticky="w",pady=7)
            if choices is not None:
                widget = ttk.Combobox(form,textvariable=var,values=choices,state="readonly")
            else:
                widget = ttk.Entry(form,textvariable=var)
            widget.grid(row=i,column=1,sticky="ew",padx=(18,0),pady=7)
            form.columnconfigure(1,weight=1)
            self.editors.append(widget)
        self.editors[0].bind("<<ComboboxSelected>>",self.update_languages)
        self.update_languages()
        self.model_label = tk.StringVar(value=MODELS[self.model.get()][0])
        # The description follows model ID selection; the IDs are the real native CLI values.
        ttk.Label(box,textvariable=self.model_label,style="Panel.TLabel").pack(anchor="w",pady=6)
        primary = ttk.Frame(box, style="Panel.TFrame")
        primary.pack(fill="x", pady=(10,4))
        self.start_button = ttk.Button(primary,text="Start dictation",style="Accent.TButton",command=self.start)
        self.start_button.pack(side="left",padx=(0,8))
        self.stop_button = ttk.Button(primary,text="Stop",command=self.stop,state="disabled")
        self.stop_button.pack(side="left")
        self.force_button = ttk.Button(primary,text="Force stop",command=self.force_stop,state="disabled")
        self.force_button.pack(side="left",padx=8)
        actions = ttk.Frame(box, style="Panel.TFrame")
        actions.pack(fill="x", pady=8)
        self.tools = []
        for label, fn in (("Download model",self.download),("Microphones",self.devices),
                          ("Test WAV",self.wav),("Model status",self.check)):
            b = ttk.Button(actions,text=label,command=fn)
            b.pack(side="left",padx=(0,6))
            self.tools.append(b)
        tk.Label(box,textvariable=self.status,bg="#242735",fg="#e3e1fa",
                 font=("Segoe UI",11),anchor="w",padx=12,pady=9).pack(fill="x",pady=(5,8))
        self.output = tk.Text(box,height=8,wrap="word",bg="#1c1e2a",fg="#dfe2f0",relief="flat",
                              font=("Consolas",10),padx=10,pady=10,state="disabled")
        self.output.pack(fill="both",expand=True)
        ttk.Button(box, text="About / third-party notices", command=self.about).pack(anchor="e", pady=(6,0))
        root.protocol("WM_DELETE_WINDOW",self.close)
        root.after(100,self.poll)

    def about(self):
        messagebox.showinfo("About Lumynth Voice", "Lumynth Voice 0.4.1\nIndependent Lumynth control panel.\nNative backend: Hex v3.9.1, MIT, copyright Christopher Langton.\nLicense: native/LICENSE-HEX.txt\nSource: github.com/anomalyco/hex")

    def update_languages(self, _=None):
        codes = MODELS[self.model.get()][1]
        labels = ["auto — Automatic"] if "auto" in codes else []
        labels += [f"{code} — {LANGUAGES[code]}" for code in sorted(codes & LANGUAGES.keys(),
                   key=lambda c: (c != "fa", LANGUAGES[c]))]
        current = self.language.get().split(" — ",1)[0]
        self.editors[1].configure(values=labels)
        self.language.set(next((label for label in labels if label.split(" — ",1)[0]==current),labels[0]))
        if hasattr(self,"model_label"):
            self.model_label.set(MODELS[self.model.get()][0])

    def options(self):
        return {"model":self.model.get(),"language":self.language.get().split(" — ",1)[0],
                "device":self.device.get(),"mic":self.mic.get(),"hotkey":self.hotkey.get()}

    def save(self, options):
        self.profile_file.parent.mkdir(parents=True,exist_ok=True)
        temp = self.profile_file.with_suffix(".tmp")
        temp.write_text(json.dumps(options,ensure_ascii=False,indent=2),encoding="utf-8")
        os.replace(temp,self.profile_file)

    def lock(self):
        self.busy = True
        for b in [self.start_button,*self.tools]:
            b.configure(state="disabled")
        for e in self.editors:
            e.configure(state="disabled")

    def unlock(self):
        self.busy = False
        for b in [self.start_button,*self.tools]:
            b.configure(state="normal")
        for i,e in enumerate(self.editors):
            e.configure(state="normal" if i==3 else "readonly")
        self.stop_button.configure(state="disabled")
        self.force_button.configure(state="disabled")

    def error_text(self, error):
        if isinstance(error, subprocess.CalledProcessError):
            return f"Voice engine command failed (exit {error.returncode}).\n{error.stderr or ''}"
        return str(error)

    def action(self, label, fn):
        if self.busy:
            return
        self.lock()
        self.status.set(label)
        def run():
            try:
                result = fn()
                self.events.put(("completed",str(result or "Done.")))
            except Exception as exc:
                self.events.put(("error",self.error_text(exc)))
        threading.Thread(target=run,daemon=True).start()

    def download(self):
        o=self.options()
        self.action("Downloading / verifying model — see terminal progress",
                    lambda:self.engine.download_model(o["model"],o["language"]))

    def check(self):
        o=self.options()
        self.action("Checking installed model",lambda:self.engine.model_status(o["model"],o["language"]))

    def devices(self):
        self.action("Reading WASAPI devices",self.engine.devices)

    def wav(self):
        p=filedialog.askopenfilename(filetypes=[("WAV audio","*.wav")])
        if p:
            o=self.options()
            self.action("Transcribing local audio",lambda:self.engine.transcribe(p,o["model"],o["language"]))

    def start(self):
        if self.busy:
            return
        o=self.options()
        try:
            self.save(o)
        except OSError as e:
            self.status.set(str(e))
            return
        self.lock()
        self.status.set("Loading native engine…")
        def run():
            try:
                proc=self.engine.listen(**o)
                self.events.put(("process",proc))
                for line in proc.stdout:
                    self.events.put(("line",display_engine_message(line.rstrip())))
                self.events.put(("exit",proc.wait()))
            except Exception as e:
                self.events.put(("error",self.error_text(e)))
        threading.Thread(target=run,daemon=True).start()

    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                self.proc.send_signal(signal.CTRL_BREAK_EVENT)
                self.status.set("Stopping native listener…")
                self.stop_button.configure(state="disabled")
                self.root.after(12000, self.offer_force)
            except (OSError, ValueError, AttributeError) as e:
                self.status.set(f"Graceful stop unavailable: {e}")
                self.offer_force()

    def offer_force(self):
        if self.proc and self.proc.poll() is None:
            self.force_button.configure(state="normal")
            self.status.set("Listener still running. Force stop is available.")

    def force_stop(self):
        if self.proc and self.proc.poll() is None and messagebox.askyesno(
                "Stop now?", "Any ongoing recording will be lost. Stop the native engine?"):
            self.proc.terminate()

    def append(self,line):
        self.output.configure(state="normal")
        self.output.insert("end",line+"\n")
        if int(self.output.index("end-1c").split(".")[0])>300:
            self.output.delete("1.0","50.0")
        self.output.see("end")
        self.output.configure(state="disabled")

    def poll(self):
        try:
            while True:
                kind,value=self.events.get_nowait()
                if kind=="process":
                    self.proc=value
                    self.stop_button.configure(state="normal")
                elif kind=="line":
                    self.append(value)
                    if "is ready on" in value:
                        self.status.set("Listening • Hold selected shortcut and speak")
                elif kind=="exit":
                    self.proc=None
                    self.status.set(f"Stopped (exit {value})")
                    self.unlock()
                    if self.closing:
                        self.root.destroy()
                        return
                else:
                    self.append(value)
                    self.status.set("Error — see details" if kind=="error" else "Done")
                    self.unlock()
        except queue.Empty:
            pass
        self.root.after(100,self.poll)

    def close(self):
        if self.proc and self.proc.poll() is None:
            self.closing=True
            self.stop()
        elif self.busy:
            messagebox.showinfo("Please wait","Wait for the current native operation to finish.")
        else:
            self.root.destroy()


def main():
    root=tk.Tk()
    try:
        engine=NativeEngine()
        engine.root.mkdir(parents=True,exist_ok=True)
        # Prevent multiple Lumynth control panels from writing the same profile/settings.
        import msvcrt
        lock=(engine.root / "panel.lock").open("a+b")
        lock.seek(0)
        if lock.read(1)==b"":
            lock.write(b"0")
            lock.flush()
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            raise RuntimeError("Lumynth Voice is already open.")
        try:
            Panel(root,engine)
            root.mainloop()
        finally:
            lock.close()
    except Exception as e:
        messagebox.showerror("Lumynth Voice",str(e))
        root.destroy()


if __name__=="__main__":
    main()
