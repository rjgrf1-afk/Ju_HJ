"""낮 12시 'O/X 상식 퀴즈' 쇼츠 (12/17 채널 주인 제안: 잘못 알고 있는 과학·일반 상식을 O/X로).

틀(Claude 판단, 12/17):
- 한 편 3문제 · 약 23초 (문제마다 5초 생각 + 2.5초 정답·한 줄 설명, 끝 2초 '몇 개 맞혔어요?').
  저녁 3단계처럼 '몇 개 맞혔나'가 댓글을 부르고(research/2026-11-27·12-13.md), 한 문제보다 끝까지 볼 이유가 생긴다.
- 한 편에 O와 X를 반드시 섞는다(전부 X면 찍어도 맞힘).
- 정답이 확실한 것만: 교과서·사전 수준에서 논란이 없는 사실. 건강·의학 주장은 넣지 않는다(11/27 연구).
- 같은 문제는 60일 안에 다시 내지 않는다.

결과: shorts/output_one/<날짜>/ (format "ox")
"""
import json
import random
import subprocess
import wave
from datetime import datetime

import numpy as np
from PIL import ImageDraw

import make_short as S
import make_one as O

# (문장 줄들, 정답 O=True, 한 줄 설명, 제목용 짧은 문장)
OX = [
    ("금붕어의 기억력은\n3초밖에 안 된다", False, "금붕어는 몇 달 전 일도 기억해요", "금붕어 기억력은 3초다"),
    ("번개는 같은 곳에\n두 번 치지 않는다", False, "높은 건물은 1년에 여러 번 맞아요", "번개는 같은 곳에 두 번 안 친다"),
    ("만리장성은 우주에서\n맨눈으로 보인다", False, "폭이 좁아 맨눈으로는 안 보여요", "만리장성은 우주에서 보인다"),
    ("박쥐는 앞을\n전혀 못 본다", False, "박쥐도 눈으로 볼 수 있어요", "박쥐는 앞을 못 본다"),
    ("식물학으로 보면\n토마토는 열매다", True, "꽃이 진 자리에 씨를 품고 자란 열매예요", "토마토는 열매다"),
    ("바나나는\n나무가 아닌 풀에서\n자란다", True, "줄기처럼 보이는 건 잎이 겹친 거예요", "바나나는 풀에서 자란다"),
    ("혀는 부위마다\n느끼는 맛이 다르다", False, "혀 전체에서 모든 맛을 느껴요", "혀는 부위마다 맛이 다르다"),
    ("소는 빨간색을 보면\n흥분한다", False, "색이 아니라 움직임에 반응해요", "소는 빨간색에 흥분한다"),
    ("낙타 혹에는\n물이 들어 있다", False, "혹에는 지방이 들어 있어요", "낙타 혹에는 물이 있다"),
    ("고래는\n물고기다", False, "새끼에게 젖을 먹이는 포유류예요", "고래는 물고기다"),
    ("거미는\n곤충이다", False, "다리 8개인 거미류예요 (곤충은 6개)", "거미는 곤충이다"),
    ("높은 산에서는\n물이 100도보다\n낮은 온도에서 끓는다", True, "공기 압력이 낮아서 더 빨리 끓어요", "높은 산에선 물이 100도 전에 끓는다"),
    ("북극성은 밤하늘에서\n가장 밝은 별이다", False, "가장 밝은 별은 시리우스예요", "북극성이 가장 밝은 별이다"),
    ("펭귄은\n북극에 산다", False, "펭귄은 남반구에 살아요", "펭귄은 북극에 산다"),
    ("아기는 어른보다\n뼈 개수가 많다", True, "자라면서 뼈가 붙어 206개가 돼요", "아기는 어른보다 뼈가 많다"),
    ("달은 스스로\n빛을 낸다", False, "햇빛을 반사해서 빛나요", "달은 스스로 빛난다"),
    ("소리는 공기보다\n물속에서\n더 빨리 퍼진다", True, "물속에서 약 4배 빨라요", "소리는 물속에서 더 빠르다"),
    ("금성은 수성보다\n뜨겁다", True, "두꺼운 대기 때문에 가장 뜨거운 행성이에요", "금성은 수성보다 뜨겁다"),
    ("지구에서 가장 가까운\n별은 태양이다", True, "태양도 스스로 빛나는 별이에요", "가장 가까운 별은 태양이다"),
    ("오리 울음소리는\n메아리가\n생기지 않는다", False, "오리 소리도 메아리가 생겨요", "오리 소리는 메아리가 없다"),
    ("껌을 삼키면 7년 동안\n배 속에 남는다", False, "며칠 안에 몸 밖으로 나와요", "삼킨 껌은 7년 동안 남는다"),
    ("땅콩은\n콩과 식물이다", True, "콩처럼 꼬투리 속에 열매가 열려요", "땅콩은 콩과 식물이다"),
    ("문어는\n심장이 3개다", True, "온몸용 1개, 아가미용 2개예요", "문어는 심장이 3개다"),
    ("기린의 목뼈 개수는\n사람과 같다", True, "둘 다 목뼈가 7개예요", "기린 목뼈는 사람과 같다"),
    ("모든 사막은\n덥다", False, "남극도 비가 아주 적은 사막이에요", "모든 사막은 덥다"),
    ("햇빛이 지구까지\n오는 데 약 8분\n걸린다", True, "약 8분 20초 걸려요", "햇빛은 8분 걸려 온다"),
    ("코끼리는\n점프를 못 한다", True, "네 발을 동시에 땅에서 떼지 못해요", "코끼리는 점프를 못 한다"),
    ("지구는 완전한\n공 모양이다", False, "적도 쪽이 조금 더 불룩해요", "지구는 완전한 공 모양이다"),
    ("돌고래는\n포유류다", True, "폐로 숨 쉬고 새끼에게 젖을 먹여요", "돌고래는 포유류다"),
    ("개미는 자기\n몸무게보다 무거운\n것을 들 수 있다", True, "몸무게의 수십 배까지 들어요", "개미는 몸무게보다 무거운 걸 든다"),
    ("해파리는\n물고기다", False, "뼈도 뇌도 없는 자포동물이에요", "해파리는 물고기다"),
]
assert len({o[0] for o in OX}) == len(OX)

THINK, REVEAL, OUTRO = 5.0, 2.5, 2.0
NQ = 3
BLUE, RED = (50, 120, 255), (235, 60, 60)
CARD = (90, 470, S.W - 90, 980)


# 12/18 연구: 잘된 상식 편은 제목에 '놀라운 사실 하나'. 'O인데 의외인' 문제를 첫 문제·제목으로 쓴다
SURPRISE = {"아기는 어른보다\n뼈 개수가 많다", "기린의 목뼈 개수는\n사람과 같다", "금성은 수성보다\n뜨겁다",
            "문어는\n심장이 3개다", "바나나는\n나무가 아닌 풀에서\n자란다", "코끼리는\n점프를 못 한다",
            "식물학으로 보면\n토마토는 열매다", "소리는 공기보다\n물속에서\n더 빨리 퍼진다"}


def pick(rng, date):
    past = [m for m in O.recent_one_all(date, 60) if m.get("format") == "ox"]
    used = {q for m in past for q in m.get("questions", [])}
    pool = [o for o in OX if o[0] not in used] or OX
    lead = [o for o in pool if o[0] in SURPRISE] or pool
    for _ in range(200):
        first = rng.choice(lead)
        rest = rng.sample([o for o in pool if o is not first], NQ - 1)
        qs = [first] + rest
        if len({q[1] for q in qs}) == 2:  # O와 X가 섞이게
            return qs
    return rng.sample(OX, NQ)


def draw_base(bg, theme, i, q):
    im = bg.copy()
    d = ImageDraw.Draw(im)
    S.draw_text(d, (S.W // 2, 125), S.CHANNEL, 40, (255, 255, 255, 200), stroke=0)
    S.draw_text(d, (S.W // 2, 230), "O X 상식 퀴즈", 92, (255, 255, 255))
    S.draw_text(d, (S.W // 2, 360), f"문제 {i + 1} / {NQ}", 60, theme[2], stroke=6)
    d.rounded_rectangle(CARD, radius=40, fill=(255, 255, 255, 240))
    lines = q[0].split("\n")
    size = 76 if max(len(l) for l in lines) <= 9 else 66
    top = (CARD[1] + CARD[3]) // 2 - (len(lines) - 1) * size * 0.65
    for k, line in enumerate(lines):
        S.draw_text(d, (S.W // 2, int(top + k * size * 1.3)), line, size, S.ICON_COLOR, stroke=0)
    return im


def draw_choices(d, highlight=None):
    for ok, cx in ((True, 330), (False, 750)):
        cy, r = 1170, 125
        dim = highlight is not None and ok != highlight
        col = tuple(int(c * (0.35 if dim else 1)) for c in (BLUE if ok else RED))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col + (255,))
        if ok:
            d.ellipse((cx - 62, cy - 62, cx + 62, cy + 62), outline=(255, 255, 255), width=22)
        else:
            for a, b in (((-55, -55), (55, 55)), ((-55, 55), (55, -55))):
                d.line((cx + a[0], cy + a[1], cx + b[0], cy + b[1]), fill=(255, 255, 255), width=24)
        if highlight is not None and ok == highlight:
            d.ellipse((cx - r - 16, cy - r - 16, cx + r + 16, cy + r + 16), outline=(255, 230, 60), width=14)


def frames(bg, theme, qs):
    import math
    for i, q in enumerate(qs):
        base = draw_base(bg, theme, i, q)
        for f in range(int(THINK * S.FPS)):
            t = f / S.FPS
            im = base.copy()
            d = ImageDraw.Draw(im)
            draw_choices(d)
            bar_y = 1380
            frac = 1 - t / THINK
            d.rounded_rectangle((S.GRID_X, bar_y, S.GRID_X + S.GRID_SIZE, bar_y + 36), radius=18, fill=(0, 0, 0, 120))
            col = theme[2] if frac > 0.3 else (255, 70, 70)
            d.rounded_rectangle((S.GRID_X, bar_y, S.GRID_X + max(36, int(S.GRID_SIZE * frac)), bar_y + 36), radius=18, fill=col)
            pop = 1 + 0.25 * max(0, 1 - (t % 1) * 4)
            S.draw_text(d, (S.W // 2, bar_y + 150), str(math.ceil(THINK - t)), int(110 * pop), (255, 255, 255))
            yield im
        for f in range(int(REVEAL * S.FPS)):
            im = base.copy()
            d = ImageDraw.Draw(im)
            draw_choices(d, highlight=q[1])
            S.draw_text(d, (S.W // 2, 1460), f"정답 {'O' if q[1] else 'X'}!", 100, (255, 230, 60))
            S.draw_text(d, (S.W // 2, 1600), q[2], 50 if len(q[2]) <= 18 else 42, (255, 255, 255), stroke=6)
            yield im
    end = bg.copy()
    d = ImageDraw.Draw(end)
    S.draw_text(d, (S.W // 2, 760), f"{NQ}문제 중 몇 개", 96, (255, 255, 255))
    S.draw_text(d, (S.W // 2, 890), "맞혔어요?", 96, (255, 255, 255))
    S.draw_text(d, (S.W // 2, 1040), "댓글로 알려주세요", 62, theme[2], stroke=6)
    S.draw_text(d, (S.W // 2, 1200), f"{S.CHANNEL} {S.HANDLE}", 46, (255, 255, 255), stroke=0)
    for _ in range(int(OUTRO * S.FPS)):
        yield end


def make_audio(path, date):
    import music
    total = NQ * (THINK + REVEAL) + OUTRO
    a = music.bed(total, date, "one")

    def add(sig, at):
        i = int(at * S.SR)
        a[i:i + len(sig)] += sig[: len(a) - i]

    for k in range(NQ):
        t0 = k * (THINK + REVEAL)
        add(S.whoosh(), t0)
        for s in range(int(THINK)):
            add(S.tone(1500 if s >= THINK - 2 else 1000, 0.08, 40, 0.35), t0 + s)
        add(S.tone(880, 0.8, 5, 0.35) + S.tone(1320, 0.8, 6, 0.2), t0 + THINK)
    a = np.clip(a, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(S.SR)
        w.writeframes((a * 32767).astype(np.int16).tobytes())


TAILS = ["3개 다 맞히면 상식 박사", "어른도 자주 틀려요", "가족과 함께 풀어 보세요", "몇 개 맞혔는지 댓글로"]


def make_metadata(rng, date, qs):
    seen = {m["title"] for m in O.recent_one_all(date, 30)}
    tails = [t for t in TAILS if not any(t in s for s in seen)] or TAILS
    # 12/21 주간 결정: 지식형 제목은 머리말 없이 질문으로 끝낸다(research/2026-12-19.md)
    title = f"{qs[0][3]}, O일까 X일까? 🧠 외 2문제 | {rng.choice(tails)} #shorts"
    desc = ["우리가 흔히 잘못 알고 있는 상식, O일까요 X일까요? 5초 안에 골라 보세요! 🧠",
            "몇 개 맞혔는지 댓글로 남겨 주세요 👇 가족·친구와 함께 풀어도 좋아요.",
            f"{S.CHANNEL}에서 매일 낮 12시 지식 퀴즈, 저녁 8시 틀린 이름 찾기가 올라옵니다.",
            "", "#shorts #OX퀴즈 #상식퀴즈 #두뇌퀴즈 #과학상식 #치매예방"]
    return {
        "date": date, "format": "ox", "title": title[:100], "description": "\n".join(desc),
        "defaultLanguage": "ko", "defaultAudioLanguage": "ko",
        "tags": ["OX퀴즈", "상식퀴즈", "두뇌퀴즈", "과학상식", "잘못된상식", "치매예방", "눈썰미"],
        "categoryId": "24", "madeForKids": False, "containsSyntheticMedia": False, "style": "text",
        "questions": [q[0] for q in qs],
        "answers": ["O" if q[1] else "X" for q in qs],
        "rounds": [{"kind": "ox", "grid": 0, "answer_row": 0, "answer_col": 0}],
    }


def main(date, force=False):
    out = O.OUT_DIR / date
    old = out / "metadata.json"
    uploaded = {k: v for k, v in json.loads(old.read_text()).items()
                if k in ("videoId", "publishAt", "uploadedBy")} if old.exists() else {}
    if uploaded.get("videoId") and not force:
        raise SystemExit(f"{date} 낮 영상은 이미 올렸습니다 ({uploaded['videoId']}). 다시 만들려면 --force")
    rng = random.Random(f"nunsseulmi-ox-{S.CHN.SEED}{date}")
    qs = pick(rng, date)
    theme = S.THEMES[(datetime.strptime(date, "%Y-%m-%d").toordinal() + 2) % len(S.THEMES)]
    bg = S.background(theme)
    out.mkdir(parents=True, exist_ok=True)
    wav = out / "audio.wav"
    make_audio(wav, date)
    mp4 = out / "short.mp4"
    proc = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S.W}x{S.H}", "-r", str(S.FPS), "-i", "-",
        "-i", str(wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(mp4),
    ], stdin=subprocess.PIPE)
    for k, frame in enumerate(frames(bg, theme, qs)):
        rgb = frame.convert("RGB")
        if k == int(0.5 * S.FPS):
            rgb.save(out / "cover.jpg", quality=90)
        proc.stdin.write(rgb.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg 인코딩 실패")
    wav.unlink()
    meta = make_metadata(rng, date, qs) | uploaded
    old.write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    total = NQ * (THINK + REVEAL) + OUTRO
    print(f"완료: {mp4} ({total:.1f}초, OX)  제목: {meta['title']}  정답: {' '.join(meta['answers'])}")
