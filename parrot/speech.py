"""Ears and voice, both offline on your own computer.

Ears:  faster-whisper turns your recorded words into text.
Voice: Kokoro (kokoro-onnx) speaks, one sentence at a time, so the first sentence plays while the next is being made and
       a press of the talk key stops it mid-reply."""
import os
import re
import threading
import time

from config import data_dir

RATE = 16000


def models_dir():
    d = os.path.join(data_dir(), 'models')
    os.makedirs(d, exist_ok=True)
    return d


KOKORO_MODEL = 'kokoro-v1.0.onnx'
KOKORO_VOICES = 'voices-v1.0.bin'


def sentences(text):
    """Splits a reply into speakable sentences. Very short pieces ("Hi.", "Done.") are joined to a neighbour, so the voice
    doesn't pause after every word or two."""
    parts = [p.strip() for p in re.split(r'(?<=[.!?])\s+', ' '.join(str(text).split())) if p.strip()]
    out, buf = [], ''
    for p in parts:
        buf = f'{buf} {p}' if buf else p
        if len(buf) >= 12:
            out.append(buf)
            buf = ''
    if buf:
        if out:
            out[-1] += ' ' + buf
        else:
            out.append(buf)
    return out


class Ears:
    def __init__(self, cfg):
        self.cfg = cfg
        self.model = None
        self.lock = threading.Lock()

    def load(self):
        with self.lock:
            if self.model is None:
                from faster_whisper import WhisperModel
                device = self.cfg.get('whisper_device') or 'cpu'
                self.model = WhisperModel(self.cfg['whisper_model'], device=device,
                                          compute_type='float16' if device == 'cuda' else 'int8')
        return self.model

    def transcribe(self, audio):
        """audio: float32 numpy array at 16 kHz. Returns the words, or '' for silence."""
        segments, _ = self.load().transcribe(audio, language='en', beam_size=1, vad_filter=True)
        return ' '.join(s.text.strip() for s in segments).strip()


class Voice:
    def __init__(self, cfg):
        self.cfg = cfg
        self.kokoro = None
        self.stopped = threading.Event()
        self.talking = threading.Event()
        self.lock = threading.Lock()

    def load(self):
        if self.kokoro is None:
            from kokoro_onnx import Kokoro
            d = models_dir()
            self.kokoro = Kokoro(os.path.join(d, KOKORO_MODEL), os.path.join(d, KOKORO_VOICES))
        return self.kokoro

    def make(self, text):
        """(samples, sample rate) for one sentence."""
        voice = self.cfg.get('voice') or 'bm_george'
        lang = 'en-gb' if voice.startswith('b') else 'en-us'
        return self.load().create(text, voice=voice, speed=float(self.cfg.get('voice_speed') or 1.0), lang=lang)

    def stop(self):
        self.stopped.set()
        try:
            import sounddevice as sd
            sd.stop()
        except Exception:
            pass

    def say(self, text):
        """Speaks text, sentence by sentence. Returns False if it was stopped part-way."""
        import sounddevice as sd
        with self.lock:
            self.stopped.clear()
            self.talking.set()
            try:
                for s in sentences(text):
                    if self.stopped.is_set():
                        return False
                    samples, rate = self.make(s)
                    if self.stopped.is_set():
                        return False
                    sd.play(samples, rate, device=self.cfg.get('speaker_device'))
                    while sd.get_stream().active:
                        if self.stopped.is_set():
                            sd.stop()
                            return False
                        time.sleep(0.03)
                return True
            finally:
                time.sleep(0.3)                    # let the room go quiet before listening for the wake word again
                self.talking.clear()
