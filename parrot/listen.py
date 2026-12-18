"""The microphone: wake word, hold-to-talk key, and recording until you stop talking.

Two ways to talk:
  - say the wake word ("Hey Jarvis" by default: openWakeWord's free, offline model), then speak;
  - hold the talk key (F9 by default), speak, let go.
Pressing the talk key while the Parrot is speaking stops it. The wake word is ignored while the Parrot speaks, so it can't
wake itself up (there is no echo cancelling in this version: use headphones if your speakers are loud). One request at a
time: while it thinks and answers, what you say is not heard."""
import collections
import queue
import threading
import time

import numpy as np

RATE = 16000
FRAME = 1280                        # 80 ms: what openWakeWord scores at a time


def rms(frame):
    return float(np.sqrt(np.mean(np.square(frame.astype(np.float32))))) if len(frame) else 0.0


def key_from_name(name):
    """'f9', 'scroll_lock', 'pause' or a single character, as a pynput key."""
    from pynput import keyboard
    name = str(name or 'f9').strip().lower()
    if len(name) == 1:
        return keyboard.KeyCode.from_char(name)
    try:
        return getattr(keyboard.Key, name)
    except AttributeError:
        raise SystemExit(f'Unknown talk key "{name}". Use a single character or a key name such as f9 or scroll_lock.')


class Endpoint:
    """Decides when a spoken request has ended, from loudness alone: speech starts when a frame is clearly louder than the
    room's noise floor, and ends after `silence` seconds without that."""

    def __init__(self, floor, silence, max_seconds, start_wait=5.0):
        self.threshold = max(floor * 3.0, 300.0)
        self.silence_frames = int(silence * RATE / FRAME)
        self.max_frames = int(max_seconds * RATE / FRAME)
        self.start_frames = int(start_wait * RATE / FRAME)
        self.frames, self.heard, self.quiet = 0, False, 0

    def push(self, frame):
        """True when the request is over."""
        self.frames += 1
        if rms(frame) >= self.threshold:
            self.heard, self.quiet = True, 0
        elif self.heard:
            self.quiet += 1
        if self.frames >= self.max_frames:
            return True
        if not self.heard:
            return self.frames >= self.start_frames
        return self.quiet >= self.silence_frames


class Listener:
    def __init__(self, cfg, voice):
        self.cfg = cfg
        self.voice = voice
        self.frames = queue.Queue(maxsize=400)
        self.recent = collections.deque(maxlen=25)            # about two seconds, for the noise floor
        self.key_down = threading.Event()
        self.key_pressed = threading.Event()
        self.wake = None

    # ---------------------------------------------------------------- inputs
    def _on_audio(self, data, frames, when, status):
        try:
            self.frames.put_nowait(data[:, 0].copy())
        except queue.Full:
            pass

    def start(self):
        import sounddevice as sd
        from pynput import keyboard
        talk = key_from_name(self.cfg.get('hotkey'))

        def press(k):
            if k != talk or self.key_down.is_set():
                return
            self.key_down.set()
            if self.voice.talking.is_set():
                self.voice.stop()                           # a press while it talks just stops it
            else:
                self.key_pressed.set()

        def release(k):
            if k == talk:
                self.key_down.clear()
        keyboard.Listener(on_press=press, on_release=release, daemon=True).start()
        if self.cfg.get('wake_word'):
            from openwakeword.model import Model
            self.wake = Model(wakeword_models=[self.cfg['wake_word']], inference_framework='onnx')
        self.stream = sd.InputStream(samplerate=RATE, channels=1, dtype='int16', blocksize=FRAME,
                                     device=self.cfg.get('mic_device'), callback=self._on_audio)
        self.stream.start()

    def _woke(self, frame):
        if self.wake is None or self.voice.talking.is_set():
            return False
        scores = self.wake.predict(frame)
        return max(scores.values()) >= float(self.cfg.get('wake_threshold') or 0.5)

    def _drain(self):
        while not self.frames.empty():
            try:
                self.frames.get_nowait()
            except queue.Empty:
                break

    # ---------------------------------------------------------------- one request
    def next_request(self):
        """Blocks until you talk to the Parrot, and returns what you said as float32 audio at 16 kHz (None if nothing
        was said after the wake word)."""
        self._drain()                                       # audio from while it was thinking or talking is old news
        self.key_pressed.clear()
        if self.wake is not None:
            self.wake.reset()
        while True:
            frame = self.frames.get()
            self.recent.append(rms(frame))
            if self.key_pressed.is_set():
                self.key_pressed.clear()
                return self._record_while_held()
            if self._woke(frame):
                if self.wake is not None:
                    self.wake.reset()
                return self._record_until_quiet()

    def _record_while_held(self):
        got = []
        limit = int(float(self.cfg['max_record_seconds']) * RATE / FRAME)
        while self.key_down.is_set() and len(got) < limit:
            got.append(self.frames.get())
        return self._audio(got)

    def _record_until_quiet(self):
        floor = float(np.median(self.recent)) if self.recent else 100.0
        end = Endpoint(floor, float(self.cfg['silence_seconds']), float(self.cfg['max_record_seconds']))
        self._drain()
        got = []
        while True:
            frame = self.frames.get()
            got.append(frame)
            if end.push(frame):
                break
        return self._audio(got) if end.heard else None

    @staticmethod
    def _audio(frames):
        if not frames:
            return None
        return (np.concatenate(frames).astype(np.float32) / 32768.0)

    def close(self):
        try:
            self.stream.stop()
            self.stream.close()
        except Exception:
            pass
        time.sleep(0.05)
