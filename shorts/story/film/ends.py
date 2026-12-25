"""말끝 찾기: 음성 합성이 말 뒤에 붙인 숨소리·군소리를 자르려고, 받아쓰기로 마지막 낱말의 시작을 찾고 그 뒤 첫 조용한 곳(0.15초 이상)을 말끝으로 적는다.
    <venv>/bin/python ends.py   → out/voice/ends.json {줄: 초}  (build_lines.py가 읽는다), 낱말 시각은 out/voice/words.json"""
import json
from pathlib import Path
import librosa, numpy as np, soundfile as sf
from faster_whisper import WhisperModel
V = Path(__file__).parent / "out" / "voice"; asr = WhisperModel("small", device="cpu", compute_type="int8"); E, WD = {}, {}
for p in sorted(V.glob("[0-9]*.wav")):
    y, sr = sf.read(p, dtype="float32"); w = [x for s in asr.transcribe(librosa.resample(y, orig_sr=sr, target_sr=16000), language="ko", word_timestamps=True)[0] for x in s.words]
    h = sr // 50; e = np.array([np.sqrt(np.mean(y[k:k + h] ** 2)) for k in range(0, len(y) - h, h)]); quiet = e < e.max() * 10 ** (-32 / 20)
    a = int((w[-1].start + .25) * 50); end = len(y) / sr
    for k in range(a, len(quiet) - 7):
        if quiet[k:k + 8].all(): end = k / 50 + .06; break
    E[p.stem] = round(end, 2); WD[p.stem] = [[x.word.strip(), round(x.start, 2), round(x.end, 2)] for x in w]
    print(p.stem, f"{len(y) / sr:.1f} → {end:.2f}  마지막 낱말 {w[-1].word.strip()} {w[-1].start:.2f}~{w[-1].end:.2f}", flush=True)
(V / "ends.json").write_text(json.dumps(E)); (V / "words.json").write_text(json.dumps(WD, ensure_ascii=False))
