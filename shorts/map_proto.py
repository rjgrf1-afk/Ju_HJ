"""견본: '지도에서 위치가 틀린 산 3개' (아직 일과에 쓰지 않음, research/2027-01-02.md).
지도: assets/map/korea.json = Natural Earth 1:10m 시·도 경계에서 한국만 잘라 냄(퍼블릭 도메인, 표시 의무 없음).
- 자리는 산 정상 부근 좌표. 틀린 3개는 서로 자리를 바꾼다. 전남·광주는 2026-07 통합이라 경계 없이 한 덩어리로 칠한다.
- 독도·울릉도는 원본에 없거나 너무 작아 직접 점으로 그린다(반드시 넣을 것).
    python3 shorts/map_proto.py <출력 폴더>"""
import json, math, sys
from pathlib import Path
from PIL import Image, ImageDraw
import make_short as S

K = json.loads((Path(__file__).parent / "assets/map/korea.json").read_text())
MT = {"설악산": (38.12, 128.47), "북한산": (37.66, 126.98), "치악산": (37.37, 128.05), "속리산": (36.54, 127.87), "주왕산": (36.40, 129.17),
      "내장산": (35.48, 126.89), "지리산": (35.34, 127.73), "월출산": (34.77, 126.70), "한라산": (33.36, 126.53)}
COL = {"강원도": "#BFE3C0", "경기도": "#F9D9A8", "충청남도": "#F6C1B5", "충청북도": "#D9C8EE", "전라북도": "#FBE69A", "전라남도": "#B9DDF2", "경상북도": "#F5CBA0", "경상남도": "#C9E7B0", "제주특별자치도": "#F9D9A8"}
IN = {"서울특별시": "경기도", "인천광역시": "경기도", "대전광역시": "충청남도", "세종특별자치시": "충청남도", "광주광역시": "전라남도", "부산광역시": "경상남도", "울산광역시": "경상남도", "대구광역시": "경상북도"}
X0, Y0, W, H = 70, 430, 940, 1060
LON, LAT = (125.9, 131.05), (33.02, 38.68); C = math.cos(math.radians(36)); Z = min(W / ((LON[1] - LON[0]) * C), H / (LAT[1] - LAT[0]))
xy = lambda la, lo: (X0 + (W - (LON[1] - LON[0]) * C * Z) / 2 + (lo - LON[0]) * C * Z, Y0 + (LAT[1] - la) * Z)


def board(swap, answer=()):
    im = Image.new("RGB", (S.W, S.H), "#123A5C"); q = 2; big = Image.new("RGB", (S.W * q, S.H * q), "#123A5C"); d = ImageDraw.Draw(big)
    d.rounded_rectangle([30 * q, 405 * q, 1050 * q, 1520 * q], 36 * q, fill="#8CC7E8")
    for n, rings in K.items():
        col = COL[IN.get(n, n)]
        for r in rings:
            p = [tuple(v * q for v in xy(la, lo)) for lo, la in r]
            if len(p) > 2: d.polygon(p, fill=col, outline=col)
    for n, rings in K.items():  # 도 경계(광역시는 도 안에 묻는다)
        if n in IN: continue
        for r in rings: p = [tuple(v * q for v in xy(la, lo)) for lo, la in r]; d.line(p + p[:1], fill="#FFFFFF", width=4 * q)
    im = big.resize((S.W, S.H), Image.LANCZOS); d = ImageDraw.Draw(im)
    S.draw_text(d, (S.W // 2, 105), S.CHANNEL, 40, (255, 255, 255), stroke=0); S.draw_text(d, (S.W // 2, 215), "자리가 틀린 산 3개!", 100, (255, 255, 255)); S.draw_text(d, (S.W // 2, 340), "우리나라 산 지도에서 엉뚱한 곳에 있는 산은?", 46, (255, 214, 0), stroke=6)
    x, y = xy(37.50, 130.87); d.text((x, y - 34), "울릉도", font=S.ko_font(26), fill="#1D4B6E", anchor="mm")
    bx, by = 905, 760; d.rounded_rectangle([bx, by, bx + 120, by + 92], 14, fill="#A9D6EE", outline="#FFFFFF", width=3)  # 독도는 더 동쪽이라 작은 칸에 따로
    for ex, ey in ((48, 30), (68, 36)): d.ellipse([bx + ex - 7, by + ey - 7, bx + ex + 7, by + ey + 7], fill="#F5CBA0", outline="#FFFFFF", width=2)
    d.text((bx + 60, by + 68), "독도", font=S.ko_font(26), fill="#1D4B6E", anchor="mm")
    for n, pos in MT.items():
        at = swap.get(n, n); x, y = xy(*MT[at]); bad = n in answer; f = S.ko_font(40); w = d.textlength(n, font=f) / 2 + 16
        d.rounded_rectangle([x - w, y - 30, x + w, y + 30], 18, fill="#FFE86B" if bad else "#FFFFFF", outline="#E62828" if bad else "#1B2030", width=6 if bad else 3); d.text((x, y), n, font=f, fill="#E62828" if bad else "#1B2030", anchor="mm")
    return im


if __name__ == "__main__":
    o = Path(sys.argv[1]); o.mkdir(parents=True, exist_ok=True); sw = {"내장산": "주왕산", "주왕산": "속리산", "속리산": "내장산"}
    a, b = board(sw), board(sw, tuple(sw)); c = Image.new("RGB", (S.W * 2, S.H)); c.paste(a, (0, 0)); c.paste(b, (S.W, 0)); c.resize((S.W, S.H // 2)).save(o / "map.png")
