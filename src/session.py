"""Deterministic push-to-talk state machine, independent of OS and speech model."""


class Session:
    def __init__(self, hotkey="h"):
        self.hotkey = hotkey
        self.down = set()
        self.state = "idle"

    @property
    def chord(self):
        return bool({"ctrl_l", "ctrl_r", "ctrl"} & self.down and
                    {"alt_l", "alt_r", "alt"} & self.down and self.hotkey in self.down)

    @property
    def keys_clear(self):
        return not (self.down & {"ctrl", "ctrl_l", "ctrl_r", "alt", "alt_l", "alt_r",
                                "alt_gr", self.hotkey, "shift", "shift_l", "shift_r",
                                "cmd", "cmd_l", "cmd_r"})

    def press(self, name):
        fresh = name not in self.down
        self.down.add(name)
        if fresh and name == self.hotkey and self.chord and self.state == "idle":
            self.state = "recording"
            return "start"
        return None

    def release(self, name):
        self.down.discard(name)
        if self.state == "recording" and not self.chord:
            self.state = "processing"
            return "stop"
        return None

    def timeout(self):
        if self.state == "recording":
            self.state = "processing"
            return "stop"
        return None

    def complete(self):
        self.state = "idle"
