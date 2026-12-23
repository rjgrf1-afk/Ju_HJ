"""한 장의 그림(장면)으로 눈썰미를 시험하는 쇼츠 (12/23 채널 주인: '돌리는 영상은 그만, 흥미를 끌 다른 영상').

두 가지 형식이 같은 장면 그리기를 함께 쓴다.
- change  '뭐가 바뀌었을까?' (15초): 그림 속 딱 한 가지가 7초 동안 아주 천천히 바뀐다(사라짐·나타남·색·크기·다른 물건).
  천천히 바뀌면 눈앞에서 바뀌어도 잘 모르는 '변화맹' 현상. 끝에서 처음 그림으로 돌아가 반복 재생이 자연스럽다.
- witness '목격자 테스트' (14초): 그림을 5초만 보여 주고 덮은 뒤 '그림에 없었던 것은?' 셋 중 고르기.

공정하게: 바뀌는 것은 딱 하나, 나머지 화면은 완전히 멈춰 있다. 정답은 모두 코드가 정한 값에서 나온다.
그림: Fluent Emoji(MIT) + 코드로 그린 배경.

    python3 shorts/make_scene.py --mode change --date 2026-12-26 [--out 폴더]
"""
import argparse
import json
import math
import random
import subprocess
import wave
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import make_one as O
import make_short as S

PX, PY, PW, PH = 40, 400, 1000, 960  # 그림이 놓이는 자리

# 자리: (가로 0~1, 세로 0~1, 크기). 바닥 물건은 y가 물건 아래쪽 위치
SKY = [(.13, .12, 120), (.42, .09, 110), (.70, .14, 120), (.90, .07, 100)]
GROUND = [(.10, .47, 150), (.30, .44, 140), (.50, .48, 150), (.70, .45, 140), (.90, .47, 150),
          (.18, .68, 165), (.40, .70, 170), (.62, .67, 165), (.85, .70, 170),
          (.12, .93, 185), (.36, .94, 185), (.61, .93, 185), (.86, .95, 185)]
SEA = [(.12, .15, 140), (.36, .12, 130), (.61, .16, 145), (.86, .13, 140), (.22, .36, 150), (.48, .37, 155), (.76, .36, 150),
       (.12, .58, 155), (.37, .60, 160), (.63, .58, 155), (.88, .61, 155), (.17, .94, 170), (.42, .95, 175), (.67, .94, 170), (.90, .95, 165)]
SHELF = [(x, y, 165) for y in (.23, .48, .73, .975) for x in (.12, .37, .63, .88)]

SCENES = {
    "farm": {"ko": "농장", "slots": GROUND, "sky": SKY, "sky_items": {"🦋": "나비", "🐝": "벌", "🐦": "새", "🦅": "독수리", "🎈": "풍선", "🚁": "헬리콥터"},
             "items": {"🐄": "소", "🐖": "돼지", "🐑": "양", "🐓": "닭", "🐎": "말", "🐕": "개", "🐈": "고양이", "🐇": "토끼", "🐐": "염소",
                       "🚜": "트랙터", "🌳": "나무", "🌻": "해바라기", "🌷": "튤립", "🌽": "옥수수", "🥕": "당근", "🦆": "오리", "🦃": "칠면조", "🍄": "버섯", "🐿": "다람쥐", "🦔": "고슴도치"}},
    "town": {"ko": "동네", "slots": GROUND, "sky": SKY, "sky_items": {"🚁": "헬리콥터", "🎈": "풍선", "🛩": "비행기", "🐦": "새", "🦋": "나비"},
             "items": {"🚗": "자동차", "🚕": "택시", "🚚": "트럭", "🚑": "구급차", "🚒": "소방차", "🚓": "경찰차", "🚲": "자전거", "🛵": "스쿠터",
                       "🌳": "나무", "🌲": "전나무", "🐕": "개", "🐈": "고양이", "📫": "우편함", "📦": "상자", "⚽": "축구공", "🏀": "농구공", "🌷": "튤립", "🎸": "기타", "🌸": "벚꽃"}},
    "sea": {"ko": "바닷속", "slots": SEA, "sky": [], "sky_items": {},
            "items": {"🐟": "물고기", "🐠": "열대어", "🐡": "복어", "🐬": "돌고래", "🐳": "고래", "🐢": "거북이", "🦀": "꽃게", "🦞": "바닷가재",
                      "🦭": "물범", "🐧": "펭귄", "🐊": "악어", "🦦": "수달", "📦": "상자", "🔑": "열쇠", "⚽": "축구공", "👓": "안경", "🏆": "트로피", "👞": "구두", "🎩": "모자"}},
    "shelf": {"ko": "간식 진열대", "slots": SHELF, "sky": [], "sky_items": {},
              "items": {"🍎": "사과", "🍊": "귤", "🍋": "레몬", "🍇": "포도", "🍓": "딸기", "🍑": "복숭아", "🍒": "체리", "🥝": "키위", "🍩": "도넛", "🍪": "쿠키",
                        "🍰": "케이크", "🧁": "컵케이크", "🍔": "햄버거", "🌭": "핫도그", "🥐": "크루아상", "🧀": "치즈", "🥕": "당근", "🌽": "옥수수", "🥦": "브로콜리",
                        "🍅": "토마토", "🥑": "아보카도", "☕": "커피", "🥤": "음료수", "🍯": "꿀단지", "🥔": "감자", "🍍": "파인애플"}},
}
# 색 바꾸기: 색이 뚜렷해서 바뀐 뒤에도 같은 물건으로 보이는 것만
HUE_OK = {"🚗", "🚕", "🚚", "🛵", "🌷", "🎈", "🐟", "🐠", "🦀", "🍎", "🍇", "🍓", "🧁", "🥤", "🚜", "🐡", "🍰", "🎸", "🐳"}
SWAP = {"🍎": "🍅", "🍊": "🍑", "🐕": "🐩", "🐈": "🐇", "🚗": "🚕", "🚑": "🚚", "⚽": "🏀", "🌷": "🌻", "🐄": "🐎", "🐖": "🐑", "🦀": "🦞", "🐬": "🐳",
        "🍩": "🥯", "🍪": "🧇", "🐓": "🦃", "🌳": "🌲", "🚒": "🚓", "🍋": "🥭", "🧁": "🍰"}
EXTRA = {"🐩": "푸들", "🥯": "베이글", "🧇": "와플", "🥭": "망고"}
for sc in SCENES.values():  # 자료에 없는 그림은 뺀다
    for k in ("items", "sky_items"):
        sc[k] = {e: n for e, n in sc[k].items() if e in S.FLUENT}

HOLD0, MORPH, HOLD1, REVEAL = 1.0, 7.5, 1.5, 5.0          # change: 처음 그대로 → 천천히 변함 → 잠깐 → 정답
LOOK, ASK, SHOW = 5.0, 5.0, 4.0                            # witness: 보기 → 고르기 → 정답


NAMES = EXTRA | {e: n for sc in SCENES.values() for k in ("sky_items", "items") for e, n in sc[k].items()}
assert all(b in NAMES for b in SWAP.values() if b in S.FLUENT)
# 목격자 테스트에서 헷갈려 시비가 될 수 있는 짝: 하나가 그림에 있으면 다른 하나를 '없었던 것'으로 내지 않는다
ALIKE = [set(p) for p in SWAP.items()] + [{"🐟", "🐠"}, {"🌸", "🌷"}, {"🐐", "🐑"}, {"🐦", "🦆"}, {"🚗", "🚓"}, {"🍊", "🍋"}, {"🍎", "🍒"}, {"🍓", "🍒"}]


def name_of(sc, e):
    return NAMES[e]


def confusable(e, shown):
    return any(e in p and (p - {e}) & shown for p in ALIKE)


def josa(word, a, b):
    c = ord(word[-1])
    jong = (c - 0xAC00) % 28 if 0xAC00 <= c <= 0xD7A3 else 0
    if a == "으로" and jong == 8:  # ㄹ 받침 뒤에는 '로' (베이글로)
        return word + b
    return word + (a if jong else b)


# ---------------- 배경 ----------------
def paint(scene):
    im = S.background_size(PW, PH, *{"farm": ((150, 212, 250), (214, 240, 255)), "town": ((168, 214, 250), (226, 240, 255)),
                                     "sea": ((52, 160, 214), (12, 74, 140)), "shelf": ((250, 232, 204), (240, 212, 172))}[scene]).convert("RGB")
    d = ImageDraw.Draw(im)
    if scene in ("farm", "town"):
        for cx, cy, r in ((250, 90, 46), (310, 78, 60), (372, 94, 44), (770, 60, 40), (825, 50, 52), (880, 64, 38)):
            d.ellipse((cx - r * 1.3, cy - r * .7, cx + r * 1.3, cy + r * .7), fill=(255, 255, 255))
    if scene == "farm":
        d.ellipse((-260, 230, 620, 900), fill=(150, 205, 110))
        d.ellipse((380, 260, 1300, 940), fill=(134, 194, 98))
        d.rectangle((0, 440, PW, PH), fill=(120, 184, 86))
        for x in range(-10, PW, 92):  # 울타리
            d.rounded_rectangle((x, 286, x + 20, 372), 8, fill=(252, 246, 232))
        for y in (304, 340):
            d.rectangle((0, y, PW, y + 13), fill=(252, 246, 232))
        d.polygon([(0, 700), (PW, 660), (PW, 730), (0, 780)], fill=(222, 196, 146))
    if scene == "town":
        rng = random.Random(3)
        x = -20
        while x < PW:  # 건물
            w, h = rng.randint(120, 190), rng.randint(150, 270)
            col = rng.choice([(244, 190, 160), (190, 210, 236), (250, 220, 150), (206, 224, 190), (226, 200, 226)])
            d.rectangle((x, 400 - h, x + w, 400), fill=col)
            for wy in range(400 - h + 24, 372, 52):
                for wx in range(x + 20, x + w - 30, 46):
                    d.rounded_rectangle((wx, wy, wx + 26, wy + 30), 4, fill=(255, 252, 236))
            x += w + 6
        d.rectangle((0, 400, PW, PH), fill=(176, 206, 150))
        d.rectangle((0, 520, PW, 690), fill=(120, 126, 140))
        for x in range(20, PW, 150):
            d.rectangle((x, 600, x + 80, 610), fill=(255, 255, 255))
        d.rectangle((0, 690, PW, 714), fill=(222, 222, 226))
    if scene == "sea":
        ray = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
        rd = ImageDraw.Draw(ray)
        for x in (120, 430, 740):
            rd.polygon([(x, 0), (x + 110, 0), (x + 10, PH), (x - 190, PH)], fill=(255, 255, 255, 22))
        im.paste(ray, (0, 0), ray)
        d = ImageDraw.Draw(im)
        d.ellipse((-200, 800, 700, 1200), fill=(226, 204, 150))
        d.ellipse((400, 820, 1300, 1220), fill=(214, 190, 136))
        for x, h, c in ((40, 170, (40, 150, 110)), (520, 130, (30, 134, 100)), (930, 180, (44, 156, 116))):
            for k in (-22, 0, 22):
                d.line([(x + k + 12 * math.sin(i / 2 + k), 850 - i * h / 8) for i in range(9)], fill=c, width=13, joint="curve")
    if scene == "shelf":
        for y in (.23, .48, .73, .975):
            yy = int(y * PH)
            d.rectangle((0, yy, PW, yy + 24), fill=(166, 112, 66))
            d.rectangle((0, yy + 24, PW, yy + 34), fill=(126, 82, 46))
    return im




def shifted(im, dh):
    """색상만 dh(0~1)만큼 돌린다. 밝기·모양은 그대로."""
    a = np.asarray(im).astype(np.float32) / 255
    rgb = a[..., :3]
    mx, mn = rgb.max(-1), rgb.min(-1)
    c = mx - mn + 1e-6
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    h = np.where(mx == r, ((g - b) / c) % 6, np.where(mx == g, (b - r) / c + 2, (r - g) / c + 4)) / 6
    s = np.where(mx > 0, c / (mx + 1e-6), 0)
    h = (h + dh) % 1
    i = np.floor(h * 6).astype(int) % 6
    f = h * 6 - np.floor(h * 6)
    p, q, t = mx * (1 - s), mx * (1 - f * s), mx * (1 - (1 - f) * s)
    out = np.stack([np.choose(i, [mx, q, p, p, t, mx]), np.choose(i, [t, mx, mx, q, p, p]), np.choose(i, [p, p, t, mx, mx, q]), a[..., 3]], -1)
    return Image.fromarray((out.clip(0, 1) * 255).astype(np.uint8), "RGBA")


def mixed(a, b, size, p):
    """두 그림을 섞는다. 겹친 곳이 반투명해지지 않게 투명도까지 함께 섞는다."""
    x, y = (np.asarray(S.emoji_img(e, size, style="fluent")).astype(np.float32) / 255 for e in (a, b))
    al = x[..., 3:] * (1 - p) + y[..., 3:] * p
    col = (x[..., :3] * x[..., 3:] * (1 - p) + y[..., :3] * y[..., 3:] * p) / np.maximum(al, 1e-6)
    return Image.fromarray((np.concatenate([col, al], -1).clip(0, 1) * 255).astype(np.uint8), "RGBA")


def place(im, obj, e=None, alpha=1.0, scale=1.0, hue=0.0):
    """물건 하나를 그림에 올린다. 바닥 물건은 아래쪽이 고정된 채 커진다."""
    size = int(obj["size"] * scale)
    art = e if isinstance(e, Image.Image) else S.emoji_img(e or obj["e"], size, style="fluent")
    if hue:
        art = shifted(art, hue)
    if alpha < 1:
        art = art.copy()
        art.putalpha(art.getchannel("A").point(lambda v: int(v * alpha)))
    x, y = int(obj["x"] * PW - size / 2), int(obj["y"] * PH - (size if obj["floor"] else size / 2))
    if obj["floor"] and alpha > .02:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        w = size * .38
        ImageDraw.Draw(sh).ellipse((obj["x"] * PW - w, obj["y"] * PH - 14, obj["x"] * PW + w, obj["y"] * PH + 10), fill=(0, 0, 0, int(46 * alpha)))
        im.paste(sh, (0, 0), sh)
    im.paste(art, (x, y), art)


def build(rng, scene):
    sc = SCENES[scene]
    items = [e for e in sc["items"]]
    rng.shuffle(items)
    objs = []
    for (x, y, size), e in zip(sc["slots"], items):
        objs.append({"e": e, "x": x, "y": y, "size": size, "floor": scene != "sea" or y > .9})
    sky = list(sc["sky_items"])
    rng.shuffle(sky)
    for (x, y, size), e in zip(sc["sky"][:3], sky):
        if e not in items[:len(sc["slots"])]:
            objs.append({"e": e, "x": x, "y": y, "size": size, "floor": False})
    return sc, objs


def pick_change(rng, sc, objs):
    """(종류, 물건 번호, 추가 값). 가장자리 말고 어디든. 종류마다 가능한 물건이 다르다."""
    used = {o["e"] for o in objs}
    grid = all(o["floor"] for o in objs)  # 진열대: 처음부터 빈칸이 보여 '나타남'은 답이 뻔하다
    kinds = ["vanish", "vanish" if grid else "appear", "hue", "hue", "swap", "swap", "grow"]
    rng.shuffle(kinds)
    for kind in kinds:
        cand = list(range(len(objs)))
        rng.shuffle(cand)
        for i in cand:
            e = objs[i]["e"]
            if kind == "hue" and e in HUE_OK:
                return kind, i, rng.choice([.33, .5, .62])
            if kind == "swap" and e in SWAP and SWAP[e] in S.FLUENT and SWAP[e] not in used:
                return kind, i, SWAP[e]
            if kind in ("vanish", "appear"):
                return kind, i, None
            if kind == "grow" and objs[i]["floor"]:
                return kind, i, 1.45
    raise SystemExit("바꿀 것을 찾지 못했습니다")


def scene_at(base, objs, ch, p):
    """p=0 처음, p=1 다 바뀐 그림."""
    im = base.copy()
    kind, idx, val = ch if ch else (None, -1, None)
    for i, o in sorted(enumerate(objs), key=lambda t: t[1]["y"]):
        if i != idx:
            place(im, o)
        elif kind == "vanish":
            place(im, o, alpha=1 - p)
        elif kind == "appear":
            place(im, o, alpha=p)
        elif kind == "hue":
            place(im, o, hue=val * p)
        elif kind == "grow":
            place(im, o, scale=1 + (val - 1) * p)
        elif kind == "swap":
            place(im, o, e=mixed(o["e"], val, o["size"], p))
    return im


def answer_line(sc, objs, ch):
    kind, i, val = ch
    n = name_of(sc, objs[i]["e"])
    return {"vanish": f"{josa(n, '이', '가')} 사라졌어요", "appear": f"{josa(n, '이', '가')} 나타났어요", "hue": f"{n} 색이 바뀌었어요",
            "grow": f"{josa(n, '이', '가')} 커졌어요", "swap": f"{josa(n, '이', '가')} {josa(name_of(sc, val), '으로', '로') if kind == 'swap' else ''} 바뀌었어요"}[kind]


def frame_with(bg, pic, theme, head, sub, sub_col=None):
    im = bg.copy()
    d = ImageDraw.Draw(im)
    S.draw_text(d, (S.W // 2, 120), S.CHANNEL, 40, (255, 255, 255), stroke=0)
    S.draw_text(d, (S.W // 2, 215), head, 84, (255, 255, 255))
    S.draw_text(d, (S.W // 2, 325), sub, 52, sub_col or theme[2], stroke=6)
    d.rounded_rectangle((PX - 10, PY - 10, PX + PW + 10, PY + PH + 10), 36, fill=(255, 255, 255, 255))
    mask = Image.new("L", (PW, PH), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, PW - 1, PH - 1), 28, fill=255)
    im.paste(pic, (PX, PY), mask)
    return im


def bar(d, theme, frac, y=1420):
    d.rounded_rectangle((PX, y, PX + PW, y + 34), 17, fill=(0, 0, 0, 130))
    d.rounded_rectangle((PX, y, PX + max(34, int(PW * frac)), y + 34), 17, fill=theme[2] if frac > .3 else (255, 70, 70))


def center(o, scale=1.0):
    s = o["size"] * scale
    return PX + o["x"] * PW, PY + o["y"] * PH - (s / 2 if o["floor"] else 0), s


def ring(d, o, t, scale=1.0):
    cx, cy, s = center(o, scale)
    r = s * .66 + 10 * abs(math.sin(t * 5))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255), width=20)
    d.ellipse((cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4), outline=(255, 40, 40), width=12)


def change_frames(bg, theme, sc, base, objs, ch):
    before, after = scene_at(base, objs, ch, 0), scene_at(base, objs, ch, 1)
    line = answer_line(sc, objs, ch)
    head, sub = "뭐가 바뀌었을까?", "딱 하나가 천천히 변해요"
    think = HOLD0 + MORPH + HOLD1
    for f in range(int(think * S.FPS)):
        t = f / S.FPS
        p = min(1, max(0, (t - HOLD0) / MORPH))
        pic = before if p == 0 else after if p == 1 else scene_at(base, objs, ch, p)
        im = frame_with(bg, pic, theme, head, sub)
        d = ImageDraw.Draw(im)
        bar(d, theme, 1 - t / think)
        S.draw_text(d, (S.W // 2, 1555), str(math.ceil(think - t)), 110, (255, 255, 255))
        yield im
    big = ch[2] if ch[0] == "grow" else 1.0
    for f in range(int(REVEAL * S.FPS)):  # 처음 ↔ 지금 번갈아 보여 준다. 마지막은 '처음' 그림이라 반복 재생이 이어진다
        t = f / S.FPS
        now = int(t / .8) % 2 == 1 and t < 4.0
        im = frame_with(bg, after if now else before, theme, "정답!", "지금" if now else "처음", (255, 230, 60))
        d = ImageDraw.Draw(im)
        ring(d, objs[ch[1]], t, big)
        S.draw_text(d, (S.W // 2, 1470), line, min(76, int(980 / len(line))), (255, 255, 255))
        S.draw_text(d, (S.W // 2, 1580), "몇 초에 알아챘나요?", 52, theme[2], stroke=6)
        yield im


def witness_frames(bg, theme, sc, base, objs, choices, ans):
    pic = scene_at(base, objs, None, 0)
    for f in range(int(LOOK * S.FPS)):
        t = f / S.FPS
        im = frame_with(bg, pic, theme, "목격자 테스트", "5초 동안 잘 기억하세요")
        d = ImageDraw.Draw(im)
        bar(d, theme, 1 - t / LOOK)
        S.draw_text(d, (S.W // 2, 1555), str(math.ceil(LOOK - t)), 110, (255, 255, 255))
        yield im

    def ask(d, im, hi=None):
        for k, e in enumerate(choices):
            x = PX + 30 + k * 325
            on = hi is None or k == ans
            d.rounded_rectangle((x, 640, x + 290, 1110), 34, fill=(255, 255, 255, 255) if on else (120, 120, 130, 255),
                                outline=(255, 230, 60) if hi is not None and on else None, width=14)
            art = S.emoji_img(e, 210, style="fluent")
            im.paste(art, (x + 40, 690), art)
            n = name_of(sc, e)
            S.draw_text(d, (x + 145, 990), n, min(52, int(250 / len(n))), S.ICON_COLOR, stroke=0)
            S.draw_text(d, (x + 145, 1060), f"{k + 1}번", 40, (110, 112, 130), stroke=0)

    for f in range(int(ASK * S.FPS)):
        t = f / S.FPS
        im = bg.copy()
        d = ImageDraw.Draw(im)
        S.draw_text(d, (S.W // 2, 120), S.CHANNEL, 40, (255, 255, 255), stroke=0)
        S.draw_text(d, (S.W // 2, 330), "그림에", 84, (255, 255, 255))
        S.draw_text(d, (S.W // 2, 450), "없었던 것은?", 104, theme[2])
        ask(d, im)
        bar(d, theme, 1 - t / ASK)
        S.draw_text(d, (S.W // 2, 1555), str(math.ceil(ASK - t)), 110, (255, 255, 255))
        yield im
    n = name_of(sc, choices[ans])
    for f in range(int(SHOW * S.FPS)):
        t = f / S.FPS
        im = frame_with(bg, pic, theme, "정답!", f"{ans + 1}번 {josa(n, '은', '는')} 없었어요", (255, 230, 60))
        d = ImageDraw.Draw(im)
        for k, e in enumerate(choices):
            if k != ans:
                ring(d, next(o for o in objs if o["e"] == e), t)
        S.draw_text(d, (S.W // 2, 1470), "나머지 둘은 여기 있었죠", 60, (255, 255, 255))
        S.draw_text(d, (S.W // 2, 1580), "맞혔다면 댓글로 알려주세요", 50, theme[2], stroke=6)
        yield im


def make_audio(path, date, mode):
    import music
    marks = [HOLD0 + MORPH + HOLD1, REVEAL] if mode == "change" else [LOOK, ASK, SHOW]
    total = sum(marks)
    a = music.bed(total, date, "one", slow=1.3)

    def add(sig, at):
        i = int(at * S.SR)
        a[i:i + len(sig)] += sig[: len(a) - i]
    ends = [marks[0]] if mode == "change" else [LOOK, LOOK + ASK]
    add(S.whoosh(), 0)
    for e in ends:
        for k in (3, 2, 1):
            add(S.tone(1000 if k > 1 else 1500, .08, 40, .3), e - k)
    if mode == "witness":
        add(S.whoosh(), LOOK)
    add(S.tone(880, .8, 5, .35) + S.tone(1320, .8, 6, .2), ends[-1])
    a = np.clip(a[:int(total * S.SR)], -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(S.SR)
        w.writeframes((a * 32767).astype(np.int16).tobytes())
    return total


def render(out, mode, date, seed=""):
    rng = random.Random(f"nunsseulmi-scene-{mode}-{date}{seed}")
    past = [m for m in O.recent_one_all(date, 30) if m.get("format") == "scene"]
    names = [s for s in SCENES if s not in [m.get("scene") for m in past[:2]]]  # 어제가 맨 앞
    scene = rng.choice(names)
    sc, objs = build(rng, scene)
    base = paint(scene)
    theme = S.THEMES[(datetime.strptime(date, "%Y-%m-%d").toordinal() + 2) % len(S.THEMES)]
    bg = S.background(theme)
    out.mkdir(parents=True, exist_ok=True)
    if mode == "change":
        seen = [m.get("change", [])[:2] for m in past]
        for _ in range(20):  # 최근 30일에 낸 변화는 다시 내지 않는다
            ch = pick_change(rng, sc, objs)
            if [ch[0], objs[ch[1]]["e"]] not in seen:
                break
        gen = change_frames(bg, theme, sc, base, objs, ch)
        info = {"answer": answer_line(sc, objs, ch), "change": [ch[0], objs[ch[1]]["e"], ch[2]]}
    else:
        for _ in range(50):  # 헷갈리는 짝 없이 '없었던 것'을 고를 수 있는 그림이 나올 때까지
            shown = {o["e"] for o in objs}
            pool = [e for e in sc["items"] if e not in shown and not confusable(e, shown)]
            if pool:
                break
            sc, objs = build(rng, scene)
        absent = rng.choice(pool)
        choices = rng.sample([o["e"] for o in objs if o["e"] in sc["items"]], 2) + [absent]
        rng.shuffle(choices)
        ans = choices.index(absent)
        assert absent not in shown and all(e in shown for e in choices if e != absent)
        gen = witness_frames(bg, theme, sc, base, objs, choices, ans)
        info = {"answer": f"{ans + 1}번 {name_of(sc, absent)}", "choices": [name_of(sc, e) for e in choices]}
    wav = out / "audio.wav"
    total = make_audio(wav, date, mode)
    mp4 = out / "short.mp4"
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S.W}x{S.H}", "-r", str(S.FPS), "-i", "-",
                             "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                             "-shortest", "-movflags", "+faststart", str(mp4)], stdin=subprocess.PIPE)
    for k, fr in enumerate(gen):
        rgb = fr.convert("RGB")
        if k == int(.5 * S.FPS):
            rgb.save(out / "cover.jpg", quality=90)
        proc.stdin.write(rgb.tobytes())
    proc.stdin.close()
    if proc.wait():
        raise SystemExit("ffmpeg 인코딩 실패")
    wav.unlink()
    return {"scene": scene, "mode": mode, "seconds": total, "objects": [name_of(sc, o["e"]) for o in objs], **info}


TITLES = {
    "change": ["딱 하나가 천천히 바뀝니다, 뭐가 바뀌었을까요? 👀", "눈앞에서 바뀌는데 왜 안 보일까요? 👀", "10초 동안 바뀐 것 하나, 눈치채셨나요? 👀"],
    "witness": ["5초 보고 기억하기, 그림에 없었던 것은? 🕵️", "목격자 테스트, 그림에 없었던 것은 몇 번? 🕵️", "분명히 봤는데… 없었던 것은 무엇일까요? 🕵️"],
}
TAILS = {"change": ["몇 초에 알아챘나요?", "처음부터 다시 보면 보여요", "가족과 함께 풀어 보세요"],
         "witness": ["몇 번인지 댓글로", "내 기억력은 몇 점?", "가족과 함께 풀어 보세요"]}


def main(date, mode, force=False):
    out = O.OUT_DIR / date
    old = out / "metadata.json"
    uploaded = {k: v for k, v in json.loads(old.read_text()).items()
                if k in ("videoId", "publishAt", "uploadedBy")} if old.exists() else {}
    if uploaded.get("videoId") and not force:
        raise SystemExit(f"{date} 낮 영상은 이미 올렸습니다 ({uploaded['videoId']}). 다시 만들려면 --force")
    info = render(out, mode, date)
    rng = random.Random(f"nunsseulmi-scene-title-{date}")
    seen = {m["title"] for m in O.recent_one_all(date, 30)}
    opts = [f"{t} | {u} #shorts" for t in TITLES[mode] for u in TAILS[mode]]
    title = rng.choice([o for o in opts if o not in seen] or opts)
    what = ("그림 속 딱 한 가지가 아주 천천히 바뀝니다. 뭐가 바뀌었는지 찾아보세요! 👀" if mode == "change"
            else "그림을 5초만 보고 기억해 보세요. 셋 중 그림에 없었던 것은 몇 번일까요? 🕵️")
    ask = "몇 초에 알아챘는지 댓글로 남겨 주세요 👇" if mode == "change" else "몇 번을 골랐는지 댓글로 남겨 주세요 👇"
    meta = {
        "date": date, "format": "scene", "title": title[:100],
        "description": "\n".join([what, ask, f"{S.CHANNEL}에서 매일 낮 12시와 저녁 8시에 새 문제가 올라옵니다.", "",
                                  "#shorts #눈썰미테스트 #관찰력테스트 #기억력테스트 #두뇌게임 #치매예방"]),
        "defaultLanguage": "ko", "defaultAudioLanguage": "ko",
        "tags": ["눈썰미테스트", "관찰력테스트", "기억력테스트", "달라진곳찾기", "두뇌게임", "치매예방", "눈썰미"],
        "categoryId": "24", "madeForKids": False, "containsSyntheticMedia": False, "style": "fluent",
        **info, "rounds": [{"kind": "scene", "grid": 0, "answer_row": 0, "answer_col": 0}],
    } | uploaded
    old.write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    print(f"완료: {out / 'short.mp4'} ({info['seconds']:.0f}초, {mode})  제목: {meta['title']}  정답: {info['answer']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["change", "witness"], default="change")
    ap.add_argument("--date", default=datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d"))
    ap.add_argument("--seed", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    print(json.dumps(render(Path(a.out), a.mode, a.date, a.seed), ensure_ascii=False))
