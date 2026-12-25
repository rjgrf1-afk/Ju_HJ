"""해설(밝게 한 것) + 직접 만든 50년대풍 재즈 + 효과음 → out/mix.wav, out/music.wav. 음원 파일은 쓰지 않는다.
12/25 채널 주인 지시로 librosa 분석에 맞춰 고침: ① 장면 전환이 정확히 박자에 오게 구간마다 빠르기를 조금씩 맞춤(약 98) ② 밝은 장조 ③ 목소리 음역(200Hz~3kHz)은 비우고 위·아래로 연주
④ 말이 없는 틈에만 높은 가락 ⑤ 방 울림 ⑥ 이야기 흐름에 따라 분위기 다섯 가지(밝게·잔잔·외롭게·신나게·긴장). 해설은 brighten.py 결과(out/voice)를 쓴다."""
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
# 화음(바장조, 밝게): (근음, 가운데 화음, 높은 가락용 음)
A = [(41, [69, 72, 76, 79], [84, 81, 88, 86]), (38, [69, 72, 77, 81], [86, 84, 81, 89]), (43, [70, 74, 77, 81], [89, 86, 82, 91]), (36, [70, 74, 76, 81], [88, 91, 86, 84]),
     (45, [67, 72, 76, 79], [88, 84, 91, 86]), (38, [66, 72, 76, 81], [90, 88, 84, 93]), (43, [70, 74, 77, 82], [86, 89, 94, 91]), (36, [70, 74, 76, 79], [88, 84, 91, 93])]
B = [(38, [65, 69, 72, 76], [81, 77, 84, 76]), (43, [65, 70, 74, 77], [82, 79, 74, 77]), (46, [65, 69, 74, 77], [81, 86, 77, 82]), (45, [67, 70, 73, 76], [82, 79, 85, 76])]  # 외롭게(라단조 느낌의 네 마디)
C = [(41, [69, 72, 76], [77, 81, 84, 88]), (46, [70, 74, 77], [82, 86, 89, 86]), (43, [70, 74, 77], [79, 82, 86, 89]), (48, [70, 74, 76], [84, 88, 91, 88])]  # 잔잔
D4 = [(38, [62, 65, 69], []), (38, [62, 65, 70], []), (39, [63, 67, 70], []), (37, [61, 64, 70], [])]  # 긴장
MOOD = [(0, "jazz"), (8, "soft"), (11, "jazz"), (13, "soft"), (15, "jazz"), (17, "blue"), (20, "jazz"), (28, "big"), (32, "jazz"), (38, "blue"), (40, "tense"), (42, "big"), (44, "soft"), (45, "big"), (46, "blue"), (47, "jazz")]
CUT = [e["t"] + .26 for e in EV if e["type"] in ("iris", "side", "up")]; CL = [e["line"] for e in EV if e["type"] in ("iris", "side", "up")]; END = DUR - 2.6; b0 = 60 / 98
quiet = lambda t, d=0.: all(not (l["t0"] - .12 < t + d and t < l["t1"] + .05) for l in L)
def flute(m, d, v=1.): t = T(d); f = hz(m) * (1 + .004*np.sin(2*np.pi*5.4*t)*np.minimum(1, t/.25)); p = 2*np.pi*np.cumsum(f)/SR; return v * (np.sin(p) + .22*np.sin(2*p) + .06*np.sin(3*p) + .025*fl(R.standard_normal(len(t)), [2500, 7000], "band")) * np.minimum(1, t/.045) * np.minimum(1, (d-t)/.09).clip(0, 1)
def bell(m, d=1.6): t = T(d); f = hz(m); return (np.sin(2*np.pi*f*t) + .35*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*7)) * np.exp(-t*3.6) * np.minimum(1, t/.002)
def horn(m, d): t = T(d); f = hz(m); return fl(sum(np.sin(2*np.pi*f*k*t + k) / k for k in range(1, 7)), 2600, "low") * np.minimum(1, t/.03) * np.minimum(1, (d-t)/.08).clip(0, 1) * np.exp(-t*1.6)
rd = lambda v: tap(v) + .5 * v * sum(np.sin(2*np.pi*f*T(.09)) for f in (5200, 6870, 8130)) * np.exp(-T(.09)*22)
def kick(): t = T(.22); return np.sin(2*np.pi*(52*t + 9*(1-np.exp(-t*30)))) * np.exp(-t*16)
mood = lambda ln: [m for q, m in MOOD if q <= ln][-1]
# 박자: 전환과 전환 사이를 박자 수로 정확히 나눈다
pts = [.4] + CUT + [END]; lines = [0] + CL; bars, beats = [], []
for p, q, ln in zip(pts, pts[1:], lines):
    n = max(2, round((q - p) / b0)); d = (q - p) / n; beats += [(p + k * d, d, mood(ln)) for k in range(n)]
i = 0
while i < len(beats): j = i + 1; [j := j + 1 for _ in range(3) if j < len(beats) and beats[j][2] == beats[i][2]]; bars.append(beats[i:j]); i = j
sp = [60 / d for _, d, _ in beats]; print(f"빠르기 {min(sp):.0f}~{max(sp):.0f}, 박자 {len(beats)}, 마디 {len(bars)}")
num, prev = 0, None
for bi, bar in enumerate(bars):
    md = bar[0][2]; num = 0 if md != prev else num + 1; prev = md; P = {"jazz": A, "big": A, "blue": B, "soft": C, "tense": D4}[md]; root, ch, hi = P[num % len(P)]; nxt = P[(num + 1) % len(P)][0]; b = bar[0][1]; at = lambda k: bar[int(k)][0] + (k - int(k)) * bar[int(k)][1]; n = len(bar)
    if md in ("jazz", "big"):
        walk = [root, root + (3 if num % 8 in (1, 2, 4, 6) else 4), root + 7, nxt + (1 if nxt < root else -1)]
        for k in range(n): add(mus, bass(walk[k], b * .92), at(k) + R.normal(0, .003), .46, -.05)
        for k, x in ((0, 1), (1.66, .65), (2.66, .8)) if num % 2 == 0 else ((.66, .85), (2, .6), (3.66, .7)):
            if k < n: [add(mus, vibe(m, 1.2), at(k) + j * .006, .05 * x, -.45 + j * .3) for j, m in enumerate(ch)]
        for k in range(n):
            add(mus, brush(b * .85, .045), at(k), 1, .3); add(mus, rd(.055 if k % 2 else .032), at(k), 1, .4)
            if k % 2: add(mus, rd(.036), at(k + .66), 1, .4); add(mus, tap(.09), at(k), 1, -.2)
            if md == "big": add(mus, kick(), at(k), .22); k % 2 and add(mus, brush(.12, .2), at(k), 1, -.1)
        if md == "big" and num % 2 == 0: [add(mus, horn(m, b * .8), at(k), .027, j * .25 - .35) for k in (0, 1.66) if k < n for j, m in enumerate(ch)]
        for k, m in zip((0, .66, 1, 1.66, 2, 2.66, 3, 3.66), [hi[i] for i in (0, 1, 2, 1, 3, 2, 1, 0)]):
            if k < n and quiet(at(k), .2): add(mus, flute(m, b * (.62 if k % 1 == 0 else .36)), at(k), .09, .15)
    elif md in ("soft", "blue"):
        add(mus, bass(root, min(2.4, b * n)), at(0), .42)
        [add(mus, vibe(m, 2.6), at(0) + j * .02, .05, -.4 + j * .3) for j, m in enumerate(ch)]
        if md == "soft": [add(mus, bell(m, 2.2), at(k), .034, np.sin(k * 2) * .6) for k, m in zip((0, .5, 1, 1.5, 2, 2.5, 3, 3.5), hi + hi[::-1]) if k < n]
        else:
            for k in range(n): add(mus, brush(b * .8, .035), at(k), 1, .3)
            if n > 2: add(mus, bass(root + 7, b * 1.5), at(2), .3)
            [add(mus, flute(m, b * .95), at(k), .07, .2) for k, m in enumerate(hi) if k < n and quiet(at(k), .3)]
    else:
        for k in range(n):
            for h in (0, .5): add(mus, bass(root, b * .4), at(k + h), .34 if h == 0 else .2)
            add(mus, tap(.05), at(k + .5), 1, .4)
        [add(mus, horn(m, b * n), at(0), .03, j * .3 - .3) for j, m in enumerate(ch)]; add(mus, bell(ch[-1] + 24, 2.4), at(0), .02, .5)
for j, m in enumerate((53, 69, 72, 76, 79, 84)): add(mus, vibe(m, 3.2), END + j * .05, .09, j * .2 - .5)  # 마침 화음
add(mus, bass(41, 2.2), END, .5); [add(mus, bell(m, 2.5), END + .5 + j * .12, .06, j * .3 - .45) for j, m in enumerate((89, 93, 96, 101))]
# 방 울림
ir = R.standard_normal((int(1.1 * SR), 2)) * np.exp(-np.arange(int(1.1 * SR)) / SR * 5.5)[:, None]; ir = np.stack([fl(ir[:, c], [350, 6500], "band") for c in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0))
from scipy.signal import fftconvolve
rev = np.stack([fftconvolve(mus[:, c], ir[:, c])[:len(mus)] for c in (0, 1)], 1); mus = mus + .28 * rev
# 효과음
def swish(d=.7): t = T(d); x = R.standard_normal(len(t)); return (fl(x, [500, 1800], "band") * (1 - t/d) + fl(x, [1800, 7000], "band") * t/d) * np.sin(np.pi*t/d)**1.5
def popx(): t = T(.12); return np.sin(2*np.pi*(260*t + 1900*t*t)) * np.exp(-t*28)
def stamp(): t = T(.4); return np.sin(2*np.pi*(95*t - 60*t*t)) * np.exp(-t*13) + .5*fl(R.standard_normal(len(t)), 900, "low") * np.exp(-t*40)
def ding(): return sum(vibe(m, 2.2) for m in (81, 88, 93)) * .5
def click(): t = T(.05); return fl(R.standard_normal(len(t)), [1200, 5000], "band") * np.exp(-t*120) + .6*np.sin(2*np.pi*330*t)*np.exp(-t*90)
for e in EV:
    k = e["type"]; x, g = {"iris": (swish(), .32), "side": (swish(), .32), "up": (swish(.6), .32), "pop": (popx(), .22), "stamp": (stamp(), .55), "thump": (stamp(), .45), "ding": (ding(), .16), "click": (click(), .6)}[k]
    add(fx, x, e["t"], g, R.uniform(-.25, .25))
# 해설
vo = np.zeros(N + SR * 4)
for l in L:
    y, sr = sf.read(H / "out" / "voice" / f"{l['i']:03d}.wav", dtype="float64"); c = l["cut"]; pre = min(c[0], int(.1 * SR)); y = y[c[0] - pre:c[1]]  # 첫소리(ㄴ·ㅁ)가 잘리지 않게 앞을 조금 더
    n = int(.02 * SR); y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n); y *= .12 / np.sqrt(np.mean(y[np.abs(y) > .01] ** 2)); i = int(l["t0"] * SR) - pre; vo[i:i + len(y)] += y
vr = fftconvolve(vo, ir[:, 0] * np.exp(-np.arange(len(ir)) / SR * 9))[:len(vo)]; vo = vo + .025 * vr
on = np.zeros(len(vo)); [on.__setitem__(slice(max(0, int((l["t0"] - .12) * SR)), int((l["t1"] + .1) * SR)), 1) for l in L]; on = sosfilt(butter(1, 1.2, "low", fs=SR, output="sos"), on).clip(0, 1)
rms = lambda x: np.sqrt(np.mean(x ** 2)); mus *= .06 / rms(mus[:N])
mid = np.stack([fl(mus[:, c], [350, 3200], "band") for c in (0, 1)], 1); low = np.stack([fl(mus[:, c], 230, "low") for c in (0, 1)], 1); mus = mus - (.6 * on)[:, None] * mid - (.4 * on)[:, None] * low; mus *= (.76 - .46 * on)[:, None]  # 말할 때 목소리 음역만 더 비움
m = vo[:, None] * .95 + mus + fx * .75; m = m[:N]; f = int(.6 * SR); m[-f:] *= np.linspace(1, 0, f)[:, None]
m = np.tanh(m * 1.1) / 1.1; sf.write(H / "out" / "mix.wav", m, SR); sf.write(H / "out" / "music.wav", mus[:N], SR); sf.write(H / "out" / "voice_only.wav", vo[:N], SR); print("길이", round(DUR, 1), "최대", round(float(np.abs(m).max()), 2))
