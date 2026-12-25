"""해설 전체 녹음(채널 주인 목소리 복제, 억양 크게: exaggeration 1.2 · cfg .45 · temp .75 — 12/25 채널 주인이 견본 3번으로 고름).
줄마다 씨앗을 바꿔 최대 tries번 만들고, 받아쓰기 점수와 맑기(배음비)가 가장 좋은 것을 남긴다. 이미 만든 줄은 건너뛴다.
    <venv>/bin/python shorts/story/record.py shorts/story/hinton --ref <참조 wav> [--lines ..] [--tries 4]
"""
import argparse, difflib, json, re, sys
from pathlib import Path
import librosa, numpy as np, parselmouth as pm, soundfile as sf, torch
from parselmouth.praat import call
sys.path.insert(0, str(Path(__file__).parent))
from speak import spoken
ap = argparse.ArgumentParser(); ap.add_argument("folder"); ap.add_argument("--ref", required=True); ap.add_argument("--lines", type=int, nargs="*"); ap.add_argument("--tries", type=int, default=4); a = ap.parse_args()
F = Path(a.folder); T = [l["t"] for s in json.loads((F / "script.json").read_text())["scenes"] for l in s["lines"]]
V = F / "voice"; V.mkdir(exist_ok=True); C = V / "check.json"; chk = json.loads(C.read_text()) if C.exists() else {}
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
from faster_whisper import WhisperModel
tts = ChatterboxMultilingualTTS.from_pretrained(device="cpu"); asr = WhisperModel("small", device="cpu", compute_type="int8")
n = lambda s: re.sub(r"[^가-힣]", "", spoken(s))
for i in a.lines or range(len(T)):
    if not a.lines and chk.get(str(i), {}).get("text") == T[i]: continue
    best = None
    for k in range(a.tries):
        torch.manual_seed(900 + k * 37 + i)
        y = tts.generate(spoken(T[i]), language_id="ko", audio_prompt_path=a.ref, exaggeration=1.2, cfg_weight=.45, temperature=.75).squeeze(0).numpy()
        h = " ".join(s.text for s in asr.transcribe(librosa.resample(y, orig_sr=tts.sr, target_sr=16000), language="ko")[0]); sc = difflib.SequenceMatcher(None, n(T[i]), n(h)).ratio()
        if len(y) / tts.sr > len(n(T[i])) * .3 + 2: sc -= .2  # 끝에 엉뚱한 소리가 붙은 것
        hn = call(call(pm.Sound(y.astype(float), tts.sr), "To Harmonicity (cc)", .01, 75, .1, 1.0), "Get mean", 0, 0); v = sc + min(hn, 18) * .006
        if best is None or v > best[0]: best = (v, sc, hn, y, h)
        if best[1] >= .95 and best[2] >= 15: break
    sf.write(V / f"{i:03d}.wav", best[3], tts.sr); chk[str(i)] = dict(text=T[i], score=round(best[1], 3), hnr=round(best[2], 1), heard=best[4]); C.write_text(json.dumps(chk, ensure_ascii=False, indent=1))
    print("줄", i, round(best[1], 2), round(best[2], 1), best[4], flush=True)
print("끝", flush=True)
