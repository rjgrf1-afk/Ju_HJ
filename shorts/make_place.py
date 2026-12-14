"""낮 12시 '지명 가짜 찾기' 11초 쇼츠 (12/14 9주차 결정 2, 한국 채널 화·금).

근거: research/2026-12-13.md — '60대부터 두뇌퀴즈'가 같은 '가짜 하나 찾기' 틀에 지식(지명)을 얹어
개설 6주 만에 구독 1만(1,000회당 약 1명, 우리의 약 4배). 우리 격자·정답 확대 연출을 그대로 쓰고 칸에 지명을 넣는다.

정답이 틀리면 치명적이라 자료는 아래 표 하나에만 둔다(2026년 12월 행정구역 기준, 직접 대조함).
- 경기도의 시 28개, 서울의 구 25개
- 가짜 후보는 다른 시·도에만 있는 이름이다(같은 이름이 경기도·서울에 없는지 assert로 확인).

결과: shorts/output_one/<날짜>/ (format "place")
"""
import json
import random
import subprocess
from datetime import datetime

from PIL import Image, ImageDraw

import make_short as S
import make_one as O

GYEONGGI_CITIES = ["수원", "성남", "의정부", "안양", "부천", "광명", "평택", "동두천", "안산", "고양", "과천", "구리",
                   "남양주", "오산", "시흥", "군포", "의왕", "하남", "용인", "파주", "이천", "안성", "김포", "화성",
                   "광주", "양주", "포천", "여주"]
SEOUL_GU = ["종로", "중", "용산", "성동", "광진", "동대문", "중랑", "성북", "강북", "도봉", "노원", "은평", "서대문", "마포",
            "양천", "강서", "구로", "금천", "영등포", "동작", "관악", "서초", "강남", "송파", "강동"]
assert len(GYEONGGI_CITIES) == 28 and len(SEOUL_GU) == 25

THEMES = {
    "gyeonggi": {
        "members": [c + "시" for c in GYEONGGI_CITIES],
        # 경기도와 이름이 겹치지 않는 다른 도의 시 (괄호는 소속)
        "fakes": {"아산시": "충청남도", "천안시": "충청남도", "당진시": "충청남도", "서산시": "충청남도", "논산시": "충청남도",
                  "원주시": "강원특별자치도", "춘천시": "강원특별자치도", "속초시": "강원특별자치도",
                  "충주시": "충청북도", "제천시": "충청북도", "청주시": "충청북도",
                  "김천시": "경상북도", "구미시": "경상북도", "경산시": "경상북도", "영주시": "경상북도",
                  "김해시": "경상남도", "양산시": "경상남도", "진주시": "경상남도", "익산시": "전북특별자치도", "순천시": "전라남도"},
        "q": "경기도에 없는 시 하나", "sub": "경기도 시 24개 + 가짜 1개",
        "title": "경기도에 없는 시 하나, 찾으면 지리 박사 🗺️",
    },
    "seoul": {
        "members": [g + "구" for g in SEOUL_GU],
        # 서울에 같은 이름의 구가 없는 다른 광역시의 구
        "fakes": {"해운대구": "부산", "수영구": "부산", "사하구": "부산", "연제구": "부산", "금정구": "부산",
                  "부평구": "인천", "미추홀구": "인천", "계양구": "인천", "연수구": "인천",
                  "수성구": "대구", "달서구": "대구", "유성구": "대전", "대덕구": "대전", "광산구": "광주"},
        "q": "서울에 없는 구 하나", "sub": "서울 구 24개 + 가짜 1개",
        "title": "서울에 없는 구 하나, 찾으면 서울 박사 🏙️",
    },
}
for th in THEMES.values():
    assert not set(th["fakes"]) & set(th["members"]), "가짜 후보가 진짜 목록에 있음"
    assert len(th["members"]) >= 24

TAILS = ["8초 안에 찾으면 지리 박사", "한 번에 찾으면 상위 1%", "점심시간 두뇌 테스트", "어르신도 함께 풀어 보세요"]
N = 5


def place_img(text, size):
    """칸 하나에 지명을 크게. 글자 수에 맞춰 크기를 줄인다."""
    im = Image.new("RGBA", (240, 240), (0, 0, 0, 0))
    font = S.ko_font({2: 86, 3: 76, 4: 60}.get(len(text), 50))
    d = ImageDraw.Draw(im)
    d.text((120, 122), text, font=font, fill=S.ICON_COLOR, anchor="mm", stroke_width=2, stroke_fill=S.ICON_COLOR)
    return im.resize((size, size), Image.LANCZOS)


def render_place_grid(r):
    n = r["n"]
    cell = S.GRID_SIZE / n
    pad = cell * 0.06
    im = Image.new("RGBA", (S.GRID_SIZE, S.GRID_SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, S.GRID_SIZE - 1, S.GRID_SIZE - 1), radius=40, fill=(255, 255, 255, 235))
    for i in range(n * n):
        x0, y0 = i % n * cell + cell * 0.04, i // n * cell + cell * 0.04
        d.rounded_rectangle((x0, y0, x0 + cell * 0.92, y0 + cell * 0.92), radius=int(cell * 0.18),
                            fill=(236, 239, 245, 255) if (i // n + i % n) % 2 == 0 else (246, 247, 250, 255))
    size = int(cell - pad * 2)
    for i, name in enumerate(r["cells"]):
        im.alpha_composite(place_img(name, size), (int(i % n * cell + pad), int(i // n * cell + pad)))
    cx = S.GRID_X + (r["answer"] % n + 0.5) * cell
    cy = S.GRID_Y + (r["answer"] // n + 0.5) * cell
    return im, (cx, cy, cell * 0.62)


def pick_theme(date):
    """테마를 번갈아 쓰고, 최근 30일에 쓴 가짜는 다시 쓰지 않는다."""
    past = [m for m in O.recent_one_all(date, 30) if m.get("format") == "place"]
    last = past[0]["rounds"][0]["theme"] if past else "seoul"
    theme = "seoul" if last == "gyeonggi" else "gyeonggi"
    used = {m["rounds"][0]["fake"] for m in past}
    return theme, used


def build(rng, date, evening):
    theme, used = pick_theme(date)
    th = THEMES[theme]
    fakes = [f for f in th["fakes"] if f not in used] or list(th["fakes"])
    fake = rng.choice(fakes)
    members = rng.sample(th["members"], N * N - 1)
    last_eve = (S.recent_meta(date, days=1) or [None])[0]
    past = [(m["rounds"][-1]["answer_row"] - 1, m["rounds"][-1]["answer_col"] - 1, m["rounds"][-1]["grid"])
            for m in [evening, last_eve] if m]
    ans = S.pick_answer(rng, N, past)
    cells = members[:ans] + [fake] + members[ans:]
    return {"kind": "place", "theme": theme, "fake": fake, "where": th["fakes"][fake], "cells": cells,
            "n": N, "answer": ans, "pair": None, "label": th["sub"]}


def header_place(r):
    th = THEMES[r["theme"]]

    def head(base, theme, label):
        d = ImageDraw.Draw(base)
        S.draw_text(d, (S.W // 2, 125), S.CHANNEL, 40, (255, 255, 255, 200), stroke=0)
        S.draw_text(d, (S.W // 2, 230), "가짜 하나를 찾아라!", 92, (255, 255, 255))
        S.draw_text(d, (S.W // 2, 360), th["q"], 64, theme[2], stroke=6)
        d.rounded_rectangle((S.W // 2 - 270, 455, S.W // 2 + 270, 545), radius=45, fill=(0, 0, 0, 150))
        S.draw_text(d, (S.W // 2, 500), label, 46, (255, 255, 255), stroke=0)
    return head


def make_metadata(rng, date, r):
    th = THEMES[r["theme"]]
    seen = {m["title"] for m in O.recent_one_all(date, 30)}
    tails = [t for t in TAILS if f"【가짜 찾기】 {th['title']} | {t} #shorts" not in seen]
    title = f"【가짜 찾기】 {th['title']} | {rng.choice(tails or TAILS)} #shorts"
    desc = [f"{th['sub'].split(' + ')[0]} 사이에 다른 지역 이름이 하나 숨어 있어요. 8초 안에 찾아보세요! 🔍",
            "찾으셨으면 댓글로 '찾았다'를 남겨 주세요 👇 가족·친구와 TV로 함께 풀어도 좋아요.",
            f"{S.CHANNEL}에서 매일 낮 12시 한 문제, 저녁 8시 3단계 문제가 올라옵니다.",
            "", "#shorts #두뇌퀴즈 #지리퀴즈 #치매예방 #눈썰미 #두뇌게임"]
    return {
        "date": date, "format": "place", "title": title[:100], "description": "\n".join(desc),
        "defaultLanguage": "ko", "defaultAudioLanguage": "ko",
        "tags": ["두뇌퀴즈", "지리퀴즈", "치매예방", "눈썰미", "두뇌게임", "상식퀴즈", "가짜찾기"],
        "categoryId": "24", "madeForKids": False, "containsSyntheticMedia": False, "style": "text",
        "rounds": [{"kind": "place", "theme": r["theme"], "fake": r["fake"], "where": r["where"], "grid": N,
                    "cells": r["cells"], "answer_row": r["answer"] // N + 1, "answer_col": r["answer"] % N + 1}],
    }


def main(date, force=False):
    out = O.OUT_DIR / date
    old = out / "metadata.json"
    uploaded = {k: v for k, v in json.loads(old.read_text()).items()
                if k in ("videoId", "publishAt", "uploadedBy")} if old.exists() else {}
    if uploaded.get("videoId") and not force:
        raise SystemExit(f"{date} 낮 영상은 이미 올렸습니다 ({uploaded['videoId']}). 다시 만들려면 --force")
    rng = random.Random(f"nunsseulmi-place-{S.CHN.SEED}{date}")
    eve = S.OUT_DIR / date / "metadata.json"
    r = build(rng, date, json.loads(eve.read_text()) if eve.exists() else None)

    theme = S.THEMES[(datetime.strptime(date, "%Y-%m-%d").toordinal() + 2) % len(S.THEMES)]
    bg = S.background(theme)
    out.mkdir(parents=True, exist_ok=True)
    wav = out / "audio.wav"
    O.make_audio(wav, date)
    mp4 = out / "short.mp4"
    proc = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S.W}x{S.H}", "-r", str(S.FPS), "-i", "-",
        "-i", str(wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(mp4),
    ], stdin=subprocess.PIPE)
    grid, ans = render_place_grid(r)
    show_n = int(O.SHOW * S.FPS)
    for k, frame in enumerate(S.make_round_frames(r, grid, ans, bg, theme, O.SHOW, O.REVEAL, header_place(r))):
        if k >= show_n:  # 정답 장면: 어디 지명인지 한 줄
            d = ImageDraw.Draw(frame)
            S.draw_text(d, (S.W // 2, S.GRID_Y + S.GRID_SIZE + 340), f"{r['fake']}는 {r['where']}", 66, (255, 255, 255), stroke=6)
        rgb = frame.convert("RGB")
        if k == int(0.5 * S.FPS):
            rgb.save(out / "cover.jpg", quality=90)
        proc.stdin.write(rgb.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg 인코딩 실패")
    wav.unlink()
    meta = make_metadata(rng, date, r) | uploaded
    old.write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    print(f"완료: {mp4} ({O.SHOW + O.REVEAL:.0f}초, 지명)  제목: {meta['title']}  정답: {r['fake']} ({r['where']})")
