"""발음이 불분명한 줄만 다른 씨앗으로 다시 만들어, 받아쓰기 점수가 더 높을 때만 바꾼다.
    <venv>/bin/python shorts/story/revoice.py shorts/story/hinton --ref <참조 wav> --lines 42 29 ... [--tries 5]
"""
import argparse, difflib, json, re, sys
from pathlib import Path
import librosa, soundfile as sf, torch
sys.path.insert(0, str(Path(__file__).parent))
from speak import spoken
ap = argparse.ArgumentParser(); ap.add_argument("folder"); ap.add_argument("--ref", required=True); ap.add_argument("--lines", type=int, nargs="+"); ap.add_argument("--tries", type=int, default=5); a = ap.parse_args()
F = Path(a.folder); T = [l["t"] for s in json.loads((F / "script.json").read_text())["scenes"] for l in s["lines"]]
C = F / "voice" / "check.json"; chk = json.loads(C.read_text())
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
from faster_whisper import WhisperModel
tts = ChatterboxMultilingualTTS.from_pretrained(device="cpu"); asr = WhisperModel("small", device="cpu", compute_type="int8")
n = lambda s: re.sub(r"[^가-힣]", "", spoken(s))
for i in a.lines:
    best = chk[str(i)]["score"]; w = n(T[i])
    for k in range(a.tries):
        if best >= .985: break
        torch.manual_seed(5000 + k * 101 + i)
        y = tts.generate(spoken(T[i]), language_id="ko", audio_prompt_path=a.ref, temperature=.7 if k % 2 else .8, cfg_weight=.5).squeeze(0).numpy()
        h = " ".join(s.text for s in asr.transcribe(librosa.resample(y.astype("float32"), orig_sr=tts.sr, target_sr=16000), language="ko")[0])
        sc = difflib.SequenceMatcher(None, w, n(h)).ratio()
        if sc > best and len(y) / tts.sr < len(w) * .26 + 1.5:
            best = sc; sf.write(F / "voice" / f"{i:03d}.wav", y, tts.sr); chk[str(i)].update(score=round(sc, 3), heard=h); C.write_text(json.dumps(chk, ensure_ascii=False, indent=1))
    print(i, round(best, 3), chk[str(i)]["heard"], flush=True)
print("끝", flush=True)
