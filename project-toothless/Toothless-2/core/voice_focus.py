"""Local speaker gate. No network, transcription or actions in this module."""
import os
from pathlib import Path
import numpy as np
import config as c
from core.biometrics import unit

RATE=16000
MIN_SCORE=.50
PROFILE=Path(os.getenv("LOCALAPPDATA",str(Path.home())))/"Toothless-2"/"voice-focus-v1.npz"

def microphone():
    import sounddevice as sd
    device=sd.query_devices(c.MIC,"input")
    sd.check_input_settings(device=c.MIC,channels=1,samplerate=RATE,dtype="float32")
    return str(device["name"])+" / "+sd.query_hostapis(device["hostapi"])["name"]

def reduce_stationary(x,keep):
    # Estimate the noise spectrum only from non-speech frames. Limit gain
    # reduction to avoid removing quiet speech and speaker characteristics.
    pad=(-len(x))%512
    padded=np.pad(x,(256,pad+256))
    w=np.sqrt(np.hanning(512))
    frames=np.lib.stride_tricks.sliding_window_view(padded,512)[::256]
    spec=np.fft.rfft(frames*w,axis=1)
    silent=spec[1::2][~keep]
    if len(silent)<4:
        return x
    bed=np.median(np.abs(silent)**2,axis=0)
    power=np.abs(spec)**2
    ratio=np.clip(1.-bed/(power+1e-10),.24,1.)
    scale=np.sqrt((2*ratio+np.roll(ratio,1,0)+np.roll(ratio,-1,0))/4)
    clean=np.fft.irfft(spec*scale,n=512,axis=1)*w
    out=np.zeros_like(padded)
    for i,row in enumerate(clean):
        out[i*256:i*256+512]+=row
    return out[256:256+len(x)]

def prepare(audio, detector):
    x=np.asarray(audio,dtype=np.float32).ravel()
    if c.RATE!=RATE or not np.isfinite(x).all() or x.size<RATE:
        raise ValueError("Short or invalid audio. Say the name and command together.")
    # Use the same speech mask for fixed enrollment recordings and live commands.
    marks=np.asarray(detector(x),dtype=bool)
    if marks.size!=(len(x)+511)//512 or marks.sum()<24:
        raise ValueError("Not enough clear speech. Say a full command.")
    active=np.repeat(marks,512)[:len(x)]
    if np.mean(np.abs(x[active])>=.995)>.005:
        raise ValueError("Input is clipping. Reduce mic gain or move back.")
    x=x-x.mean()
    # Remove low-frequency rumble with a smooth high-pass response.
    f=np.fft.rfftfreq(len(x),1/RATE)
    x=np.fft.irfft(np.fft.rfft(x)*f**2/(f**2+75**2),n=len(x)).astype('f4')
    rms=float(np.sqrt(np.mean(x[active]**2)))
    if rms<.002:
        raise ValueError("Voice too quiet. Check the selected mic and move closer.")
    # Leave a little context at the boundaries and discard long non-speech gaps.
    keep=np.convolve(marks.astype(int),np.ones(7,int),'same')>0
    samples=np.repeat(keep,512)[:len(x)]
    noise=x[~samples]
    if len(noise)>=2048:
        bed=float(np.sqrt(np.mean(noise**2)))
        if bed>rms*.63:
            raise ValueError("Background too loud relative to speech. Move closer and retry.")
    y=reduce_stationary(x,keep)[samples]
    # Preserve context for shorter accepted words without fabricating speech.
    if len(y)<RATE:
        raise ValueError("Too little speech context. Repeat with the full command.")
    gain=min(.075/rms,.94/max(float(np.max(np.abs(y))),1e-6))
    return np.ascontiguousarray(y*gain,dtype='f4')

class Detector:
    def __init__(self):
        from silero_vad import load_silero_vad
        self.model=load_silero_vad()
    def __call__(self,x):
        import torch
        self.model.reset_states()
        frames=np.pad(x,(0,(-len(x))%512)).reshape(-1,512)
        with torch.inference_mode():
            return [self.model(torch.from_numpy(a),RATE).item()>=.5 for a in frames]

def centroid(vectors):
    v=np.stack([unit(a) for a in vectors])
    if v.shape!=(8,192):
        raise ValueError("Need eight valid enrollment samples.")
    # Lower influence of samples far from the most representative recording.
    similarities=v@v.T
    support=np.median(similarities,axis=1)
    if support.min()<.35:
        raise ValueError(f"Inconsistent enrollment at sample {support.argmin()+1}. Check mic and repeat alone.")
    return unit(np.average(v,axis=0,weights=support**2))

def scores(speaker,audio,owner):
    whole=float(speaker.embed(audio)@owner)
    parts=[]
    # Test overlapping portions on longer phrases to catch changes of speaker.
    if len(audio)>=int(2.7*RATE):
        length=int(1.85*RATE)
        for start in np.linspace(0,len(audio)-length,int(np.ceil((len(audio)-length)/RATE))+1,dtype=int):
            parts.append(float(speaker.embed(audio[start:start+length])@owner))
    if not np.isfinite([whole]+parts).all():
        raise ValueError("Invalid speaker score.")
    return whole,parts

def decision(values,threshold):
    whole,parts=values
    return whole>=threshold and all(s>=max(.40,threshold-.14) for s in parts)

def calibrate(mine,others):
    if len(mine)<4 or (others and len(others)<3):
        raise ValueError("Insufficient calibration samples.")
    low=min(v[0] for v in mine)
    high=max((v[0] for v in others),default=-1.)
    if others and low-high<.14:
        raise ValueError("Owner and comparison scores too close. Try a closer microphone.")
    threshold=max(MIN_SCORE if others else .65,high+.10,low-.075)
    if not .5<=threshold<=1 or not all(decision(v,threshold) for v in mine) or any(decision(v,threshold) for v in others):
        raise ValueError("No reliable cutoff found. Move closer, check noise and repeat enrollment.")
    return threshold

def save(owner,threshold,mic):
    import tempfile
    PROFILE.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=PROFILE.parent,delete=False) as f:
        np.savez(f,owner=owner,threshold=threshold,mic=mic)
    os.replace(f.name,PROFILE)

def load():
    with np.load(PROFILE,allow_pickle=False) as p:
        if str(p["mic"].item())!=microphone():
            raise ValueError("Input device changed. Restore the enrolled mic or rerun Apply.cmd.")
        owner=unit(p["owner"])
        threshold=float(p["threshold"].item())
        if owner.shape!=(192,) or not MIN_SCORE<=threshold<=1:
            raise ValueError("Invalid profile. Rerun Apply.cmd.")
        return owner,threshold

class Gate:
    def __init__(self):
        self.owner,self.threshold=load()
        self.detect=Detector()
        print(f"Voice Focus | {microphone()} | cutoff {self.threshold:.3f}",flush=True)
    def check(self,speaker,audio):
        try:
            values=scores(speaker,prepare(audio,self.detect),self.owner)
            ok=decision(values,self.threshold)
            detail=f" | weakest section {min(values[1]):.3f}" if values[1] else ""
            print(f"Voice similarity: {values[0]:.3f} | cutoff {self.threshold:.3f}{detail} | "
                  +("accepted" if ok else "rejected"),flush=True)
            return ok
        except ValueError as exc:
            print("Voice rejected:",exc,flush=True)
            return False
