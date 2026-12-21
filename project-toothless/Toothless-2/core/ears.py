"""Toothless bilingual listener. Keep speaker verification ahead of both decoders."""
import os
import time
from concurrent.futures import ThreadPoolExecutor
from collections import deque

END_FRAMES = 19  # 608 ms at 16 kHz. Increase to 28 for longer pauses.

from difflib import SequenceMatcher
import re
import unicodedata
import numpy as np
import config as c
from core.biometrics import Speaker, load_owner

TOKEN = re.compile(r"[a-zA-Z0-9\u0b80-\u0bff]+")
WAKE = {"toothless", "tooth less", "தூத்தில்லச்", "தூத்திலச்", "டூத்லெஸ்",
        "தூத்லெஸ்", "தூத்திலஸ்", "டூத்லஸ்", "தூர்த்திலச்", "துத்திலாச்",
        "துத்தில்", "தூத்தில்து", "துத்தில்லச்", "டூத்லெஸ்ஸ்",    "tooth less",
        "toothles","tootless","toothliss","tootheless",}
APPS = {
    "calculator": ("calculator", "கால்க்கிலேட்டு", "கால்கிலைட்டார்", "கால்குலேட்டர்",
                   "கால்குலேட்டரை", "கால்குலேட்டார்", "கால்க்கிலேட்டார்",
                   "கால்க்கிலேடரு", "கால்கிலிட்டார்", "கால்கிலைடிர்", "கணிப்பான்"),
    "notepad": ("notepad", "நோட்பேட்", "நோட்பேடை"),
    "youtube": ("youtube", "யூடியூப்", "யூட்யூப்"),
    "google": ("google", "கூகுள்", "கூகிள்"),
    "spotify": ("spotify", "ஸ்பாட்டிஃபை", "ஸ்பாட்டிபை"),
    "chrome": ("chrome", "குரோம்", "க்ரோம்"),
    "browser": ("browser", "பிரவுசர்", "உலாவி"),
    "vscode": ("vscode", "visualstudiocode", "விஎஸ்கோடு"),
}
OPEN = ("open", "open pannu", "open pannunga", "openpannu", "openpunny",
        "open பண்ணு", "open பண்ணுங்க", "ஓப்பண் பண்ணு", "ஓப்பன் பண்ணு",
        "ஓபன் பண்ணு", "ஓபன் பண்ணுங்க", "ஓப்பன் பண்ணுங்க", "ஊப்பண் பண்ணு",
        "ஓப்பண்ணு", "ஓபன்", "திற", "திறக்கவும்", "தொர", "தொற", "thora",
        "thira", "eduthu kudu", "எடுத்து கொடு", "திறந்து விடு")


def words(text):
    return " ".join(TOKEN.findall(unicodedata.normalize("NFC", text).casefold()))


def after_wake(text, wake):
    text = unicodedata.normalize("NFC", text).strip()
    target = words(wake)
    if not target:
        return None
    aliases = WAKE if target == "toothless" else {target}
    tokens = list(TOKEN.finditer(text))
    for size in sorted({len(a.split()) for a in aliases}, reverse=True):
        if len(tokens) >= size and " ".join(m[0].casefold() for m in tokens[:size]) in aliases:
            return text[tokens[size-1].end():].strip(" ,.!?:;-…")
    return None


def correct_app(name):
    # Fuzzy matching is restricted to the object of a complete opening request.
    name = re.sub(r"^(?:the|my) | (?:ah|a|ஐ)$", "", words(name))
    if len(name.split()) > 3 or set(name.split()) & {"no", "not", "never", "வேண்டாம்", "வேணாம்"}:
        return None
    name = name.replace(" ", "")
    for app, variants in APPS.items():
        if name in variants:
            return app
    if len(name) < 5:
        return None
    ranks = sorted((max(SequenceMatcher(None, name, v).ratio() for v in variants), app)
                   for app, variants in APPS.items())
    score, app = ranks[-1]
    if score >= .85 and score - ranks[-2][0] >= .08:
        return app
    return None


def known_command(raw):
    key = words(raw)
    if key in {"breathe fire", "breath fire", "bringing fire", "bring fire", "neruppu vidu", "நெருப்பு விடு", "fire vidu", "ஃபயர் விடு", "தீ விடு"}:
        return "breathe fire"
    key = re.sub(r"\b(?:please|konjam)\b|கொஞ்சம்", " ", key)
    key = " ".join(key.split())
    for action in sorted(OPEN, key=len, reverse=True):
        if key.startswith(action + " "):
            name = key[len(action)+1:]
        elif key.endswith(" " + action):
            name = key[:-len(action)-1]
        else:
            continue
        app = correct_app(name)
        if app:
            return "open " + app
    return None


def select_command(candidates, wake):
    known, other = set(), []
    for score, text in candidates:
        raw = after_wake(text, wake)
        if raw is None:
            continue
        action = known_command(raw)
        if action:
            known.add(action)
        else:
            other.append((score, raw))
    if len(known) > 1:
        print("Conflicting app or fire requests. Please repeat.", flush=True)
        return None
    if known:
        return next(iter(known))
    # Preserve other commands, macro names and search queries verbatim.
    return max(other, default=(0, None), key=lambda item: item[0])[1]


class Ears:
    def __init__(self):
        from faster_whisper import WhisperModel
        from silero_vad import load_silero_vad
        import torch
        threads = min(4, max(1, (os.cpu_count() or 4)//2))
        torch.set_num_threads(threads)
        from core.voice_focus import Gate  # Voice Focus v1
        self.focus = Gate()
        self.speaker = Speaker()
        self.vad = load_silero_vad()
        self.pool = ThreadPoolExecutor(2, thread_name_prefix="whisper")
        self.last_voice = time.perf_counter()
        self.follow_until = 0.
        self.speech_start = 0.
        self.wake = c.settings()["wake_word"]
        for device in ("cuda", "cpu"):
            try:
                self.stt = WhisperModel(str(c.MODELS / c.WHISPER), device=device,
                    compute_type="float16" if device=="cuda" else "int8",
                    cpu_threads=threads, local_files_only=True, num_workers=2)
                self.decode_pair(np.zeros(c.RATE, dtype=np.float32))
                print("Whisper ready on", device, flush=True)
                break
            except (RuntimeError, OSError, ValueError) as exc:
                if device=="cpu":
                    raise
                print("GPU warmup failed, retrying on CPU:", exc, flush=True)
                self.pool.shutdown(wait=True)
                self.stt = None
                self.pool = ThreadPoolExecutor(2)

    def decode(self, audio, language):
        segments, _ = self.stt.transcribe(
            audio, language=language, task="transcribe", beam_size=5, best_of=5,
            temperature=0.0, condition_on_previous_text=False,initial_prompt=self.wake.title() + ", Calculator, Notepad, YouTube."
        )
        parts = list(segments)
        text = " ".join(part.text.strip() for part in parts).strip()
        score = sum(p.avg_logprob for p in parts) / max(1, len(parts))
        return score, text

    def decode_pair(self, audio):
        jobs = [self.pool.submit(self.decode, audio, lang) for lang in ("en", "ta")]
        return [job.result() for job in jobs]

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
                        self.speech_start = time.perf_counter()
                        frames.extend(lead)
                elif len(frames) < 625:
                    frames.append(frame)
                else:
                    overflow = True
                quiet = 0 if active else quiet + 1
                if active:
                    self.last_voice = time.perf_counter()
                if frames and quiet >= END_FRAMES:
                    trim = END_FRAMES - 10
                    if overflow or len(frames) < trim + (c.RATE + 511) // 512:
                        return None
                    return np.concatenate(frames[:-trim])
        return None

    def recognize(self, audio, state):
        prefs = c.settings()
        if hasattr(self, "focus"):
            if not self.focus.check(self.speaker, audio):
                state("REJECTED")
                return None
        else:
            try:
                similarity = self.speaker.score(audio, self.owner)
            except ValueError:
                state("REJECTED")
                return None
            print(f"Voice similarity: {similarity:.3f}", flush=True)
            if not similarity >= prefs["voice_threshold"]:
                state("REJECTED")
                return None
    
        verified = time.perf_counter()
        self.wake = prefs["wake_word"]
        pair = self.decode_pair(audio)
        candidates = [(score, text) for score, text in pair if text]
        for lang, (_, text) in zip(("en", "ta"), pair):
            print(f"{lang}: {text}", flush=True)
        print(f"End of speech to verification: {verified-self.last_voice:.2f}s | "
              f"Transcription: {time.perf_counter()-verified:.2f}s", flush=True)

        if (0 < self.speech_start < self.follow_until and
                not any(after_wake(t,self.wake) is not None for _,t in candidates)):
            # A wake-only greeting allows a verified follow-up for ten seconds.
            candidates = [(s,self.wake + " " + t) for s,t in candidates]
        command = select_command(candidates, self.wake)
        if command is not None:
            print("Corrected command:", command, flush=True)
            state("LISTENING")
        else:
            print("No matching wake phrase or ambiguous command.", flush=True)
        return command
