"""해설 + 직접 만든 50년대풍 재즈(비브라폰·콘트라베이스·브러시) + 효과음 → out/mix.wav. 음원 파일은 쓰지 않는다."""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
H = Path(__file__).parent; SR = 48000; R = np.random.default_rng(5)
E = json.loads((H / "events.json").read_text()); DUR = E["dur"]; EV = E["ev"]; L = json.loads((H / "hinton_lines.json").read_text()); N = int(DUR * SR)
fl = lambda x, f, k: sosfilt(butter(2, f, k, fs=SR, output="sos"), x)
T = lambda d: np.arange(int(d * SR)) / SR
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
mus, fx = np.zeros((N + SR * 4, 2)), np.zeros((N + SR * 4, 2))
def add(b, x, t, g=1., pan=0.):
    i = int(t * SR)
    if 0 <= i < len(b): n = min(len(x), len(b) - i); b[i:i + n, 0] += x[:n] * g * np.sqrt((1 - pan) / 2); b[i:i + n, 1] += x[:n] * g * np.sqrt((1 + pan) / 2)
def vibe(m, d=1.8, v=1.): t = T(d); f = hz(m); return v * (np.sin(2*np.pi*f*t) + .28*np.sin(2*np.pi*f*4*t)*np.exp(-t*9) + .1*np.sin(2*np.pi*f*10*t)*np.exp(-t*30)) * np.exp(-t*2.1) * (1 + .22*np.sin(2*np.pi*5.2*t)) * np.minimum(1, t/.003)
def bass(m, d=.5): t = T(d); f = hz(m); return fl(sum(a*np.sin(2*np.pi*f*k*t)*np.exp(-t*(3.2+k*2.2)) for k, a in ((1, 1), (2, .55), (3, .3), (4, .16))), 1400, "low") * np.minimum(1, t/.006) * np.minimum(1, (d-t)/.04)
def brush(d, v): t = T(d); return fl(R.standard_normal(len(t)), [2600, 9000], "band") * np.sin(np.pi*np.minimum(1, t/d))**.7 * v
def tap(v): t = T(.09); return fl(R.standard_normal(len(t)), 1700, "high") * np.exp(-t*60) * v
# 화음: (근음, 비브라폰 음들) 두 마디씩. 밤 장면은 느리고 넓게
A = [(43, [58, 62, 65, 69]), (48, [58, 62, 64, 69]), (41, [57, 60, 64, 67]), (46, [57, 62, 65, 69]), (40, [55, 58, 62, 67]), (45, [55, 61, 64, 67]), (38, [57, 60, 65, 69]), (43, [57, 60, 64, 65])]
BPM = 116; b = 60 / BPM; night = L[8]["t0"] - .3; t, bar = .35, 0
while t < night - .2:
    root, ch = A[bar % len(A)]; nxt = A[(bar + 1) % len(A)][0]; walk = [root, root + (4 if bar % 2 else 3), root + 7, nxt + (1 if nxt < root else -1)]
    for k in range(4): add(mus, bass(walk[k], b * .95), t + k * b + R.normal(0, .004), .5)
    for k, x in ((0, 1), (1.66, .7), (3, .55)) if bar % 2 == 0 else ((.66, .8), (2, .7)):
        for j, m in enumerate(ch): add(mus, vibe(m + (12 if j == 0 else 0), 1.6), t + k * b + j * .008, .085 * x, -.35 + j * .22)
    if bar % 4 == 3: [add(mus, vibe(ch[j % 4] + 12, 1.2), t + (2 + j * .33) * b, .1, .3) for j in range(5)]
    for k in range(4):
        add(mus, brush(b * .8, .05), t + k * b, 1, .25); add(mus, tap(.09 if k % 2 else .04), t + k * b, 1, .3); add(mus, tap(.05), t + (k + .66) * b, 1, .3) if k % 2 else None
    t += 4 * b; bar += 1
for k, m in enumerate([50, 57, 62, 66, 69, 73, 76, 78, 81, 85, 86, 90]): add(mus, vibe(m, 4.5), night + .1 + k * .34, .13, np.sin(k) * .6)
for k, (r0, ch) in enumerate([(38, [66, 69, 73]), (43, [66, 71, 74]), (38, [69, 73, 78])]): add(mus, bass(r0, 1.9), night + k * 2.05, .45); [add(mus, vibe(m, 3.5), night + k * 2.05 + j * .02, .1, j * .3 - .3) for j, m in enumerate(ch)]
# 효과음
def swish(d=.42): t = T(d); x = R.standard_normal(len(t)); return (fl(x, [500, 1800], "band") * (1 - t/d) + fl(x, [1800, 7000], "band") * t/d) * np.sin(np.pi*t/d)**1.5
def popx(): t = T(.12); return np.sin(2*np.pi*(260*t + 1900*t*t)) * np.exp(-t*28)
def stamp(): t = T(.4); return np.sin(2*np.pi*(95*t - 60*t*t)) * np.exp(-t*13) + .5*fl(R.standard_normal(len(t)), 900, "low") * np.exp(-t*40)
def ding(): return sum(vibe(m, 2.2) for m in (81, 88, 93)) * .5
def click(): t = T(.05); return fl(R.standard_normal(len(t)), [1200, 5000], "band") * np.exp(-t*120) + .6*np.sin(2*np.pi*330*t)*np.exp(-t*90)
for e in EV:
    k = e["type"]; x, g = {"iris": (swish(), .32), "side": (swish(), .32), "up": (swish(.36), .32), "pop": (popx(), .22), "stamp": (stamp(), .55), "thump": (stamp(), .45), "ding": (ding(), .16), "click": (click(), .6)}[k]
    add(fx, x, e["t"], g, R.uniform(-.25, .25))
# 해설
vo = np.zeros(N + SR * 4)
for l in L:
    y, sr = sf.read(H.parent / "hinton" / "voice" / f"{l['i']:03d}.wav", dtype="float64"); y = resample_poly(y[l["cut"][0]:l["cut"][1]], SR // 1000, sr // 1000)
    y = fl(y, 75, "high"); n = int(.02 * SR); y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n); y *= .12 / np.sqrt(np.mean(y[np.abs(y) > .01] ** 2)); i = int(l["t0"] * SR); vo[i:i + len(y)] += y
env = np.abs(vo); a = np.exp(-1 / (.005 * SR)); q = fl(env, 12, "low").clip(1e-4); vo *= np.where(q > .1, (q / .1) ** -.4, 1)
on = np.zeros(len(vo)); [on.__setitem__(slice(max(0, int((l["t0"] - .15) * SR)), int((l["t1"] + .2) * SR)), 1) for l in L]; on = sosfilt(butter(1, 3, "low", fs=SR, output="sos"), on).clip(0, 1)
rms = lambda x: np.sqrt(np.mean(x ** 2)); mus *= .055 / rms(mus[:N]); mus *= (1 - .45 * on)[:, None]
m = vo[:, None] * .95 + mus + fx * .8; m = m[:N]; f = int(1.2 * SR); m[-f:] *= np.linspace(1, 0, f)[:, None]
m = np.tanh(m * 1.15) / 1.15; (H / "out").mkdir(exist_ok=True); sf.write(H / "out" / "mix.wav", m, SR); print("길이", round(DUR, 1), "최대", round(float(np.abs(m).max()), 2))
