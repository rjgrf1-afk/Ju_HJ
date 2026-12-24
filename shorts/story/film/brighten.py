"""해설 목소리를 밝게 (12/25 채널 주인: '내 목소리가 저음이니 좀더 밝은 톤으로').

librosa 분석: 높이 126Hz, 에너지 80%가 250Hz 아래, 2kHz 이상이 원래 녹음보다 5~6dB 부족 → 높이만이 아니라 먹먹함이 문제.
1) 높이를 반음 단위로 올린다(ffmpeg rubberband, 말투·길이·목소리 특징(포먼트)은 그대로)  2) 저음 웅웅거림을 줄이고 또렷함·공기감을 올린다.
    python brighten.py <출력 폴더> [반음=2.0] [밝기=1.0] [줄 번호...]
"""
import subprocess, sys
from pathlib import Path
TEMPO = .75  # 말 빠르기. 쉬는 시간까지 합치면 전체가 처음의 약 0.7배속 (12/25 채널 주인)
SRC = Path(__file__).parent.parent / "hinton" / "voice"


FASTER = {5: .8, 11: .8, 14: .8}  # 많이 늘리면 뭉개지는 줄만 조금 덜 느리게


def chain(semi, k, tempo=TEMPO):
    return (f"aresample=48000,rubberband=tempo={tempo}:pitch={2 ** (semi / 12):.5f}:formant=preserved:pitchq=quality:transients=smooth,highpass=f=95,"
            f"bass=g={-6.5 * k:.1f}:f=210:w=0.7,equalizer=f=330:t=q:w=1.1:g={-2.5 * k:.1f},equalizer=f=1700:t=q:w=0.9:g={3.0 * k:.1f},"
            f"equalizer=f=3200:t=q:w=0.9:g={7.5 * k:.1f},treble=g={3.5 * k:.1f}:f=5200:w=0.6,deesser=i=0.35:m=0.5:f=0.5,"
            "acompressor=threshold=-24dB:ratio=2.6:attack=6:release=90:makeup=2")


def run(out, semi=2.0, k=1.0, lines=range(49)):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for i in lines:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", SRC / f"{i:03d}.wav", "-af", chain(semi, k, FASTER.get(i, TEMPO)), "-ar", "48000", "-ac", "1", out / f"{i:03d}.wav"], check=True)


if __name__ == "__main__":
    a = sys.argv; run(a[1], float(a[2]) if len(a) > 2 else 2.0, float(a[3]) if len(a) > 3 else 1.0, [int(x) for x in a[4:]] or range(49))
