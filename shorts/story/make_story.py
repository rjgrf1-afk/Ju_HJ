"""'한 사람 이야기' 채널: 막대인간 인물 이야기 긴 영상(가로 1920x1080)을 만든다.

12/20 채널 주인 결정: 새 채널 '한 사람 이야기', 이틀에 1편(1일차 조사·대본·영상, 2일차 사실 검증 후 업로드),
해설은 채널 주인 목소리 복제(voice.py). 첫 인물 제프리 힌턴.

순서:
    1) shorts/story/<slug>/script.json 작성 (사실은 출처가 둘 이상 맞는 것만, sources에 링크)
    2) <venv>/bin/python shorts/story/voice.py shorts/story/<slug> --ref <참조 wav>   (줄마다 음성 + 받아쓰기 대조)
    3) python3 shorts/story/make_story.py <slug>   → shorts/output_story/<slug>/ video.mp4 · thumb.jpg · metadata.json

그림은 전부 코드로 그린다(사진·남의 그림 없음). 아이콘은 Material Symbols(Apache 2.0), 음악은 music.py 직접 합성.
"""
import argparse
import json
import math
import subprocess
import sys
import wave
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
SHORTS = HERE.parent
sys.path.insert(0, str(SHORTS))
import music  # noqa: E402

W, H, FPS = 1920, 1080, 24
GROUND = 830
LEAD, GAP, SCENE_GAP, OUTRO = 0.5, 0.35, 0.7, 4.0
CHANNEL = "한 사람 이야기"

FONT_B = "/usr/share/fonts/truetype/nanum/NanumGothicExtraBold.ttf"
FONT_M = "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"
ICON_TTF = SHORTS / "assets" / "material" / "MaterialSymbolsRounded.ttf"
ICON_CODES = dict(l.split() for l in (SHORTS / "assets" / "material" / "MaterialSymbolsRounded.codepoints").read_text().splitlines())

_fonts = {}


def font(size, bold=True):
    k = (size, bold)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(FONT_B if bold else FONT_M, size)
    return _fonts[k]


BG = {  # 위, 아래, 어두운 배경인지
    "night": ((22, 30, 62), (58, 70, 120), True),
    "warm": ((255, 240, 218), (248, 212, 168), False),
    "blue": ((222, 236, 255), (172, 202, 246), False),
    "mint": ((220, 247, 236), (168, 226, 204), False),
    "gray": ((232, 232, 238), (190, 192, 204), False),
    "gold": ((255, 244, 200), (246, 208, 118), False),
}
ACCENT = (255, 196, 40)


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def pop(x):
    """0→1로 커지며 살짝 넘쳤다 돌아오는 크기."""
    if x >= 1:
        return 1.0
    x = max(0.0, x)
    return 1 + 1.7 * (x - 1) ** 3 + 0.7 * (x - 1) ** 2 if x > 0 else 0.0


# ---------------- 배경 ----------------
def background(bg, label):
    top, bot, dark = BG[bg]
    g = np.linspace(0, 1, H)[:, None, None]
    arr = (np.array(top)[None, None] * (1 - g) + np.array(bot)[None, None] * g).repeat(W, 1)
    im = Image.fromarray(arr.astype("uint8"), "RGB")
    d = ImageDraw.Draw(im)
    ink = (235, 238, 250) if dark else (40, 40, 52)
    # 바닥
    d.rectangle([0, GROUND + 6, W, H], fill=tuple(int(c * 0.9) for c in bot))
    d.line([(0, GROUND + 6), (W, GROUND + 6)], fill=ink, width=5)
    if dark:  # 별
        rng = np.random.default_rng(7)
        for _ in range(70):
            x, y = rng.integers(0, W), rng.integers(0, GROUND - 100)
            r = rng.choice([1, 2, 2, 3])
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 230))
    # 시기 꼬리표
    if label:
        f = font(46)
        w = d.textlength(label, font=f)
        d.rounded_rectangle([50, 44, 50 + w + 56, 120], 38, fill=ACCENT)
        d.text((78, 82), label, font=f, fill=(30, 30, 40), anchor="lm")
    f = font(34, False)
    d.text((W - 50, 82), CHANNEL, font=f, fill=ink + (0,) if False else ink, anchor="rm")
    return im, dark


# ---------------- 막대인간 ----------------
def stick(d, a, t, ink, speaking):
    s = a.get("scale", 1.0)
    age = a.get("age", "")
    if age == "baby":
        s = a.get("scale", 0.5)
    x = a["x"]
    flip = -1 if a.get("flip") else 1
    pose = a.get("pose", "stand")
    ph = (x % 97) / 15
    bob = 5 * s * math.sin(t * 2.2 + ph)
    if pose == "cheer":
        bob -= 14 * s * abs(math.sin(t * 4 + ph))
    foot = GROUND
    hip = (x, foot - 175 * s + bob)
    neck = (x, foot - 345 * s + bob)
    hr = 52 * s
    head = (x, neck[1] - hr - 6 * s)
    lw = max(6, int(12 * s))

    def L(p, q):
        d.line([p, q], fill=ink, width=lw)
        for c in (p, q):
            d.ellipse([c[0] - lw / 2, c[1] - lw / 2, c[0] + lw / 2, c[1] + lw / 2], fill=ink)

    # 다리
    step = 6 * s * math.sin(t * 2.2 + ph) if pose == "cheer" else 0
    L(hip, (x - 55 * s, foot - step))
    L(hip, (x + 55 * s, foot + 0))
    L(hip, neck)
    sh = (x, neck[1] + 22 * s)
    # 팔
    if pose == "stand":
        arms = [((x - 60 * s, sh[1] + 70 * s), (x - 72 * s, hip[1] + 5)), ((x + 60 * s, sh[1] + 70 * s), (x + 72 * s, hip[1] + 5))]
    elif pose == "wave":
        ang = math.radians(-60 + 25 * math.sin(t * 7))
        el = (x + flip * 80 * s, sh[1] - 40 * s)
        hand = (el[0] + flip * 70 * s * math.cos(ang), el[1] + 70 * s * math.sin(ang))
        arms = [((x - flip * 60 * s, sh[1] + 70 * s), (x - flip * 72 * s, hip[1] + 5)), (el, hand)]
    elif pose == "talk":
        k = math.sin(t * 5 + ph) if speaking else 0.2
        el = (x + flip * 75 * s, sh[1] + 60 * s)
        hand = (x + flip * 150 * s, sh[1] + (10 - 30 * k) * s)
        arms = [((x - flip * 60 * s, sh[1] + 70 * s), (x - flip * 72 * s, hip[1] + 5)), (el, hand)]
    elif pose == "think":
        el = (x + flip * 85 * s, sh[1] + 85 * s)
        hand = (x + flip * 28 * s, head[1] + hr + 10 * s)
        arms = [((x - flip * 55 * s, sh[1] + 80 * s), (x - flip * 10 * s, hip[1] - 10 * s)), (el, hand)]
    else:  # cheer
        up = 12 * s * abs(math.sin(t * 4 + ph))
        arms = [((x - 70 * s, sh[1] - 50 * s - up), (x - 105 * s, sh[1] - 140 * s - up)),
                ((x + 70 * s, sh[1] - 50 * s - up), (x + 105 * s, sh[1] - 140 * s - up))]
    for el, hand in arms:
        L(sh, el)
        L(el, hand)
    # 머리
    face = (40, 40, 52)  # 얼굴 안쪽은 배경과 상관없이 늘 진한 색(어두운 배경에서도 표정·안경이 보이게)
    d.ellipse([head[0] - hr, head[1] - hr, head[0] + hr, head[1] + hr], fill=(255, 252, 245), outline=ink, width=lw)
    if ink != face:
        d.ellipse([head[0] - hr + lw / 2, head[1] - hr + lw / 2, head[0] + hr - lw / 2, head[1] + hr - lw / 2], outline=face, width=max(2, lw // 3))
    ink_body, ink = ink, face
    who = a.get("who")
    hx, hy = head
    # 머리카락
    if who == "hinton":
        if age == "old":
            hair = (165, 165, 175)
            for sgn in (-1, 1):
                d.ellipse([hx + sgn * hr * 0.75 - 22 * s, hy - hr * 0.55, hx + sgn * hr * 0.75 + 22 * s, hy + 0.1 * hr], fill=hair, outline=ink, width=max(2, lw // 3))
            d.arc([hx - hr * 0.6, hy - hr * 1.15, hx + hr * 0.6, hy - hr * 0.55], 200, 340, fill=hair, width=max(3, lw // 2))
        elif age == "baby":
            d.arc([hx - 12 * s, hy - hr - 30 * s, hx + 18 * s, hy - hr + 6 * s], 160, 380, fill=ink, width=max(3, lw // 2))
        else:
            hair = (60, 50, 45) if age == "young" else (120, 115, 112)
            d.chord([hx - hr - 2, hy - hr - 6 * s, hx + hr + 2, hy + hr * 0.5], 180, 360, fill=hair, outline=ink, width=max(2, lw // 3))
    elif who == "a":
        hair = (150, 150, 155) if age == "old" else (110, 70, 40)
        d.chord([hx - hr - 2, hy - hr - 4 * s, hx + hr + 2, hy + hr * 0.35], 180, 360, fill=hair, outline=ink, width=max(2, lw // 3))
    elif who == "b":
        hair = (40, 35, 35)
        d.chord([hx - hr - 4, hy - hr - 6 * s, hx + hr + 4, hy + hr * 0.4], 180, 360, fill=hair, outline=ink, width=max(2, lw // 3))
        for sgn in (-1, 1):
            d.rounded_rectangle([hx + sgn * hr - 14 * s, hy - 10 * s, hx + sgn * hr + 14 * s, hy + hr * 1.3], 12 * s, fill=hair)
    elif who == "c":
        for k in range(-2, 3):
            px = hx + k * hr * 0.38
            d.polygon([(px - 14 * s, hy - hr * 0.8), (px + 14 * s, hy - hr * 0.8), (px + k * 6 * s, hy - hr - 26 * s)], fill=ink_body)
    # 얼굴
    ex = 18 * s * flip
    eye_y = hy - 2 * s
    blink = (t * 0.7 + ph) % 4 < 0.12
    for sgn in (-1, 1):
        cx = hx + sgn * 18 * s + ex * 0.4
        if blink:
            d.line([(cx - 7 * s, eye_y), (cx + 7 * s, eye_y)], fill=ink, width=max(2, lw // 3))
        else:
            d.ellipse([cx - 6 * s, eye_y - 6 * s, cx + 6 * s, eye_y + 6 * s], fill=ink)
    if who == "hinton" and age != "baby":  # 동그란 안경
        for sgn in (-1, 1):
            cx = hx + sgn * 18 * s + ex * 0.4
            d.ellipse([cx - 17 * s, eye_y - 15 * s, cx + 17 * s, eye_y + 15 * s], outline=ink, width=max(2, int(4 * s)))
        d.line([(hx - 1 * s + ex * 0.4, eye_y - 3 * s), (hx + 1 * s + ex * 0.4, eye_y - 3 * s)], fill=ink, width=max(2, int(4 * s)))
    my = hy + 24 * s
    mx = hx + ex * 0.4
    if speaking:
        o = 4 + 9 * abs(math.sin(t * 11))
        d.ellipse([mx - 11 * s, my - o * s / 2, mx + 11 * s, my + o * s / 2], fill=ink)
    else:
        d.arc([mx - 16 * s, my - 14 * s, mx + 16 * s, my + 8 * s], 20, 160, fill=ink, width=max(2, int(4 * s)))
    return head, hr


# ---------------- 아이콘 · 신경망 ----------------
_icons = {}


def icon_img(name, size=300, color=(40, 40, 52)):
    k = (name, size, color)
    if k not in _icons:
        f = ImageFont.truetype(str(ICON_TTF), size)
        f.set_variation_by_axes([1, 0, 48, 500])
        im = Image.new("RGBA", (size + 40, size + 40), (0, 0, 0, 0))
        ImageDraw.Draw(im).text(((size + 40) / 2, (size + 40) / 2), chr(int(ICON_CODES[name], 16)), font=f, fill=color, anchor="mm")
        _icons[k] = im
    return _icons[k]


def draw_icon(frame, name, x, y, k, dark):
    if k <= 0.01:
        return
    r = int(205 * k)
    disc = Image.new("RGBA", (2 * r + 40, 2 * r + 40), (0, 0, 0, 0))
    dd = ImageDraw.Draw(disc)
    dd.ellipse([20, 28, 20 + 2 * r, 28 + 2 * r], fill=(0, 0, 0, 50))
    disc = disc.filter(ImageFilter.GaussianBlur(8))
    dd = ImageDraw.Draw(disc)
    dd.ellipse([20, 20, 20 + 2 * r, 20 + 2 * r], fill=(255, 255, 255, 255), outline=ACCENT, width=max(2, int(10 * k)))
    frame.paste(disc, (x - r - 20, y - r - 20), disc)
    ic = icon_img(name)
    sz = int(ic.width * k)
    if sz > 4:
        ic2 = ic.resize((sz, sz), Image.LANCZOS)
        frame.paste(ic2, (x - sz // 2, y - sz // 2), ic2)


NET = [4, 6, 6, 3]


def draw_net(d, t, mode, dark, k):
    if k <= 0:
        return
    x0, x1, y0, y1 = 980, 1760, 320, 790
    cols = [x0 + (x1 - x0) * i / (len(NET) - 1) for i in range(len(NET))]
    pts = [[(cols[i], y0 + (y1 - y0) * (j + 0.5) / n) for j in range(n)] for i, n in enumerate(NET)]
    line = (120, 130, 170) if dark else (150, 160, 175)
    for i in range(len(NET) - 1):
        for p in pts[i]:
            for q in pts[i + 1]:
                d.line([p, q], fill=line, width=3)
    # 신호(앞으로) / 오차(거꾸로)
    back = mode == "back"
    for e in range(14):
        ph = (t * 0.6 + e * 0.37) % 1.0
        i = e % (len(NET) - 1)
        rev = back and e % 2 == 0
        a = pts[i][(e * 3) % NET[i]]
        b = pts[i + 1][(e * 5) % NET[i + 1]]
        if rev:
            a, b = b, a
        px, py = a[0] + (b[0] - a[0]) * ph, a[1] + (b[1] - a[1]) * ph
        c = (235, 70, 70) if rev else ACCENT
        d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=c)
    r = 30 * k
    for i, col in enumerate(pts):
        for j, (px, py) in enumerate(col):
            lit = 0.5 + 0.5 * math.sin(t * 3 + i * 1.3 + j)
            fillc = tuple(int(255 - (255 - c) * lit) for c in ACCENT)
            d.ellipse([px - r, py - r, px + r, py + r], fill=fillc, outline=(40, 40, 52), width=5)


# ---------------- 글자 ----------------
def wrap(text, f, maxw):
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    if d.textlength(text, font=f) <= maxw:
        return [text]
    words = text.split(" ")
    best = None
    for i in range(1, len(words)):  # 두 줄로 나눌 때 길이 차가 가장 작은 곳
        a, b = " ".join(words[:i]), " ".join(words[i:])
        m = max(d.textlength(a, font=f), d.textlength(b, font=f))
        if best is None or m < best[0]:
            best = (m, [a, b])
    return best[1]


_subs = {}


def subtitle_img(text):
    if text not in _subs:
        f = font(50, False)
        lines = wrap(text, f, 1640)
        lh = 66
        h = lh * len(lines) + 34
        tmp = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        w = int(max(tmp.textlength(l, font=f) for l in lines)) + 70
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, w - 1, h - 1], 22, fill=(15, 15, 25, 205))
        for i, l in enumerate(lines):
            d.text((w / 2, 17 + lh * i + lh / 2), l, font=f, fill=(255, 255, 255), anchor="mm")
        _subs[text] = im
    return _subs[text]


def draw_big(frame, text, k, cx=1340, cy=190):
    if not text or k <= 0.01:
        return
    f = font(76)
    tmp = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    w = int(tmp.textlength(text, font=f)) + 90
    h = 124
    im = Image.new("RGBA", (w + 30, h + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([15, 21, 15 + w, 21 + h], 30, fill=(0, 0, 0, 60))
    im = im.filter(ImageFilter.GaussianBlur(6))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([15, 15, 15 + w, 15 + h], 30, fill=(255, 255, 255), outline=(40, 40, 52), width=6)
    d.text((15 + w / 2, 15 + h / 2), text, font=f, fill=(30, 30, 40), anchor="mm")
    sz = (max(1, int(im.width * k)), max(1, int(im.height * k)))
    im = im.resize(sz, Image.LANCZOS)
    cx = min(max(cx, sz[0] // 2 + 40), W - sz[0] // 2 - 40)
    frame.paste(im, (int(cx - sz[0] / 2), int(cy - sz[1] / 2)), im)


# ---------------- 시간표 ----------------
def wav_len(p):
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def build_timeline(script, vdir):
    t = 0.0
    out = []
    idx = 0
    for si, sc in enumerate(script["scenes"]):
        start = t
        t += LEAD
        lines = []
        for ln in sc["lines"]:
            wp = vdir / f"{idx:03d}.wav"
            dur = wav_len(wp) if wp.exists() else len(ln["t"]) / 6.5  # 미리보기용 어림
            lines.append({**ln, "i": idx, "start": t, "end": t + dur})
            t += dur + GAP
            idx += 1
        t += SCENE_GAP
        out.append({"si": si, "start": start, "end": t, "lines": lines})
    return out, t + OUTRO


def render_frame(sc, scene_tl, t, bg_cache, last):
    loc = t - scene_tl["start"]
    bgimg, dark = bg_cache[scene_tl["si"]]
    frame = bgimg.copy()
    d = ImageDraw.Draw(frame)
    ink = (235, 238, 250) if dark else (40, 40, 52)
    cur = None
    big, big_t, icon, icon_t = None, scene_tl["start"], sc.get("icon"), scene_tl["start"]
    for ln in scene_tl["lines"]:
        if t >= ln["start"]:
            if ln.get("big"):
                big, big_t = ln["big"], ln["start"]
            if ln.get("icon"):
                icon, icon_t = ln["icon"], ln["start"]
        if ln["start"] <= t < ln["end"]:
            cur = ln
    if sc.get("net"):
        draw_net(d, t, sc["net"], dark, ease(loc / 0.6))
    elif icon:
        draw_icon(frame, icon, 1440, 520, pop((t - icon_t) / 0.45), dark)
    d = ImageDraw.Draw(frame)
    actors = sc.get("actors", [])
    for a in actors:
        speaking = cur is not None and a.get("who") == "hinton" and a.get("pose") == "talk"
        head, hr = stick(d, a, t, ink, speaking)
        if a.get("who") == "hinton" and loc < 4.0 and a.get("age") != "baby":
            k = ease(loc / 0.4) * (1 - ease((loc - 3.4) / 0.6))
            if k > 0.02:
                f = font(40)
                d.text((head[0], head[1] - hr - 46), "힌턴", font=f, fill=ink, anchor="mm")
    draw_big(frame, big, pop((t - big_t) / 0.4))
    if cur is not None:
        s = subtitle_img(cur["t"])
        frame.paste(s, ((W - s.width) // 2, H - s.height - 34), s)
    # 장면 시작·끝 어둡게
    fade = min(1.0, loc / 0.35)
    if last is not None:
        fade = min(fade, max(0.0, (last - t) / 1.0))
    if fade < 1:
        frame = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), frame, max(0.0, fade))
    return frame


def end_card(t, t0, total):
    im = Image.new("RGB", (W, H), (22, 30, 62))
    d = ImageDraw.Draw(im)
    k = ease((t - t0) / 0.5)
    d.text((W / 2, 430), CHANNEL, font=font(120), fill=(255, 255, 255), anchor="mm")
    d.text((W / 2, 580), "다음 인물도 이틀 뒤에 찾아올게요", font=font(56, False), fill=ACCENT, anchor="mm")
    fade = min(k, max(0.0, (total - t) / 0.8))
    return Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), im, fade)


# ---------------- 표지 ----------------
def thumbnail(script, out):
    th = script["thumb"]
    bgimg, dark = background("night", "")
    frame = bgimg.copy()
    d = ImageDraw.Draw(frame)
    draw_net(d, 1.3, "fwd", True, 1.0)
    g = np.clip((np.arange(W) - 700) / 300, 0, 1)[None, :].repeat(H, 0)
    shade = Image.fromarray(np.dstack([np.full((H, W), c, "uint8") for c in (10, 14, 35)] + [(g * 160).astype("uint8")]), "RGBA")
    frame.paste(shade, (0, 0), shade)
    d = ImageDraw.Draw(frame)
    # 큰 힌턴
    big = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    stick(ImageDraw.Draw(big), {"who": "hinton", "age": "old", "x": 420, "pose": "think", "scale": 1.75}, 0.3, (240, 242, 252), False)
    frame.paste(big, (0, 140), big)
    d = ImageDraw.Draw(frame)
    d.text((1350, 300), th["small"], font=font(84), fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(10, 10, 20))
    d.text((1350, 520), th["big"], font=font(230), fill=ACCENT, anchor="mm", stroke_width=12, stroke_fill=(10, 10, 20))
    d.rounded_rectangle([1010, 700, 1690, 820], 40, fill=(255, 255, 255))
    d.text((1350, 760), script["person"], font=font(80), fill=(30, 30, 40), anchor="mm")
    frame.resize((1280, 720), Image.LANCZOS).save(out, quality=92)


def fmt_ts(s):
    s = int(s)
    return f"{s // 60}:{s % 60:02d}"


def metadata(script, tl, total):
    chapters = []
    for sc, st in zip(script["scenes"], tl):
        if not chapters or st["start"] - chapters[-1][0] >= 10:
            chapters.append((0 if not chapters else st["start"], sc["chapter"]))
    lines = [f"{fmt_ts(s)} {n}" for s, n in chapters]
    first = script["scenes"][0]["lines"]
    desc = "\n".join([
        f"{script['person']}, 그는 어떤 질문을 붙잡고 살았을까요? 막대인간으로 쉽게 풀어 보는 한 사람의 이야기입니다.",
        "",
        "📌 목차",
        *lines,
        "",
        "📚 참고한 자료",
        *script["sources"],
        "",
        "※ 해설은 채널 운영자의 목소리를 AI로 합성했습니다. 그림은 직접 그린 막대인간이며 실제 인물의 모습과 다릅니다.",
        "※ 사실과 다른 부분을 발견하시면 댓글로 알려 주세요. 확인 후 바로 고치겠습니다.",
        "",
        f"#{script['person'].replace(' ', '')} #인물이야기 #위인전 #한사람이야기",
    ])
    return {
        "title": script["title"],
        "description": desc,
        "tags": [script["person"], "인물 이야기", "위인", "막대인간", "한 사람 이야기", "교육", "역사"] + script.get("tags", []),
        "categoryId": "27",
        "defaultLanguage": "ko",
        "defaultAudioLanguage": "ko",
        "containsSyntheticMedia": True,
        "duration": round(total, 2),
        "chapters": [{"start": round(s, 2), "title": n} for s, n in chapters],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--preview", type=float, nargs="*", help="이 시각(초)들의 프레임만 그림")
    a = ap.parse_args()
    folder = HERE / a.slug
    script = json.loads((folder / "script.json").read_text())
    vdir = folder / "voice"
    out = SHORTS / "output_story" / a.slug
    out.mkdir(parents=True, exist_ok=True)
    tl, total = build_timeline(script, vdir)
    bg_cache = {i: background(sc["bg"], sc.get("label", "")) for i, sc in enumerate(script["scenes"])}
    scene_end = tl[-1]["end"]

    def frame_at(t):
        if t >= scene_end:
            return end_card(t, scene_end, total)
        for st in tl:
            if st["start"] <= t < st["end"]:
                last = st["end"] if st is tl[-1] else None
                return render_frame(script["scenes"][st["si"]], st, t, bg_cache, last)

    if a.preview is not None:
        for t in a.preview:
            frame_at(t).save(out / f"preview_{t:07.2f}.jpg", quality=88)
        thumbnail(script, out / "thumb.jpg")
        return

    # 음성 줄 이어 붙이기
    sr = None
    for st in tl:
        for ln in st["lines"]:
            with wave.open(str(vdir / f"{ln['i']:03d}.wav")) as w:
                sr = w.getframerate()
            break
        break
    import soundfile as sf
    voice = np.zeros(int(total * sr) + sr, dtype="float32")
    for st in tl:
        for ln in st["lines"]:
            y, _ = sf.read(vdir / f"{ln['i']:03d}.wav", dtype="float32")
            i = int(ln["start"] * sr)
            voice[i:i + len(y)] += y[: len(voice) - i]
    sf.write(out / "voice.wav", voice, sr)
    date = datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d")
    bed = music.bed(total, date, "long", vol=0.05, slow=2.0)
    fade = np.ones_like(bed)
    n = int(2 * music.SR)
    fade[-n:] = np.linspace(1, 0, n)
    sf.write(out / "music.wav", (bed * fade).astype("float32"), music.SR)

    video = out / "video_noaudio.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(video)], stdin=subprocess.PIPE)
    nf = int(total * FPS)
    for k in range(nf):
        p.stdin.write(frame_at(k / FPS).tobytes())
        if k % (FPS * 30) == 0:
            print(f"{k / FPS:.0f}/{total:.0f}s", flush=True)
    p.stdin.close()
    p.wait()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(out / "voice.wav"), "-i", str(out / "music.wav"),
                    "-filter_complex", "[1]loudnorm=I=-16:TP=-1.5[v];[2]volume=1.0[m];[v][m]amix=inputs=2:duration=first:normalize=0[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", str(out / "video.mp4")], check=True)
    video.unlink()
    thumbnail(script, out / "thumb.jpg")
    meta = metadata(script, tl, total)
    (out / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    (out / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    print("완성", out / "video.mp4", f"{total:.0f}초")


if __name__ == "__main__":
    main()
