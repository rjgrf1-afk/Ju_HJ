"""힌턴 편: 밝게·느리게 만든 해설(out/voice) 길이로 줄마다 시작·끝 시각과 입 모양용 소리 크기를 hinton_lines.json에 적는다."""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
H = Path(__file__).parent; S = H.parent / "hinton"; GAP, SCENE, LEAD = 1.05, 1.0, 1.7
sc = json.loads((S / "script.json").read_text())["scenes"]; first, T = set(), []
for s in sc: first.add(len(T)); T += [l["t"] for l in s["lines"]]
N = int(sys.argv[1]) if len(sys.argv) > 1 else len(T); t, out, talk = LEAD, [], 0
for i, x in enumerate(T[:N]):
    y, sr = sf.read(H / "out" / "voice" / f"{i:03d}.wav", dtype="float32"); on = np.where(np.abs(y) > .02)[0]
    a, b = max(0, on[0] - int(.05 * sr)), min(len(y), on[-1] + int(.16 * sr)); d = (b - a) / sr; talk += d
    if i and i in first: t += SCENE
    e = [round(float(np.sqrt(np.mean(y[a + k:a + k + sr // 12] ** 2))), 4) for k in range(0, b - a, sr // 12)]
    out.append({"i": i, "text": x, "scene": int(i in first and i > 0), "t0": round(float(t), 3), "t1": round(float(t + d), 3), "cut": [int(a), int(b)], "env": e}); t += d + GAP
(H / "hinton_lines.json").write_text(json.dumps(out, ensure_ascii=False)); print(f"{N}줄, 말 {talk:.0f}초, 전체 {out[-1]['t1'] + 4.2:.0f}초")
