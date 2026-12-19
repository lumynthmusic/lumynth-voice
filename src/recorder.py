"""Capture native-rate mono microphone input and prepare 16 kHz Whisper audio."""
import math
import threading
import numpy as np


def prepare_audio(audio, rate, target=16000):
    from scipy.signal import resample_poly
    data = np.asarray(audio, dtype=np.float32).reshape(-1)
    data = np.nan_to_num(data, nan=0.0, posinf=0.0, neginf=0.0)
    if not data.size:
        return data, 0.0, 0.0
    data = data - np.mean(data, dtype=np.float64)
    if rate != target:
        divisor = math.gcd(int(rate), int(target))
        data = resample_poly(data, target // divisor, rate // divisor).astype(np.float32)
    peak = float(np.max(np.abs(data)))
    rms = float(np.sqrt(np.mean(data ** 2)))
    # Boost a quiet recording conservatively; never normalize near silence.
    if rms >= 0.0008 and peak > 0:
        data *= min(4.0, 0.85 / peak, max(1.0, 0.05 / rms))
    return np.clip(data, -1, 1), rms, peak


class AudioRecorder:
    def __init__(self, sample_rate=16000, device=None, channel=1):
        self.sample_rate = sample_rate
        self.device = device
        self.channel = channel
        self._frames = []
        self._stream = None
        self._lock = threading.Lock()
        self.native_rate = sample_rate
        self.overflows = 0
        self.last_levels = (0.0, 0.0)
        self.is_recording = False

    def _callback(self, indata, frames, time_info, status):
        if self.is_recording:
            if status:
                self.overflows += 1
            self._frames.append(indata[:, self.channel - 1].copy())

    def start(self):
        import sounddevice as sd
        with self._lock:
            if self.is_recording:
                return
            info = sd.query_devices(self.device, "input")
            if self.channel < 1 or self.channel > info["max_input_channels"]:
                raise ValueError("Invalid microphone channel")
            self.native_rate = int(round(info["default_samplerate"]))
            self._frames = []
            self.overflows = 0
            stream = sd.InputStream(device=self.device, samplerate=self.native_rate,
                                    channels=self.channel, dtype="float32",
                                    callback=self._callback)
            self._stream = stream
            self.is_recording = True
            try:
                stream.start()
            except Exception:
                self.is_recording = False
                self._stream = None
                stream.close()
                raise

    def stop(self):
        with self._lock:
            if self._stream is None:
                return np.array([], dtype=np.float32)
            stream, self._stream = self._stream, None
            try:
                stream.stop()
            finally:
                self.is_recording = False
                stream.close()
            frames, self._frames = self._frames, []
            data = np.concatenate(frames) if frames else np.array([], dtype=np.float32)
            data, rms, peak = prepare_audio(data, self.native_rate, self.sample_rate)
            self.last_levels = (rms, peak)
            return data
