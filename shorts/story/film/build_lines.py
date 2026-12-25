"""힌턴 편: 밝게 만든 해설(out/voice) 길이로 줄마다 시작·끝 시각과 입 모양용 소리 크기를 hinton_lines.json에 적는다."""
import json, re, sys
from pathlib import Path
import numpy as np, soundfile as sf
H = Path(__file__).parent; S = H.parent / "hinton"; LEAD = 1.7
GAP = .4            # 같은 그림 안에서 다음 줄까지
CUT = .7 + .9       # 컷이 바뀔 때: 말이 끝난 뒤 그림을 .7초 더 보여 주고, 새 그림이 뜨고 .9초 뒤 말 시작
SCENE = 1.5 + 1.3   # 이야기 단락이 바뀔 때
HOLD = .9           # script.json에서 hold인 핵심 줄 뒤에는 더 머문다(완급)
sc = json.loads((S / "script.json").read_text())["scenes"]; first, T, hold = set(), [], []
for s in sc: first.add(len(T)); T += [l["t"] for l in s["lines"]]; hold += [l.get("hold", 0) for l in s["lines"]]
src = (H / "hinton2.js").read_text(); src = src[src.index("export const SHOTS"):src.index("export const CUES")]
shots = set(range(9)) | {int(x) for x in re.findall(r"\[(\d+), '", src)}
E = H / "out" / "voice" / "ends.json"; END = json.loads(E.read_text()) if E.exists() else {}  # ends.py가 찾은 말끝(뒤에 붙은 숨소리 자르기)
N = int(sys.argv[1]) if len(sys.argv) > 1 else len(T); t, out, talk = LEAD, [], 0
for i, x in enumerate(T[:N]):
    y, sr = sf.read(H / "out" / "voice" / f"{i:03d}.wav", dtype="float32"); on = np.where(np.abs(y) > .02)[0]
    a, b = max(0, on[0] - int(.05 * sr)), min(len(y), on[-1] + int(.16 * sr), int(END.get(f"{i:03d}", 1e6) * sr)); d = (b - a) / sr; talk += d
    if i: t += (SCENE if i in first else CUT if i in shots else GAP) + HOLD * hold[i - 1]
    e = [round(float(np.sqrt(np.mean(y[a + k:a + k + sr // 12] ** 2))), 4) for k in range(0, b - a, sr // 12)]
    out.append({"i": i, "text": x, "scene": int(i in first and i > 0), "t0": round(float(t), 3), "t1": round(float(t + d), 3), "cut": [int(a), int(b)], "env": e}); t += d
(H / "hinton_lines.json").write_text(json.dumps(out, ensure_ascii=False)); print(f"{N}줄, 말 {talk:.0f}초, 전체 {out[-1]['t1'] + 4.2:.0f}초")
