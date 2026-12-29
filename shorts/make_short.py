"""눈썰미 테스트 쇼츠 자동 생성기.

사용법:
    python3 shorts/make_short.py                # 오늘 날짜(KST) 영상 생성
    python3 shorts/make_short.py --date 2026-10-20

결과: shorts/output/<날짜>/ 에 short.mp4, preview.png, metadata.json
같은 날짜는 항상 같은 영상이 나온다(날짜 기반 시드).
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
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from emoji_pool import EASY, HARD, ICON_NAMES, ICON_PAIRS, MEDIUM, MIRROR, NAMES

ROOT = Path(__file__).resolve().parent
import channel as CHN  # 12/2: 채널별 설정(인도네시아어 두 번째 채널)
OUT_DIR = ROOT / f"output{CHN.SUFFIX}"
HISTORY = ROOT / f"history{CHN.SUFFIX}.json"

W, H, FPS = 1080, 1920, 30
SR = 44100
ROUND_SHOW, ROUND_REVEAL, OUTRO = 5.0, 1.5, 2.0  # 11/26: 1.6 → 1.0초. 12/1(7주차 결정 1): 구독 요청 줄을 읽을 수 있게 2.0초
HOOK = 0  # 11/14: 첫 화면 3단계 미리보기(실험 1)는 효과가 없어 영상에서 뺐다. 표지(cover.jpg)로만 쓴다
BONUS_SHOW, BONUS_REVEAL = 2.5, 1.0  # 11/26: 3.0+1.5 → 2.5+1.0초 (보너스 시작에서 10% 이탈, research/2026-11-21.md). 3단계 뒤 3초 보너스 퀴즈 (10/31부터, quiz_pool.py)
CHANNEL = CHN.NAME

# 쇼츠 UI(우측 버튼, 하단 제목)를 피한 그리드 영역
GRID_SIZE = 860
GRID_X, GRID_Y = (W - GRID_SIZE) // 2, 600  # 11/1: 70이라 화면 왼쪽으로 40px 치우쳐 있던 것을 가운데로

EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
KO_FONTS = [
    "/usr/share/fonts/truetype/nanum/NanumGothicExtraBold.ttf",
    "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
    "C:/Windows/Fonts/malgunbd.ttf",
]

COLOR_NAMES = [(0.04, "빨간"), (0.11, "주황"), (0.19, "노란"), (0.30, "연두"), (0.43, "초록"),
               (0.52, "청록"), (0.60, "하늘색"), (0.70, "파란"), (0.80, "보라"), (0.92, "분홍"), (1.01, "빨간")]


THEMES = [  # (배경 위, 배경 아래, 강조색)
    ((24, 16, 64), (88, 28, 135), (255, 214, 0)),
    ((6, 40, 72), (14, 116, 144), (255, 94, 98)),
    ((20, 20, 20), (60, 60, 70), (0, 230, 160)),
    ((90, 20, 40), (190, 60, 70), (255, 236, 130)),
    ((10, 60, 40), (30, 130, 90), (255, 255, 255)),
]
THEMES = CHN.THEMES.get(CHN.CH, THEMES)  # 12/4: 채널별 색

HANDLE = CHN.HANDLE
# 흔한 "상위 1%" 대신 3단계 문제를 구체적으로 말해 주는 제목
# 영상마다 3단계 소재 이름이 들어가서 제목이 겹치지 않는다
HOOKS = {
    "mirror": "{name} {n}개 중 하나만 좌우가 뒤집혀 있어요 {e}",
    "emoji": "{name} {n}개 중 딱 하나가 달라요 {e}",
    "color": "{name} {n}개 중 딱 하나만 색이 달라요 🎨",
    "icon": "{name} 아이콘 {n}개 중 딱 하나가 달라요 👀",
}
TAILS = ["3단계까지 찾을 수 있나요?", "마지막 문제에서 다들 멈춰요", "5초 안에 찾아보세요",
         "몇 단계까지 보이세요?", "3단계는 진짜 안 보여요"]
# 각 나라 상위 영상이 실제로 쓰는 해시태그 (research/2026-10-29.md). 한국 상위 채널은 일본어·영어 태그를 섞어 쓴다
HASHTAGS = ["#shorts", "#다른그림찾기", "#틀린그림찾기", "#치매예방", "#눈썰미테스트", "#두뇌게임",
            "#oddoneout", "#間違い探し", "#brainteaser"]
# 해외 시청자는 자기 나라 말로 된 제목을 본다 (해외 상위 퍼즐 채널은 20개 언어 안팎으로 단다)
# 소재 이름 대신 이모지를 넣어서 어느 나라에서나 같은 뜻이 되게 한다
LOCALES = {
    "en": {
        "label": "영어",
        "prefix": "Find the Odd One Out:",
        # 'find the odd emoji'가 우리 형식과 같은 영어 검색어 중 수요가 가장 크다 (research/2026-10-29.md)
        "prefixes": {"emoji": "Find the Odd Emoji:", "mirror": "Find the Odd Emoji:", "color": "Find the Odd Color:",
                     "number": "Find the Odd Number:"},  # 11/16: 인도·영어권 실제 검색어 (research/2026-11-15.md)
        "emoji_tags": ["#emoji"],
        "hooks": {"emoji": "only 1 of these {n} {e} is different 👀",
                  "mirror": "only 1 of these {n} {e} is flipped ↔️",
                  "color": "only 1 of these {n} shapes is different 🎨",
                  "icon": "only 1 of these {n} icons is different 👀",
                  "number": "only 1 of these {n} numbers is different 🔢"},
        "tails": ["Can you beat level 3?", "Most people get stuck at level 3",
                  "Find it in 5 seconds", "How far can you get?"],
        "desc": ["Find the odd one out in 5 seconds! It gets harder every level 🔍",
                 "Comment how far you got and where it was hiding 👇",
                 "A new eye test every day. Subscribe and play daily!"],
        "tags": ["#oddoneout", "#challenge", "#brainteaser", "#puzzle"],
    },
    "ja": {
        "label": "일본어",
        "prefix": "【仲間はずれ探し】",
        "hooks": {"emoji": "{n}個の{e}の中に1つだけ違うものが！👀",
                  "mirror": "{n}個の{e}の中に1つだけ左右反転が！↔️",
                  "color": "{n}マスの中に1マスだけ色が違う！🎨",
                  "icon": "{n}個のアイコンの中に1つだけ違うものが！👀",
                  "number": "{n}個の数字の中に1つだけ違うものが！🔢"},
        "tails": ["レベル3まで見つけられる？", "最後の問題でみんな止まる",
                  "5秒で見つけられる？", "何レベルまで行ける？"],
        "desc": ["5秒で仲間はずれを見つけよう！レベルが上がるほど難しくなります 🔍",
                 "何レベルまで見つけられたか、どこにあったかコメントしてね 👇",
                 "毎日新しい問題を公開中。チャンネル登録して毎日挑戦しよう！"],
        "tags": ["#間違い探し", "#脳トレ", "#認知症予防", "#観察力", "#まちがいさがし", "#仲間はずれ"],
    },
    "es": {
        "label": "스페인어",
        "prefix": "Encuentra el diferente:",
        "hooks": {"emoji": "solo 1 de estos {n} {e} es distinto 👀",
                  "mirror": "solo 1 de estos {n} {e} está invertido ↔️",
                  "color": "solo 1 de {n} casillas es de otro color 🎨",
                  "icon": "solo 1 de estos {n} íconos es distinto 👀",
                  "number": "solo 1 de estos {n} números es distinto 🔢"},
        "tails": ["¿Llegas al nivel 3?", "Casi nadie pasa el nivel 3",
                  "Encuéntralo en 5 segundos", "¿Hasta qué nivel llegas?",
                  "¿Lo ves?", "¿Lo encuentras?"],  # 짧은 꼬리말: 긴 스페인어 제목에도 꼬리말이 붙게
        "desc": ["¡Encuentra el diferente en 5 segundos! Cada nivel es más difícil 🔍",
                 "Comenta hasta qué nivel llegaste y dónde estaba 👇",
                 "Un nuevo reto visual cada día. ¡Suscríbete y juega a diario!"],
        "tags": ["#encuentraladiferencia", "#acertijos", "#retovisual", "#juegomental"],
    },
    "pt-BR": {
        "label": "포르투갈어(브라질)",
        "prefix": "Ache o diferente:",
        "hooks": {"emoji": "só 1 destes {n} {e} é diferente 👀",
                  "mirror": "só 1 destes {n} {e} está espelhado ↔️",
                  "color": "só 1 destas {n} peças tem outra cor 🎨",
                  "icon": "só 1 destes {n} ícones é diferente 👀",
                  "number": "só 1 destes {n} números é diferente 🔢"},
        "tails": ["Você chega ao nível 3?", "Quase todo mundo trava no nível 3",
                  "Ache em 5 segundos", "Até que nível você vai?"],
        "desc": ["Ache o diferente em 5 segundos! Cada nível fica mais difícil 🔍",
                 "Comente até que nível chegou e onde estava 👇",
                 "Um novo teste de visão todo dia. Inscreva-se e jogue diariamente!"],
        "tags": ["#acheodiferente", "#desafio", "#quiz", "#enigma"],
    },
    "hi": {
        "label": "힌디어",
        "prefix": "अलग वाला ढूंढो:",
        "prefixes": {"number": "Find the Odd Number:"},  # 11/16: 인도 시청자는 힌디어 글자로 검색하지 않음 (research/2026-11-15.md)
        "hooks": {"emoji": "इन {n} {e} में से सिर्फ 1 अलग है 👀",
                  "mirror": "इन {n} {e} में से सिर्फ 1 उल्टा है ↔️",
                  "color": "{n} खानों में से 1 का रंग अलग 🎨",
                  "icon": "इन {n} आइकन में से सिर्फ 1 अलग है 👀",
                  "number": "इन {n} नंबरों में से सिर्फ 1 अलग है 🔢"},
        "tails": ["क्या आप लेवल 3 तक पहुंच पाएंगे?", "ज़्यादातर लोग लेवल 3 पर अटक जाते हैं",
                  "5 सेकंड में ढूंढो", "आप कितने लेवल तक जा सकते हैं?"],
        "desc": ["5 सेकंड में अलग वाला ढूंढो! हर लेवल पहले से मुश्किल है 🔍",
                 "कमेंट में बताओ आप किस लेवल तक पहुंचे और वो कहाँ छिपा था 👇",
                 "हर दिन एक नया आई टेस्ट। सब्सक्राइब करो और रोज़ खेलो!"],
        "tags": ["#पहेली", "#दिमागीखेल", "#puzzle", "#oddoneout"],
    },
    "id": {
        "label": "인도네시아어",
        "prefix": "Cari yang berbeda!",  # 12/2: 현지 상위 채널 공통 문장 (research/2026-12-01.md)
        "prefixes": {"number": "Cari angka yang berbeda!"},  # 11/16: 인도네시아 실제 검색어 (research/2026-11-15.md)
        "hooks": {"emoji": "hanya 1 dari {n} {e} ini yang berbeda 👀",
                  "mirror": "hanya 1 dari {n} {e} ini yang terbalik ↔️",
                  "color": "hanya 1 dari {n} kotak ini yang warnanya beda 🎨",
                  "icon": "hanya 1 dari {n} ikon ini yang berbeda 👀",
                  "number": "hanya 1 dari {n} angka ini yang berbeda 🔢"},
        "tails": ["Bisa sampai level 3?", "Kebanyakan orang gagal di level 3",
                  "Temukan dalam 5 detik", "Kamu bisa sampai level berapa?"],
        "desc": ["Cari yang beda dalam 5 detik! Tiap level makin sulit 🔍",
                 "Tulis di komentar sampai level berapa dan di mana letaknya 👇",
                 "Tes mata baru setiap hari. Subscribe dan main tiap hari!"],
        "tags": ["#cariyangbeda", "#tebakgambar", "#asahotak", "#tesmata"],
    },
}


if Path("/usr/share/fonts/truetype").exists() and not any(Path(p).exists() for p in KO_FONTS):  # 12/29: 새 컨테이너에서 다른 글씨체로 만들어진 것을 막는다
    raise SystemExit("한글 글꼴이 없습니다: apt-get install -y fonts-nanum 을 먼저 실행하세요")


def ko_font(size):
    for p in KO_FONTS:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


_emoji_font = ImageFont.truetype(EMOJI_FONT, 109)
_emoji_cache = {}

# 날마다 그림 스타일을 바꿔 다른 채널과 같은 화면이 되지 않게 한다.
# noto: Noto Color Emoji(SIL OFL), fluent: Microsoft Fluent Emoji 3D(MIT, assets/fluent)
FLUENT_DIR = ROOT / "assets" / "fluent"
FLUENT = json.loads((FLUENT_DIR / "index.json").read_text())
FLUENT_TOO_SIMILAR = set(json.loads((FLUENT_DIR / "too_similar.json").read_text()))
# 3단계 '아이콘 찾기': Google Material Symbols(Apache 2.0, assets/material)
ICON_FONT = ImageFont.truetype(str(ROOT / "assets" / "material" / "MaterialSymbolsRounded.ttf"), 236)
ICON_FONT.set_variation_by_axes([0, 0, 48, 600])  # 채우기 없음, 기본 그레이드, 큰 글자용 광학 크기, 굵기 600
ICON_CODES = dict(line.split() for line in (ROOT / "assets" / "material" / "MaterialSymbolsRounded.codepoints").read_text().splitlines())
ICON_COLOR = (38, 40, 64)
NUMBER_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def style_for(date):
    return "fluent" if datetime.strptime(date, "%Y-%m-%d").toordinal() % 2 else "noto"


def has_style(pair, style):
    if style != "fluent":
        return True
    return all(c in FLUENT for c in pair) and pair not in FLUENT_TOO_SIMILAR


def icon_img(name, size):
    key = ("icon", name, size)
    if key not in _emoji_cache:
        # 아이콘마다 여백을 잘라 내면 '막대 2개'와 '막대 3개'의 크기가 달라지므로, 모든 아이콘을 같은 틀에 그린다
        im = Image.new("RGBA", (240, 240), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((120, 120), chr(int(ICON_CODES[name], 16)), font=ICON_FONT, fill=ICON_COLOR, anchor="mm")
        _emoji_cache[key] = im.resize((size, size), Image.LANCZOS)
    return _emoji_cache[key]


def number_img(text, size):
    key = ("number", text, size)
    if key not in _emoji_cache:
        # 아이콘처럼 같은 틀에 그려서 두 자리, 세 자리 숫자가 각각 같은 크기로 보이게 한다
        im = Image.new("RGBA", (240, 240), (0, 0, 0, 0))
        font = ImageFont.truetype(NUMBER_FONT, 165 if len(text) <= 2 else 112)
        ImageDraw.Draw(im).text((120, 124), text, font=font, fill=ICON_COLOR, anchor="mm")
        _emoji_cache[key] = im.resize((size, size), Image.LANCZOS)
    return _emoji_cache[key]


def emoji_img(ch, size, mirror=False, style="noto"):
    key = (ch, size, mirror, style)
    if key not in _emoji_cache:
        if style == "fluent" and ch in FLUENT:
            im = Image.open(FLUENT_DIR / "3d" / FLUENT[ch]).convert("RGBA")
            im.thumbnail((size, size), Image.LANCZOS)
            box = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            box.alpha_composite(im, ((size - im.width) // 2, (size - im.height) // 2))
            im = box
        else:
            im = Image.new("RGBA", (136, 128), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((0, 0), ch, font=_emoji_font, embedded_color=True)
            im = im.crop(im.getbbox()).resize((size, size), Image.LANCZOS)
        if mirror:
            im = ImageOps.mirror(im)
        _emoji_cache[key] = im
    return _emoji_cache[key]


def draw_text(d, xy, text, size, fill, anchor="mm", stroke=8):
    text = CHN.T(text)  # 채널 언어로 (한국 채널은 그대로)
    # 얇은 폰트를 같은 색 외곽선으로 굵게 만들고, 아래에 그림자를 깐다
    font, bold = ko_font(size), max(1, size // 45)
    if stroke:
        d.text((xy[0] + 5, xy[1] + 7), text, font=font, fill=(0, 0, 0), anchor=anchor,
               stroke_width=bold + stroke // 2, stroke_fill=(0, 0, 0))
    d.text(xy, text, font=font, fill=fill, anchor=anchor, stroke_width=bold, stroke_fill=fill)


# ---------- 라운드 구성 ----------

def pick(rng, pool, used):
    # 쌍은 순서를 뒤집어 저장되기도 하므로 순서와 상관없이 비교한다
    used = {"".join(sorted(u)) for u in used}
    fresh = [p for p in pool if "".join(sorted(p)) not in used]
    return rng.choice(fresh or pool)


def emoji_chars(pair):
    """쌍에 들어 있는 그림 글자 (모양을 바꾸는 보이지 않는 글자는 뺀다)."""
    return {c for c in pair or "" if c not in "\ufe0f\u200d"}


def category(pair):
    """동물·음식·물건 정도로만 나눈다. 같은 단계에 이틀 연속 동물이 나오지 않게 쓴다."""
    for c in emoji_chars(pair):
        o = ord(c)
        if 0x1F400 <= o <= 0x1F43F or 0x1F980 <= o <= 0x1F9AE or 0x1FAB0 <= o <= 0x1FABF or o == 0x1F577:
            return "animal"
        if 0x1F345 <= o <= 0x1F37F or 0x1F950 <= o <= 0x1F96F or 0x1F9C0 <= o <= 0x1F9CB or 0x1FAD0 <= o <= 0x1FADB:
            return "food"
    return "thing"


def art_color_gap(ch, limit=45):
    """11/30: 그림체 문제에서 두 그림체의 색이 크게 다르면(🧤 하늘색↔보라) 한눈에 보인다. 평균 색 거리로 거른다."""
    def mean(style):
        a = np.asarray(emoji_img(ch, 48, style=style).convert("RGBA"), dtype=float)
        m = a[..., 3] > 128
        return a[..., :3][m].mean(axis=0) if m.any() else np.zeros(3)
    try:
        return float(np.linalg.norm(mean("noto") - mean("fluent"))) > limit
    except Exception:
        return True


def is_face(pair):
    return any(0x1F600 <= ord(c) <= 0x1F64F or c in "☹☺" for c in pair or "")


def pick_answer(rng, n, past, siblings=()):
    """최근 영상의 같은 단계와 정답 자리가 겹쳐 보이지 않게 고른다.
    past: 같은 단계의 최근 정답 (행, 열, 칸 수) 목록, 어제가 맨 앞.
    칸 수가 달라도(7칸, 8칸) 화면에서 같은 자리로 보이므로 화면 비율(0~1)로 비교한다."""
    pos = lambda r, c, k: ((r + 0.5) / k, (c + 0.5) / k)
    prev = [pos(*p) for p in past[:4]]
    # 11/22: 같은 영상 앞 단계와 같은 줄·같은 세로줄 금지 (11/21 B5·B5, 11/22 A1·D1·H1 모두 1줄)
    sib = [pos(*p) for p in siblings]
    # 11/30: 왼쪽 맨 위 칸은 눈이 가장 먼저 가는 자리라 정답에서 뺀다 (11/30 낮 60|80이 A1)
    cells = [(i // n, i % n) for i in range(1, n * n)]

    def far(rc, gap, line):
        y, x = pos(*rc, n)
        if any(((y - py) ** 2 + (x - px) ** 2) ** 0.5 < gap for py, px in prev):
            return False
        if prev and (abs(y - prev[0][0]) < line or abs(x - prev[0][1]) < line):  # 어제와 같은 줄·같은 세로줄
            return False
        if any(abs(y - sy) < 0.12 or abs(x - sx) < 0.12 for sy, sx in sib):
            return False
        return True

    for gap, line in ((0.35, 0.15), (0.25, 0.1), (0.15, 0)):
        ok = [rc for rc in cells if far(rc, gap, line)]
        if ok:
            break
    r, c = rng.choice(ok or cells)
    return r * n + c


# 11/5: 색깔 문제는 네모 49개라 날마다 첫 화면이 거의 같았다(11/4 영상이 조회 3회에서 멈춤, research/2026-11-05.md).
# 모양과 칸 수를 바꿔 매번 다른 화면이 되게 한다
SHAPES = ["square", "circle", "heart", "star", "hexagon"]
SHAPE_KO = {"square": "네모", "circle": "동그라미", "heart": "하트", "star": "별", "hexagon": "육각형"}


def pick_color_look(rng, metas):
    """최근 영상 색깔 문제에 쓰지 않은 모양과 칸 수를 고른다."""
    looks = [(r.get("shape", "square"), r["grid"]) for m in metas for r in m["rounds"] if r["kind"] == "color"]
    shapes = [x for x in SHAPES if x not in {a for a, _ in looks}] or SHAPES
    sizes = [x for x in (6, 7, 8) if x not in {b for _, b in looks[:1]}]
    return rng.choice(shapes), rng.choice(sizes)


def shape_points(shape, x, y, size):
    import math as m
    cx, cy, r = x + size / 2, y + size / 2, size / 2
    if shape == "star":
        return [(cx + (r if i % 2 == 0 else r * 0.45) * m.sin(i * m.pi / 5), cy - (r if i % 2 == 0 else r * 0.45) * m.cos(i * m.pi / 5)) for i in range(10)]
    if shape == "hexagon":
        return [(cx + r * m.cos(m.pi / 6 + i * m.pi / 3), cy + r * m.sin(m.pi / 6 + i * m.pi / 3)) for i in range(6)]
    # heart: 매개변수 곡선
    pts = [(16 * m.sin(t) ** 3, 13 * m.cos(t) - 5 * m.cos(2 * t) - 2 * m.cos(3 * t) - m.cos(4 * t))
           for t in [k * 2 * m.pi / 60 for k in range(60)]]
    return [(cx + px / 17 * r, cy - py / 17 * r + r * 0.08) for px, py in pts]


def draw_color_cell(d, shape, x, y, size, fill):
    if shape == "circle":
        d.ellipse((x, y, x + size, y + size), fill=fill)
    elif shape == "square":
        d.rounded_rectangle((x, y, x + size, y + size), radius=size // 5, fill=fill)
    else:
        d.polygon(shape_points(shape, x, y, size), fill=fill)


def build_rounds(rng, used, recent=(), style="noto", sibling=None, color_hist=()):
    """recent: 최근 며칠의 metadata (어제가 맨 앞). 3단계 유형, 얼굴 이모지, 정답 자리가 연달아 겹치지 않게 쓴다.
    sibling: 같은 날 낮 12시 한 문제 쇼츠의 metadata. 그 문제와 유형·그림이 겹치지 않게 한다."""
    last3 = recent[0]["rounds"][-1] if recent else None
    norm = lambda k: "hard" if k == "emoji" else k
    # 11/5: 이틀 연속만 막으니 색깔이 6일에 세 번 나왔다. 최근 3일 안에 나온 3단계 유형은 피한다
    avoid = {norm(m["rounds"][-1]["kind"]) for m in [*recent[:3], sibling] if m}
    kind = rng.choice([k for k in ["hard", "mirror", "color", "icon"] if k not in avoid]
                      or [k for k in ["hard", "mirror", "color", "icon"]
                          if k != norm(recent[0]["rounds"][-1]["kind"] if recent else "")])
    styled = lambda pool: [p for p in pool if has_style(p, style)]
    # 최근 며칠 영상에 나온 그림은 빼서 '어제 본 판다가 또 나오네' 같은 느낌이 들지 않게 한다
    seen = {c for m in [*recent, *([sibling] if sibling else [])] for r in m["rounds"]
            if r["kind"] not in ("icon", "number") for c in emoji_chars(r["pair"])}
    # 11/8: 그림이 달라도 제목 이름이 같으면('웃는 얼굴' 😃 → 🙂) 제목이 거의 같아진다. 최근 제목에 나온 이름은 3단계에 쓰지 않는다
    recent_titles = " ".join(m.get("title", "") for m in [*recent, *([sibling] if sibling else [])])
    fresh = lambda p: NAMES.get(p[0], "그림") == "그림" or NAMES.get(p[0]) not in recent_titles
    unseen = lambda pool: [p for p in pool if not seen & emoji_chars(p) and fresh(p)] or pool

    if kind == "hard":
        pool = styled(HARD)
        if last3 is not None and is_face(last3.get("pair")):  # 어제 3단계가 얼굴이면 오늘은 시계·달 같은 다른 소재
            pool = [p for p in pool if not is_face(p)]
        third = {"kind": "emoji", "pair": pick(rng, unseen(pool), used), "n": 8, "label": "3단계 · 극악"}
    elif kind == "mirror":
        third = {"kind": "mirror", "pair": pick(rng, unseen(styled(MIRROR)), used), "n": 8, "label": "3단계 · 극악"}
    elif kind == "icon":
        # 아이콘도 최근 제목에 나온 이름(예: '해 아이콘')은 피한다(11/11: 11/7과 같은 '해 아이콘' 제목이 나올 뻔함)
        icons = [p for p in ICON_PAIRS if ICON_NAMES.get(p[0], "그림") not in recent_titles] or ICON_PAIRS
        third = {"kind": "icon", "pair": pick(rng, ["|".join(p) for p in icons], used), "n": 8, "label": "3단계 · 극악"}
    else:
        # 색깔 문제는 나흘에 한 번꼴이라 모양은 3주치 기록(color_hist)을 보고 고른다
        shape, n = pick_color_look(rng, [*([sibling] if sibling else []), *(color_hist or recent)])
        third = {"kind": "color", "pair": None, "n": n, "shape": shape, "label": "3단계 · 극악"}

    taken = (emoji_chars(third["pair"]) if kind != "icon" else set()) | seen
    last1 = recent[0]["rounds"][0] if recent else None
    easy = [p for p in styled(EASY) if not taken & emoji_chars(p)] or styled(EASY)
    if last1 is not None:
        easy = [p for p in easy if category(p) != category(last1["pair"])] or easy
    a = pick(rng, easy, used)
    taken |= emoji_chars(a)  # 한 영상 안에서 같은 그림(🐻🐼 다음 🐨🐼 같은)이 두 번 나오지 않게
    # 2단계는 이틀에 한 번꼴로 '그림체 다른 하나 찾기': 같은 그림인데 하나만 다른 그림체(평면/3D)로 그린다
    last2 = recent[0]["rounds"][1] if recent and len(recent[0]["rounds"]) > 1 else None
    if (last2 is None or last2["kind"] != "art") and rng.random() < 0.5:
        art = [c for c in FLUENT if c not in taken and not is_face(c) and not art_color_gap(c)]
        second = {"kind": "art", "pair": pick(rng, art, used), "n": 7, "label": "2단계 · 보통"}
    else:
        medium = [p for p in styled(MEDIUM) if not taken & emoji_chars(p)]
        if is_face(third["pair"]):  # 한 영상에 얼굴 문제가 두 번 나오지 않게
            medium = [p for p in medium if not is_face(p)]
        if last2 is not None:
            medium = [p for p in medium if category(p) != category(last2["pair"])] or medium
        second = {"kind": "emoji", "pair": pick(rng, medium or styled(MEDIUM), used), "n": 7, "label": "2단계 · 보통"}
    rounds = [
        {"kind": "emoji", "pair": a, "n": 5, "label": "1단계 · 쉬움"},
        second,
        third,
    ]
    for i, r in enumerate(rounds):
        r["style"] = style
        if rng.random() < 0.5 and r["kind"] == "emoji":
            r["pair"] = r["pair"][::-1] if len(r["pair"]) == 2 else r["pair"]
        past = [(m["rounds"][i]["answer_row"] - 1, m["rounds"][i]["answer_col"] - 1, m["rounds"][i]["grid"])
                for m in recent if len(m["rounds"]) > i]
        sibs = [(q["answer"] // q["n"], q["answer"] % q["n"], q["n"]) for q in rounds[:i]]
        r["answer"] = pick_answer(rng, r["n"], past, sibs)
    return rounds


def cell_label(answer, n):
    """정답 칸 이름: 칸(열)은 A부터, 줄은 1부터 — 체스판처럼 'C5'. 댓글로 두 글자만 쓰면 되게(11/13 사용자 승인)."""
    return f"{chr(65 + answer % n)}{answer // n + 1}"


def draw_grid_labels(d, n, x0=None, y0=None, size=None):
    """그리드 위쪽에 A, B, C…, 왼쪽에 1, 2, 3… 이름표."""
    x0 = GRID_X if x0 is None else x0
    y0 = GRID_Y if y0 is None else y0
    size = GRID_SIZE if size is None else size
    cell = size / n
    fs = 36 if n <= 8 else 30
    for i in range(n):
        draw_text(d, (x0 + (i + 0.5) * cell, y0 - 28), chr(65 + i), fs, (255, 255, 255), stroke=4)
        draw_text(d, (x0 - 30, y0 + (i + 0.5) * cell), str(i + 1), fs, (255, 255, 255), stroke=4)


def render_grid(r, rng):
    """그리드 이미지(RGBA)와 정답 칸의 중심/반지름을 돌려준다."""
    n = r["n"]
    cell = GRID_SIZE / n
    pad = cell * 0.12
    im = Image.new("RGBA", (GRID_SIZE, GRID_SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, GRID_SIZE - 1, GRID_SIZE - 1), radius=40, fill=(255, 255, 255, 235))
    # 12/7(8주차 결정 1): 칸마다 옅은 둥근 칸 배경 — 평평한 '표'처럼 보이던 판을 카드처럼 (research/2026-12-06.md)
    for i in range(n * n):
        x0, y0 = i % n * cell + cell * 0.04, i // n * cell + cell * 0.04
        d.rounded_rectangle((x0, y0, x0 + cell * 0.92, y0 + cell * 0.92), radius=int(cell * 0.18),
                            fill=(236, 239, 245, 255) if (i // n + i % n) % 2 == 0 else (246, 247, 250, 255))
    size = int(cell - pad * 2)

    if r["kind"] == "color":
        h = rng.random()
        r["hue"] = h
        import colorsys
        base = colorsys.hsv_to_rgb(h, 0.65, 0.85)
        odd = colorsys.hsv_to_rgb(h, 0.65, 0.85 + 0.075)
        base = tuple(int(c * 255) for c in base)
        odd = tuple(int(min(c, 1) * 255) for c in odd)

    for i in range(n * n):
        x = int(i % n * cell + pad)
        y = int(i // n * cell + pad)
        is_odd = i in r["answers"] if "answers" in r else i == r["answer"]
        if r["kind"] == "color":
            draw_color_cell(d, r.get("shape", "square"), x, y, size, odd if is_odd else base)
        elif r["kind"] == "mirror":
            im.alpha_composite(emoji_img(r["pair"], size, mirror=is_odd, style=r["style"]), (x, y))
        elif r["kind"] == "art":
            other = "noto" if r["style"] == "fluent" else "fluent"
            im.alpha_composite(emoji_img(r["pair"], size, style=other if is_odd else r["style"]), (x, y))
        elif r["kind"] == "icon":
            a, b = r["pair"].split("|")
            im.alpha_composite(icon_img(b if is_odd else a, size), (x, y))
        elif r["kind"] == "number":
            a, b = r["pair"].split("|")
            im.alpha_composite(number_img(b if is_odd else a, size), (x, y))
        else:
            ch = r["pair"][1] if is_odd else r["pair"][0]
            im.alpha_composite(emoji_img(ch, size, style=r["style"]), (x, y))

    cx = GRID_X + (r["answer"] % n + 0.5) * cell
    cy = GRID_Y + (r["answer"] // n + 0.5) * cell
    return im, (cx, cy, cell * 0.62)


# ---------- 프레임 ----------

def background_size(w, h, top, bottom):
    g = np.linspace(0, 1, h)[:, None]
    arr = (np.array(top) * (1 - g) + np.array(bottom) * g)
    arr = np.repeat(arr[:, None, :], w, axis=1).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")


def background(theme):
    return background_size(W, H, theme[0], theme[1])


def header(base, theme, label):
    d = ImageDraw.Draw(base)
    draw_text(d, (W // 2, 125), CHANNEL, 40, (255, 255, 255, 200), stroke=0)
    draw_text(d, (W // 2, 230), "다른 하나를 찾아라!", 92, (255, 255, 255))
    draw_text(d, (W // 2, 360), "3단계 성공하면 상위 1%", 58, theme[2], stroke=6)
    d.rounded_rectangle((W // 2 - 210, 455, W // 2 + 210, 545), radius=45, fill=(0, 0, 0, 150))
    draw_text(d, (W // 2, 500), label, 50, (255, 255, 255), stroke=0)


def make_round_frames(r, grid, ans, bg, theme, show=ROUND_SHOW, reveal_t=ROUND_REVEAL, head=None):
    base = bg.copy()
    (head or header)(base, theme, r["label"])
    # 12/7(8주차 결정 1): 판 아래 그림자 → 카드가 떠 보이게
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((GRID_X + 6, GRID_Y + 18, GRID_X + GRID_SIZE + 6, GRID_Y + GRID_SIZE + 18), radius=40, fill=(0, 0, 0, 110))
    bare = base.copy()  # 튀어나오는 동안엔 그림자 없이
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    base.alpha_composite(grid, (GRID_X, GRID_Y))
    draw_grid_labels(ImageDraw.Draw(base), r["n"])

    show_n = int(show * FPS)
    bar_y = GRID_Y + GRID_SIZE + 70
    POP = 0.35  # 판이 튀어나오며 등장하는 시간(초)
    for f in range(show_n):
        t = f / FPS
        if t < POP:  # 0.6배 → 1.06배 → 1배 (살짝 넘쳤다 자리잡음)
            k = t / POP
            sc = 0.6 + 0.46 * math.sin(k * math.pi / 2) if k < 0.8 else 1.06 - 0.06 * (k - 0.8) / 0.2
            side = int(GRID_SIZE * sc)
            im = bare.copy()
            im.alpha_composite(grid.resize((side, side), Image.LANCZOS), (W // 2 - side // 2, GRID_Y + GRID_SIZE // 2 - side // 2))
        else:
            im = base.copy()
        d = ImageDraw.Draw(im)
        left = show - t
        if left <= 3:  # 12/7: 마지막 3초 — 판 테두리가 빨갛게 깜빡임
            a = int(120 + 135 * abs(math.sin(t * math.pi * 2)))
            d.rounded_rectangle((GRID_X - 8, GRID_Y - 8, GRID_X + GRID_SIZE + 8, GRID_Y + GRID_SIZE + 8), radius=46, outline=(255, 60, 60, a), width=10)
        frac = 1 - t / show
        d.rounded_rectangle((GRID_X, bar_y, GRID_X + GRID_SIZE, bar_y + 36), radius=18, fill=(0, 0, 0, 120))
        if frac > 0:
            col = theme[2] if frac > 0.3 else (255, 70, 70)
            d.rounded_rectangle((GRID_X, bar_y, GRID_X + max(36, int(GRID_SIZE * frac)), bar_y + 36),
                                radius=18, fill=col)
        sec = math.ceil(show - t)
        pop = 1 + 0.25 * max(0, 1 - (t % 1) * 4)  # 초가 바뀔 때 숫자가 툭 튀어나옴
        draw_text(d, (W // 2, bar_y + 150), str(sec), int(110 * pop), (255, 255, 255))
        yield im

    # 정답 공개: 나머지는 어둡게, 정답에 링
    cx, cy, rad = ans
    reveal = base.copy()
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    sd.rectangle((GRID_X, GRID_Y, GRID_X + GRID_SIZE, GRID_Y + GRID_SIZE), fill=(0, 0, 0, 140))
    sd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(0, 0, 0, 0))
    reveal.alpha_composite(shade)
    # 12/5: 정답 칸을 툭 튀어나오게 확대(0→0.25초에 1.0→1.9배, 이후 1.6배로 자리잡음).
    # 작은 칸이 휴대폰에서 잘 안 보이고, 잘되는 퍼즐 쇼츠들이 정답을 크게 보여 준다(채널 주인 '영상의 질을 더 올려봐')
    cell = base.crop((int(cx - rad * 0.95), int(cy - rad * 0.95), int(cx + rad * 0.95), int(cy + rad * 0.95)))
    for f in range(int(reveal_t * FPS)):
        im = reveal.copy()
        d = ImageDraw.Draw(im)
        t = f / FPS
        zoom = 1 + 0.9 * min(1, t / 0.25) if t < 0.25 else 1.6 + 0.3 * max(0, 1 - (t - 0.25) / 0.15)
        side = max(8, int(cell.width * zoom))
        rr = side / 2 + 10
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(255, 255, 255, 255))
        big = cell.resize((side, side), Image.LANCZOS)
        mask = Image.new("L", (side, side), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, side - 1, side - 1), fill=255)
        im.paste(big, (int(cx - side / 2), int(cy - side / 2)), mask)
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(255, 40, 40), width=14)
        if t < 0.6:  # 12/7: 정답 순간 반짝이 8개가 바깥으로 퍼짐
            for k in range(8):
                ang = k * math.pi / 4 + 0.3
                dist = rr + 20 + 160 * (t / 0.6)
                px, py, sz = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist, 16 * (1 - t / 0.6) + 4
                d.polygon([(px, py - sz * 2), (px + sz * 0.5, py - sz * 0.5), (px + sz * 2, py), (px + sz * 0.5, py + sz * 0.5),
                           (px, py + sz * 2), (px - sz * 0.5, py + sz * 0.5), (px - sz * 2, py), (px - sz * 0.5, py - sz * 0.5)], fill=(255, 230, 80))
        # 11/26: '정답! C5'로 위치를 말해 주자 댓글이 4분의 1로 줄어(research/2026-11-26.md) 링만 남긴다
        draw_text(d, (W // 2, bar_y + 150), "정답!", 110, (255, 230, 60))
        yield im


def make_hook_frames(grid, bg, theme, n):
    base = bg.copy()
    d = ImageDraw.Draw(base)
    draw_text(d, (W // 2, 125), CHANNEL, 40, (255, 255, 255, 200), stroke=0)
    draw_text(d, (W // 2, 250), "이거 찾을 수 있어요?", 92, (255, 255, 255))
    draw_text(d, (W // 2, 380), "마지막 3단계 문제", 58, theme[2], stroke=6)
    d.rounded_rectangle((W // 2 - 210, 455, W // 2 + 210, 545), radius=45, fill=(0, 0, 0, 150))
    draw_text(d, (W // 2, 500), "3단계 · 극악", 50, (255, 255, 255), stroke=0)
    base.alpha_composite(grid, (GRID_X, GRID_Y))
    draw_grid_labels(ImageDraw.Draw(base), n)
    for f in range(max(1, int(HOOK * FPS))):
        im = base.copy()
        d = ImageDraw.Draw(im)
        pulse = 1 + 0.06 * math.sin(f / FPS * 2 * math.pi * 2)
        draw_text(d, (W // 2, GRID_Y + GRID_SIZE + 160), "1단계부터 도전!", int(84 * pulse), (255, 230, 60))
        yield im


def pick_quiz(date):
    """최근 60일 저녁 쇼츠에 나온 문제는 피한다. 날짜 시드라 다시 만들어도 같은 문제."""
    from quiz_pool import QUIZ
    recent = [tuple(m["bonus"]) for m in recent_meta(date, days=60) if m.get("bonus")]  # 어제가 맨 앞
    pool = [q for q in QUIZ if tuple(q) not in set(recent)]
    if not pool:  # 12/7: 36문제를 다 써서 12/4 문제가 사흘 만에 또 나옴 → 가장 오래전에 쓴 문제들 중에서 고른다
        age = {q: recent.index(q) for q in reversed(recent)}
        pool = sorted(QUIZ, key=lambda q: -age.get(tuple(q), 999))[:8]
    return list(random.Random(f"quiz-{date}").choice(pool))


def fit_text(text, size, width):
    while size > 40 and ko_font(size).getlength(text) > width:
        size -= 4
    return size


def make_bonus_frames(quiz, bg, theme):
    top, expr, answer = quiz
    base = bg.copy()
    d = ImageDraw.Draw(base)
    draw_text(d, (W // 2, 125), CHANNEL, 40, (255, 255, 255, 200), stroke=0)
    draw_text(d, (W // 2, 230), "보너스 퀴즈!", 92, (255, 255, 255))
    draw_text(d, (W // 2, 360), "3초 안에 맞혀 보세요", 58, theme[2], stroke=6)
    d.rounded_rectangle((W // 2 - 210, 455, W // 2 + 210, 545), radius=45, fill=(0, 0, 0, 150))
    draw_text(d, (W // 2, 500), "BONUS QUIZ", 50, (255, 255, 255), stroke=0)
    d.rounded_rectangle((GRID_X, GRID_Y, GRID_X + GRID_SIZE, GRID_Y + GRID_SIZE), radius=40, fill=(245, 245, 250))
    ink = (38, 40, 64)
    mid, cx = GRID_Y + GRID_SIZE // 2, GRID_X + GRID_SIZE // 2
    if top:
        ts = fit_text(top, 72, GRID_SIZE - 80)
        d.text((cx, mid - 120), top, font=ko_font(ts), fill=ink, anchor="mm", stroke_width=ts // 30, stroke_fill=ink)
    ey = mid + (60 if top else 0)
    size = fit_text(expr.replace("?", answer), 150, GRID_SIZE - 140)

    def card(shown, color):
        im = base.copy()
        dd = ImageDraw.Draw(im)
        left, _, right = expr.partition("?")
        font = ko_font(size)
        x = cx - font.getlength(left + shown + right) / 2
        for part, col in ((left, ink), (shown, color), (right, ink)):
            dd.text((x, ey), part, font=font, fill=col, anchor="lm", stroke_width=size // 45, stroke_fill=col)
            x += font.getlength(part)
        return im

    asking = card("?", (230, 60, 60))
    bar_y = GRID_Y + GRID_SIZE + 70
    for f in range(int(BONUS_SHOW * FPS)):
        t = f / FPS
        im = asking.copy()
        d = ImageDraw.Draw(im)
        frac = 1 - t / BONUS_SHOW
        d.rounded_rectangle((GRID_X, bar_y, GRID_X + GRID_SIZE, bar_y + 36), radius=18, fill=(0, 0, 0, 120))
        if frac > 0:
            col = theme[2] if frac > 0.3 else (255, 70, 70)
            d.rounded_rectangle((GRID_X, bar_y, GRID_X + max(36, int(GRID_SIZE * frac)), bar_y + 36),
                                radius=18, fill=col)
        pop = 1 + 0.25 * max(0, 1 - (t % 1) * 4)
        draw_text(d, (W // 2, bar_y + 150), str(math.ceil(BONUS_SHOW - t)), int(110 * pop), (255, 255, 255))
        yield im
    shown = card(answer, (220, 40, 40))
    d = ImageDraw.Draw(shown)
    draw_text(d, (W // 2, bar_y + 150), "정답!", 110, (255, 230, 60))
    for _ in range(int(BONUS_REVEAL * FPS)):
        yield shown


def draw_subscribe(d, theme, y):
    """12/1(7주차 결정 1): 화면에 구독 요청이 한 번도 없었다(research/2026-11-18·11-29.md). 끝 화면에 한 번만 둔다."""
    # 12/14 판정: 1,000회당 0.55명(비교군의 1.9배, 기준 1.0 미달) → 문구를 '친구에게 + 구독 보상'으로 바꿔 2주 더(research/2026-12-10.md)
    d.rounded_rectangle((W // 2 - 460, y - 20, W // 2 + 460, y + 250), radius=40, fill=(0, 0, 0, 150))
    draw_text(d, (W // 2, y + 50), "친구한테도 보내 보세요", 68, theme[2], stroke=6)
    draw_text(d, (W // 2, y + 150), "구독하면 내일은 더 어렵게!", 68, (255, 255, 255), stroke=6)
    draw_text(d, (W // 2, y + 310), f"{CHANNEL} {HANDLE}", 46, (255, 255, 255), stroke=0)


def make_outro_frames(bg, theme):
    base = bg.copy()
    d = ImageDraw.Draw(base)
    draw_text(d, (W // 2, 700), "몇 단계까지 찾았어요?", 92, (255, 255, 255))
    draw_text(d, (W // 2, 820), "댓글로 알려주세요", 60, (255, 255, 255), stroke=5)
    draw_subscribe(d, theme, 1010)
    for _ in range(int(OUTRO * FPS)):
        yield base


# ---------- 사운드 (직접 합성, 저작권 걱정 없음) ----------

def whoosh(dur=0.35, vol=0.18):
    """12/7: 판 등장 효과음 — 높아지는 소리 + 옅은 잡음."""
    t = np.arange(int(SR * dur)) / SR
    f = 300 + 1500 * (t / dur) ** 2
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5 + np.random.default_rng(7).normal(0, 0.3, len(t))
    env = np.sin(np.pi * t / dur) ** 2
    return vol * s * env


def tone(freq, dur, decay, vol):
    t = np.arange(int(SR * dur)) / SR
    return vol * np.sin(2 * np.pi * freq * t) * np.exp(-t * decay)


def make_audio(total, n_rounds, path, bonus=False, date="2026-01-01"):
    import music
    a = music.bed(total, date, "evening")  # 11/17: 날짜마다 다른 배경 곡 (music.py)

    def add(sig, at):
        i = int(at * SR)
        a[i:i + len(sig)] += sig[: len(a) - i]

    add(tone(523.3, 0.3, 8, 0.3) + tone(784.0, 0.3, 8, 0.2), 0.0)  # 첫 화면 알림음
    t0 = HOOK
    for _ in range(n_rounds):
        add(whoosh(), t0)  # 12/7: 판이 튀어나올 때
        for s in range(int(ROUND_SHOW)):
            hi = s >= int(ROUND_SHOW) - 3
            add(tone(1500 if hi else 1000, 0.08, 40, 0.35), t0 + s)
            if hi:  # 마지막 3초는 반 박자마다 째깍
                add(tone(1500, 0.06, 45, 0.25), t0 + s + 0.5)
        ding = tone(880, 0.8, 5, 0.35) + tone(1320, 0.8, 6, 0.2)
        add(ding, t0 + ROUND_SHOW)
        t0 += ROUND_SHOW + ROUND_REVEAL
    if bonus:
        for s in range(int(BONUS_SHOW)):
            add(tone(1500 if s == int(BONUS_SHOW) - 1 else 1000, 0.08, 40, 0.35), t0 + s)
        add(tone(880, 0.8, 5, 0.35) + tone(1320, 0.8, 6, 0.2), t0 + BONUS_SHOW)
        t0 += BONUS_SHOW + BONUS_REVEAL
    add(tone(660, 0.5, 4, 0.3) + tone(990, 0.5, 4, 0.2), t0)
    a = np.clip(a, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((a * 32767).astype(np.int16).tobytes())


# ---------- 메타데이터 ----------

def recent_meta(date, days=14):
    """지난 영상들의 metadata, 어제가 맨 앞."""
    day = datetime.strptime(date, "%Y-%m-%d")
    out = []
    for k in range(1, days + 1):
        f = OUT_DIR / (day - timedelta(days=k)).strftime("%Y-%m-%d") / "metadata.json"
        if f.exists():
            out.append(json.loads(f.read_text()))
    return out


def recent_titles(date, days=14):
    return {m["title"] for m in recent_meta(date, days)}


def loc_prefix(L, kind):
    return L.get("prefixes", {}).get(kind, L["prefix"])


def loc_tags(L, kind):
    """설명란 해시태그. 이모지 문제일 때만 #emoji 같은 태그를 앞에 붙인다 (숫자·색깔 문제에 붙이면 엉뚱한 태그가 된다)."""
    return ["#shorts"] + (L.get("emoji_tags", []) if kind in ("emoji", "mirror", "art") else []) + L["tags"]


def utf16_len(s):
    return len(s.encode("utf-16-le")) // 2


def make_metadata(rng, date, rounds):
    last = rounds[-1]
    if last["kind"] == "color":
        name = next(c for limit, c in COLOR_NAMES if last["hue"] < limit) + " " + SHAPE_KO[last.get("shape", "square")]
    elif last["kind"] == "icon":
        name = ICON_NAMES.get(last["pair"].split("|")[0], "그림")
    else:
        name = NAMES.get(last["pair"][0], "그림")
    hook = "【다른 하나 찾기】 " + HOOKS[last["kind"]].strip().format(
        name=name, n=last["n"] ** 2, e="" if last["kind"] == "icon" else (last["pair"] or "")[:1])
    # 최근 영상과 제목이 똑같으면 '찍어 낸 영상'처럼 보이므로 겹치지 않는 꼬리말을 고른다.
    # 11/5: 같은 유형(색깔)끼리는 소재 이름만 다르고 꼬리말이 같으면 사실상 같은 제목이다
    # (10/29 '초록 49칸 …다들 멈춰요' → 11/4 '청록 49칸 …다들 멈춰요', 11/4 영상은 조회 3회에서 멈춤).
    # 그래서 최근 14일 같은 유형 영상이 쓴 꼬리말도 피한다.
    seen = recent_titles(date)
    recent = recent_meta(date)
    same_kind = [m for m in recent if m["rounds"][-1]["kind"] == last["kind"]]
    used_tails = {t for m in same_kind for t in TAILS if f"| {t}" in m["title"]}
    tails = [t for t in TAILS if f"{hook} | {t} #shorts"[:100] not in seen and t not in used_tails]
    title = f"{hook} | {rng.choice(tails or TAILS)}"
    desc = "\n".join([
        "5초 안에 다른 하나를 찾아보세요! 단계가 올라갈수록 어려워집니다 🔍",
        "몇 단계까지 찾았는지, 어디 숨어 있었는지 댓글로 남겨주세요 👇",
        f"{CHANNEL}에서 매일 새로운 눈썰미 테스트가 올라옵니다. 구독하고 매일 도전하세요!",
        "",
        "Find the odd one out in 5 seconds! How far can you get?",
        "",
        " ".join(HASHTAGS),
    ])
    e = (last["pair"] or "")[:1] if last["kind"] in ("emoji", "mirror") else ""
    tail_i = rng.randrange(4)  # 언어마다 같은 꼬리말을 써서 뜻을 맞춘다
    localizations = {}
    for lang, L in LOCALES.items():
        hook_l = L["hooks"][last["kind"]].format(n=last["n"] ** 2, e=e)
        # 유튜브 제목 한도 100자. 이모지는 두 글자로 세므로 utf16_len으로 재고 여유를 3자 둔다
        # (11/5: 90자로 자르면 대부분 언어에서 꼬리말이 빠져 같은 유형 영상의 번역 제목이 매번 똑같아졌다)
        tails = [L["tails"][tail_i]] + sorted(L["tails"], key=len)
        pre = loc_prefix(L, last["kind"])
        # 번역 제목도 최근 14일 같은 유형 영상과 똑같지 않게 (11/5: 색깔 3편의 영어 제목이 글자 하나까지 같았다)
        seen_l = {m.get("localizations", {}).get(lang, {}).get("title") for m in same_kind}
        cands = [t for t in (f"{pre} {hook_l} | {tail} #shorts" for tail in tails) if utf16_len(t) <= 97]
        title_l = next((t for t in cands if t not in seen_l), cands[0] if cands else f"{pre} {hook_l} #shorts")
        localizations[lang] = {
            "title": title_l,
            "description": "\n".join(L["desc"] + ["", " ".join(loc_tags(L, last["kind"]))]),
        }
    return {
        "date": date,
        "title": f"{title} #shorts"[:100],
        "description": desc,
        "defaultLanguage": "ko",
        "localizations": localizations,
        "tags": [h.lstrip("#") for h in HASHTAGS] + ["눈썰미", "숨은그림찾기", "odd one out"],
        "categoryId": "24",  # Entertainment
        "madeForKids": False,
        "containsSyntheticMedia": False,  # 실사처럼 보이는 합성물이 아니라 표시 대상 아님
        "style": rounds[0]["style"],
        "rounds": [{"kind": r["kind"], "pair": r["pair"], "grid": r["n"],
                    "answer_row": r["answer"] // r["n"] + 1, "answer_col": r["answer"] % r["n"] + 1,
                    **({"shape": r["shape"]} if "shape" in r else {})}
                   for r in rounds],
    }


def is_find3_day(date):
    """11/23부터 하루걸러 '3개 다 찾기'. 11/23(월)이 첫날.
    12/7 판정: 20시 이후 3개 찾기 중앙 874회 vs 3단계 약 1,000회, 막힌 편 2개(335·461) → 3단계보다 못해
    주 1회(목요일)로 줄인다. 매일 같은 틀만 쓰면 막히던 일(11/19~21)을 피하려고 완전히 없애지는 않는다."""
    day = datetime.strptime(date, "%Y-%m-%d")
    if day >= datetime(2026, 12, 7):
        return day.weekday() == 3
    d = day.toordinal()
    return d >= datetime(2026, 11, 23).toordinal() and (d - datetime(2026, 11, 23).toordinal()) % 2 == 0


def main():
    ap = argparse.ArgumentParser()
    kst_today = datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d")
    ap.add_argument("--date", default=kst_today)
    ap.add_argument("--force", action="store_true", help="이미 올린 날짜도 다시 만든다 (올린 영상은 그대로)")
    args = ap.parse_args()

    # 올린 기록(videoId)을 덮어쓰면 자동 업로드가 같은 날 영상을 또 올린다
    old_meta = OUT_DIR / args.date / "metadata.json"
    uploaded = {k: v for k, v in json.loads(old_meta.read_text()).items()
                if k in ("videoId", "publishAt", "uploadedBy")} if old_meta.exists() else {}
    if uploaded.get("videoId") and not args.force:
        raise SystemExit(f"{args.date} 영상은 이미 올렸습니다 ({uploaded['videoId']}). 다시 만들려면 --force")

    # 12/23 채널 주인: '다른 것 하나 찾기'를 대신할 메인 → 12/24부터 '글자가 틀린 이름 3개' (make_names.py). 되돌리려면 이 네 줄만 빼면 된다
    if CHN.CH == "ko" and args.date >= "2026-12-24":
        import make_names
        make_names.main(args.date, uploaded)
        return

    rng = random.Random(f"nunsseulmi-{CHN.SEED}{args.date}")
    history = json.loads(HISTORY.read_text()) if HISTORY.exists() else {}
    used = {p for d, ps in history.items() if d != args.date for p in ps}

    sib = ROOT / f"output_one{CHN.SUFFIX}" / args.date / "metadata.json"
    sibling = json.loads(sib.read_text()) if sib.exists() else None
    if sibling and sibling.get("format") in ("spin", "scene"):
        sibling = None  # 착시 편은 겹칠 그림이 없다
    rounds = build_rounds(rng, used, recent_meta(args.date, days=4), style_for(args.date), sibling,
                          color_hist=recent_meta(args.date, days=21))
    # 6주차 결정(11/23): 저녁 쇼츠 하루걸러 '다른 3개 다 찾기' 형식 (make_find3.py)
    if is_find3_day(args.date):
        import make_find3
        make_find3.build(args, rng, rounds, uploaded, history)
        return
    # 날짜 순서대로 돌려서 연속된 이틀이 같은 색이 되지 않게 한다
    theme = THEMES[datetime.strptime(args.date, "%Y-%m-%d").toordinal() % len(THEMES)]
    bg = background(theme)

    out = OUT_DIR / args.date
    out.mkdir(parents=True, exist_ok=True)
    quiz = pick_quiz(args.date)
    total = HOOK + len(rounds) * (ROUND_SHOW + ROUND_REVEAL) + BONUS_SHOW + BONUS_REVEAL + OUTRO
    wav = out / "audio.wav"
    make_audio(total, len(rounds), wav, bonus=True, date=args.date)

    mp4 = out / "short.mp4"
    proc = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(mp4),
    ], stdin=subprocess.PIPE)

    # 첫 화면에 3단계 그리드가 필요하므로 그리드를 먼저 모두 그린다 (rng 사용 순서는 그대로)
    grids = [render_grid(r, rng) for r in rounds]
    for k, frame in enumerate(make_hook_frames(grids[-1][0], bg, theme, rounds[-1]["n"])):
        if k == 0:  # 표지: 3단계 문제 화면(정답 장면이 표지가 되지 않게). 11/14부터 영상에는 넣지 않는다
            frame.convert("RGB").save(out / "cover.jpg", quality=90)
        if HOOK:
            proc.stdin.write(frame.convert("RGB").tobytes())

    preview = None
    for r, (grid, ans) in zip(rounds, grids):
        for k, frame in enumerate(make_round_frames(r, grid, ans, bg, theme)):
            rgb = frame.convert("RGB")
            if preview is None and r is rounds[-1] and k == 0:
                preview = rgb
            proc.stdin.write(rgb.tobytes())
    for frame in make_bonus_frames(quiz, bg, theme):
        proc.stdin.write(frame.convert("RGB").tobytes())
    for frame in make_outro_frames(bg, theme):
        proc.stdin.write(frame.convert("RGB").tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg 인코딩 실패")
    wav.unlink()
    preview.save(out / "preview.png")

    meta = CHN.localize_default(make_metadata(rng, args.date, rounds)) | {"bonus": quiz} | uploaded
    (out / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    # 손 업로드 기간에 스튜디오에 붙여 넣기 쉬운 형태
    lines = [f"{args.date[5:].replace('-', '/')} 쇼츠 · 언어별 제목과 설명",
             "업로드를 마친 뒤 스튜디오 왼쪽 '자막' → 이 영상 → 언어 추가 → 그 줄의 '제목 및 설명' 칸 '추가'"
             "(옆 '자막' 칸 말고) → 붙여 넣고 '게시'", ""]
    for lang, loc in meta["localizations"].items():
        lines += [f"■ {LOCALES[lang]['label']} ({lang})", "[제목]", loc["title"], "[설명]", loc["description"], ""]
    (out / "translations.txt").write_text("\n".join(lines))
    history[args.date] = [r["pair"] for r in rounds if r["pair"]]
    HISTORY.write_text(json.dumps(dict(sorted(history.items())), ensure_ascii=False, indent=1))
    print(f"완료: {mp4} ({total:.1f}초)  제목: {meta['title']}")


if __name__ == "__main__":
    main()
