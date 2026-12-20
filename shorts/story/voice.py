"""대본 줄마다 해설 음성을 만든다(채널 주인 목소리 복제, Chatterbox Multilingual · MIT).

별도 가상환경에서 실행한다(torch·chatterbox-tts·faster-whisper, setuptools<81):
    <venv>/bin/python shorts/story/voice.py shorts/story/hinton --ref <참조 wav>
- 줄마다 voice/NNN.wav 를 만들고, 받아쓰기로 대조해 닮음 점수가 낮으면 최대 3번 다시 만든다.
- 이미 만든 줄(같은 글자)은 건너뛴다. 결과 요약은 voice/check.json.
"""
import argparse
import difflib
import hashlib
import json
import re
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
import torch

sys.path.insert(0, str(Path(__file__).parent))
from speak import spoken  # noqa: E402


def norm(s):
    return re.sub(r"[^가-힣]", "", spoken(s))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--ref", required=True)
    ap.add_argument("--only", type=int, nargs="*")
    a = ap.parse_args()
    folder = Path(a.folder)
    script = json.loads((folder / "script.json").read_text())
    vdir = folder / "voice"
    vdir.mkdir(exist_ok=True)
    lines = [l["t"] for s in script["scenes"] for l in s["lines"]]

    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    from faster_whisper import WhisperModel
    tts = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    asr = WhisperModel("small", device="cpu", compute_type="int8")
    check_path = vdir / "check.json"
    check = json.loads(check_path.read_text()) if check_path.exists() else {}

    for i, text in enumerate(lines):
        if a.only and i not in a.only:
            continue
        key = hashlib.md5(spoken(text).encode()).hexdigest()[:10]
        out = vdir / f"{i:03d}.wav"
        if out.exists() and check.get(str(i), {}).get("key") == key and not a.only:
            continue
        best = None
        for attempt in range(3):
            torch.manual_seed(1000 + attempt * 7 + i)
            wav = tts.generate(spoken(text), language_id="ko", audio_prompt_path=a.ref).squeeze(0).numpy()
            a16 = librosa.resample(wav.astype("float32"), orig_sr=tts.sr, target_sr=16000)
            segs, _ = asr.transcribe(a16, language="ko")
            heard = " ".join(s.text for s in segs)
            score = difflib.SequenceMatcher(None, norm(text), norm(heard)).ratio()
            if best is None or score > best[0]:
                best = (score, wav, heard)
            if score >= 0.9:
                break
        sf.write(out, best[1], tts.sr)
        check[str(i)] = {"key": key, "score": round(best[0], 3), "text": text, "heard": best[2]}
        check_path.write_text(json.dumps(check, ensure_ascii=False, indent=1))
        print(f"{i:03d} {best[0]:.2f} {len(best[1]) / tts.sr:.1f}s", flush=True)


if __name__ == "__main__":
    main()
