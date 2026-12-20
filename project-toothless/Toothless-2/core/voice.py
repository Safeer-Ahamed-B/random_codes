"""This worker owns playback. Capture waits until playback is over."""
import numpy as np
import config as c


class Voice:
    model = None

    def say(self, text):
        if not c.settings()["speak"]:
            return
        import sounddevice as sd
        from piper import PiperVoice
        if self.model is None:
            self.model = PiperVoice.load(str(c.PIPER))
        chunks = list(self.model.synthesize(text[:480]))
        from core.agent import cancel
        if chunks and not cancel.is_set():
            audio = np.frombuffer(b"".join(x.audio_int16_bytes for x in chunks),
                                  dtype=np.int16)
            sd.play(audio, chunks[0].sample_rate, blocking=True)
