import os
import sys

start_frame = int(os.environ.get('START_FRAME', '1'))
end_frame = int(os.environ.get('END_FRAME', '300'))
fps = 24.0
out_wav = os.path.abspath(os.environ.get('OUTPUT_AUDIO_WAV', 'output/race_audio.wav'))
os.makedirs(os.path.dirname(out_wav), exist_ok=True)

# Step 4B: Generate Synced Twin-Engine Roar + Finish Whoosh + Roaring Stadium Crowd Cheer (WAV)
import wave, numpy as np
from scipy.signal import butter, lfilter

SR = 44100
DUR = 12.5
N = int(SR * DUR)
t = np.linspace(0, DUR, N, dtype=np.float32)

def bp(sig, lo, hi, order=3):
    b, a = butter(order, [lo/(0.5*SR), hi/(0.5*SR)], btype='band')
    return lfilter(b, a, sig).astype(np.float32)

def lp(sig, cut, order=3):
    b, a = butter(order, cut/(0.5*SR), btype='low')
    return lfilter(b, a, sig).astype(np.float32)

rng = np.random.default_rng(77)

# Twin racing V8 engines revving with gear shifts (0s -> 9.6s), then coasting down
f1 = np.piecewise(t, [t < 3.0, (t >= 3.0) & (t < 6.2), (t >= 6.2) & (t < 9.6), t >= 9.6],
                  [lambda x: 95 + 48*x, lambda x: 145 + 42*(x-3.0), lambda x: 185 + 36*(x-6.2), lambda x: 260 - 52*(x-9.6)])
f2 = f1 * 1.07 + 8.0 * np.sin(2*np.pi*0.7*t)
ph1 = 2 * np.pi * np.cumsum(np.maximum(60.0, f1)) / SR
ph2 = 2 * np.pi * np.cumsum(np.maximum(60.0, f2)) / SR
eng_l = (0.45*np.sin(ph1) + 0.30*np.sin(2*ph1) + 0.18*np.sin(3*ph1) + 0.12*np.sin(ph2)) * 0.28
eng_r = (0.45*np.sin(ph2) + 0.30*np.sin(2*ph2) + 0.18*np.sin(3*ph2) + 0.12*np.sin(ph1)) * 0.28

# High-speed exhaust rasp + wind rush
rasp = bp(rng.standard_normal(N).astype(np.float32), 240, 2200) * (0.14 + 0.10 * np.clip(t/9.0, 0, 1))
eng_env = np.minimum(1.0, t/0.35) * np.where(t < 9.8, 1.0, np.exp(-(t-9.8)*0.65))
mix_l = (eng_l + rasp) * eng_env
mix_r = (eng_r + rasp) * eng_env

# Finish-line double whoosh at t = 9.58s (Frame 230 exact tie!)
i0, i1 = int(9.25*SR), int(9.95*SR)
u = np.linspace(0, 1, i1-i0, dtype=np.float32)
w_env = np.maximum(0.0, np.sin(np.pi * u)) ** 1.5
whoosh = bp(rng.standard_normal(i1-i0).astype(np.float32), 300, 3200) * w_env * 0.45
mix_l[i0:i1] += whoosh
mix_r[i0:i1] += whoosh

# Massive Stadium Crowd Roar & Cheering erupting from t = 8.6s -> 12.5s!
crowd_env = np.clip((t - 8.2) / 1.4, 0.0, 1.0) * (0.35 + 0.65 * np.clip((t - 9.3)/0.5, 0.0, 1.0)) * np.minimum(1.0, np.maximum(0.0, (DUR - t)/0.8))
crowd_base = bp(rng.standard_normal(N).astype(np.float32), 380, 2800)
crowd_high = bp(rng.standard_normal(N).astype(np.float32), 1100, 4200) * (0.6 + 0.4*np.sin(2*np.pi*3.5*t))
mix_l += (crowd_base * 0.55 + crowd_high * 0.30) * crowd_env * 0.65
mix_r += (crowd_base * 0.50 + crowd_high * 0.35) * crowd_env * 0.65

stereo = np.tanh(np.stack([mix_l, mix_r], axis=1) * 0.92) / 0.95
s_idx = max(0, int(((start_frame - 1) / fps) * SR))
e_idx = min(len(stereo), int((end_frame / fps) * SR))
stereo = stereo[s_idx:e_idx] if e_idx > s_idx else stereo
pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
with wave.open(out_wav, 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())
print('Generated /content/race_audio.wav (12.5s stereo)')
