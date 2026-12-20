import numpy as np
import config as c


def unit(x):
    x = np.asarray(x, dtype=np.float32)
    n = np.linalg.norm(x)
    if x.ndim != 1 or not np.isfinite(n) or n < 1e-8:
        raise ValueError("Invalid embedding")
    return x / n


class Speaker:
    def __init__(self):
        from speechbrain.inference.speaker import EncoderClassifier
        from speechbrain.utils.fetching import LocalStrategy
        folder = c.MODELS / "speaker"
        self.encoder = EncoderClassifier.from_hparams(
            source=str(folder), savedir=str(c.MODELS / "ecapa"),
            overrides={"pretrained_path": folder.as_posix()},
            local_strategy=LocalStrategy.COPY, run_opts={"device": "cpu"})

    def embed(self, audio):
        import torch
        x = np.asarray(audio, dtype=np.float32).reshape(-1)
        if len(x) < c.RATE or not np.isfinite(x).all() or np.std(x) < 0.002:
            raise ValueError("Too short or quiet")
        with torch.inference_mode():
            out = self.encoder.encode_batch(torch.from_numpy(x.copy())[None, :])
        return unit(out.cpu().numpy().reshape(192))

    def score(self, audio, owner):
        return float(self.embed(audio) @ unit(owner))

    def verify(self, audio, owner, threshold):
        return self.score(audio, owner) >= threshold


def load_owner():
    return unit(np.load(c.PRINT, allow_pickle=False).reshape(192))
