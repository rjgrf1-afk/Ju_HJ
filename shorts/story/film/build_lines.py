"""힌턴 편 앞부분: 줄마다 시작·끝 시각(목소리 길이 기준)과 글자별 소리 크기(입 모양용)를 hinton_lines.json에 적는다."""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
H = Path(__file__).parent; S = H.parent / "hinton"; N = int(sys.argv[1]) if len(sys.argv) > 1 else 9
T = [l["t"] for s in json.loads((S / "script.json").read_text())["scenes"] for l in s["lines"]][:N]
starts_scene = {5}; t, out = 1.0, []
for i, x in enumerate(T):
    y, sr = sf.read(S / "voice" / f"{i:03d}.wav", dtype="float32"); on = np.where(np.abs(y) > .02)[0]
    a, b = max(0, on[0] - int(.04 * sr)), min(len(y), on[-1] + int(.12 * sr)); d = (b - a) / sr
    if i in starts_scene: t += 0.7
    e = [round(float(np.sqrt(np.mean(y[a + k:a + k + sr // 12] ** 2))), 4) for k in range(0, b - a, sr // 12)]
    out.append({"i": i, "text": x, "t0": round(t, 3), "t1": round(t + d, 3), "cut": [int(a), int(b)], "env": e}); t += d + .45
(H / "hinton_lines.json").write_text(json.dumps(out, ensure_ascii=False)); print([(l["i"], l["t0"], l["t1"]) for l in out])
