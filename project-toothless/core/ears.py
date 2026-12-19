from collections import deque
import re
import numpy as np
import config as c
from core.biometrics import Speaker, load_owner
from core.macros import normalize, phrase


def after_wake(text, wake):
    words = list(re.finditer(r"[a-zA-Z0-9]+", text))
    target = phrase(wake).split()
    if [normalize(m.group()) for m in words[:len(target)]] != target:
        return None
    return text[words[len(target)-1].end():].strip(" ,.!?:;-")


class Ears:
    def __init__(self):
        from faster_whisper import WhisperModel
        from silero_vad import load_silero_vad
        self.owner = load_owner()
        self.speaker = Speaker()
        self.vad = load_silero_vad()
        self.stt = WhisperModel(str(c.MODELS / c.WHISPER), device="cpu",
                                compute_type="int8", local_files_only=True)

    def capture(self, stop, muted):
        import torch
        import sounddevice as sd
        self.vad.reset_states()
        lead = deque(maxlen=9)
        frames = []
        quiet = 0
        overflow = False
        with sd.InputStream(samplerate=c.RATE, channels=1, device=c.MIC,
                            dtype="float32", blocksize=512) as stream:
            while not stop.is_set() and not muted.is_set():
                data, lost = stream.read(512)
                if lost:
                    return None
                frame = data[:, 0].copy()
                with torch.inference_mode():
                    active = self.vad(torch.from_numpy(frame), c.RATE).item() >= 0.5
                if not frames:
                    lead.append(frame)
                    if active:
                        frames.extend(lead)
                elif len(frames) < 625:
                    frames.append(frame)
                else:
                    overflow = True
                quiet = 0 if active else quiet + 1
                if frames and quiet >= 24:
                    if overflow or len(frames) < 48:
                        return None
                    return np.concatenate(frames[:-18])
        return None

    def recognize(self, audio, state):
        prefs = c.settings()
        try:
            accepted = self.speaker.verify(audio, self.owner, prefs["voice_threshold"])
        except ValueError:
            accepted = False
        if not accepted:
            state("REJECTED")
            return None
        segments, _ = self.stt.transcribe(audio, language="en", beam_size=3,
                                         condition_on_previous_text=False)
        text = " ".join(seg.text for seg in segments).strip()
        command = after_wake(text, prefs["wake_word"])
        if command is not None:
            state("LISTENING")
        return command
