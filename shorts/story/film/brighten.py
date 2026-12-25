"""해설 목소리 다듬기: 높이 +2반음(밝게), 줄마다 빠르기, 칼칼하지 않게 부드러운 음색.

12/25 채널 주인: '저음이니 밝은 톤으로' → '3번 목소리, 칼칼한 느낌 제거'.
칼칼함의 원인은 고음을 크게 올린 것(3.2kHz +7.5dB)과 rubberband 높이 변환이었다. 배음비(높을수록 맑음): 복제 원본 17.8 → 예전 처리 10.2 → 지금 16.0(주인 녹음 15.6).
지금 방식: 말소리에 맞는 PSOLA(praat)로 높이·빠르기를 바꾸고, 잡음을 조금 덜고, 고음은 4dB까지만 올린다.
    <venv>/bin/python brighten.py <출력 폴더> [줄 번호...]   (빠르기는 script.json의 speed)
"""
import json, subprocess, sys
from pathlib import Path
import parselmouth as pm
from parselmouth.praat import call
S = Path(__file__).parent.parent / "hinton"; SRC = S / "voice"; SEMI = 2.0
TONE = ("afftdn=nr=8:nf=-40:tn=1,aresample=48000,highpass=f=85,bass=g=-4.5:f=200:w=0.7,equalizer=f=1600:t=q:w=0.9:g=4,equalizer=f=2800:t=q:w=0.9:g=4,"
        "deesser=i=0.5:m=0.6:f=0.45,acompressor=threshold=-20dB:ratio=1.7:attack=15:release=180:makeup=1.4,lowpass=f=10500")


def run(out, lines=None):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); L = [l for s in json.loads((S / "script.json").read_text())["scenes"] for l in s["lines"]]
    for i in lines or range(len(L)):
        s = pm.Sound(str(SRC / f"{i:03d}.wav")); m = call(s, "To Manipulation", .01, 70, 400)
        t = call(m, "Extract pitch tier"); call(t, "Multiply frequencies", 0, 1e4, 2 ** (SEMI / 12)); call([t, m], "Replace pitch tier")
        d = call("Create DurationTier", "d", 0, s.duration); call(d, "Add point", 0, 1 / L[i].get("speed", 1)); call([d, m], "Replace duration tier")
        tmp = out / "tmp.wav"; call(m, "Get resynthesis (overlap-add)").save(str(tmp), "WAV")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", TONE, "-ar", "48000", "-ac", "1", out / f"{i:03d}.wav"], check=True); tmp.unlink()


if __name__ == "__main__":
    run(sys.argv[1], [int(x) for x in sys.argv[2:]] or None)
