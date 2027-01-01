"""낮 12시 '지명 가짜 찾기' 11초 쇼츠 (12/14 9주차 결정 2, 한국 채널 화·금).

근거: research/2026-12-13.md — '60대부터 두뇌퀴즈'가 같은 '가짜 하나 찾기' 틀에 지식(지명)을 얹어
개설 6주 만에 구독 1만(1,000회당 약 1명, 우리의 약 4배). 우리 격자·정답 확대 연출을 그대로 쓰고 칸에 지명을 넣는다.

정답이 틀리면 치명적이라 자료는 아래 표 하나에만 둔다(2026년 12월 행정구역 기준, 직접 대조함).
- 경기도의 시 28개, 서울의 구 25개
- 가짜 후보는 다른 시·도에만 있는 이름이다(같은 이름이 경기도·서울에 없는지 assert로 확인).

결과: shorts/output_one/<날짜>/ (format "place")
"""
import json
import re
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
        # 12/14 오후 연구: 헷갈리는 가짜(경기도와 맞닿은 시, '일산시'처럼 있을 법한 이름)가 댓글을 5배 부른다(research/2026-12-14.md)
        "fakes": {"당진시": "충청남도", "천안시": "충청남도", "아산시": "충청남도",
                  "원주시": "강원특별자치도", "춘천시": "강원특별자치도", "충주시": "충청북도",
                  "일산시": "없는 시 · 고양시 일산구", "분당시": "없는 시 · 성남시 분당구"},
        "q": "경기도에 없는 시 하나", "sub": "경기도 시 15개 + 가짜 1개",
        "title": "경기도에 없는 시 하나, 찾으면 지리 박사 🗺️",
    },
    "seoul": {
        "members": [g + "구" for g in SEOUL_GU],
        # 서울에 같은 이름의 구가 없는 다른 광역시의 구
        "fakes": {"분당구": "경기 성남시", "수지구": "경기 용인시", "일산동구": "경기 고양시", "덕양구": "경기 고양시",
                  "만안구": "경기 안양시", "기흥구": "경기 용인시", "해운대구": "부산", "부평구": "인천", "수성구": "대구"},
        "q": "서울에 없는 구 하나", "sub": "서울 구 15개 + 가짜 1개",
        "title": "서울에 없는 구 하나, 찾으면 서울 박사 🏙️",
    },
}
# 12/17 채널 주인 '지명 같은 건 좋다, 다른 콘텐츠로 늘려 봐' → 맞춤법 가짜 찾기 (research/2026-12-16.md)
# 틀린 말 → 바른 말. 표준 표기가 하나뿐인 것만(복수 표준어·뜻이 다른 낱말이 되는 것 제외: 바램·우뢰·금슬 등 뺌)
SPELLING = {"설겆이": "설거지", "몇일": "며칠", "금새": "금세", "눈꼽": "눈곱", "뵈요": "봬요", "오랫만": "오랜만",
            "웬지": "왠지", "왠일": "웬일", "역활": "역할", "일부로": "일부러", "구지": "굳이", "깨끗히": "깨끗이",
            "곰곰히": "곰곰이", "설레이다": "설레다", "갯수": "개수", "떡볶기": "떡볶이", "육계장": "육개장", "찌게": "찌개",
            "배게": "베개", "무릎쓰다": "무릅쓰다", "짜집기": "짜깁기", "통채로": "통째로", "휴계실": "휴게실",
            "잠구다": "잠그다", "담구다": "담그다", "치루다": "치르다", "헤메다": "헤매다", "아뭏든": "아무튼",
            "윗어른": "웃어른", "웃니": "윗니", "쌍동이": "쌍둥이", "닥달": "닦달", "희안하다": "희한하다", "어의없다": "어이없다"}
assert not set(SPELLING) & set(SPELLING.values()) and len(set(SPELLING.values())) == len(SPELLING)
THEMES["spelling"] = {
    "members": list(SPELLING.values()), "fakes": SPELLING, "pairs": True,
    "q": "맞춤법이 틀린 말 하나", "sub": "바른 말 15개 + 틀린 말 1개",
    "title": "틀린 말 하나, 찾으면 국어 박사 ✍️", "head": "틀린 말을 찾아라!",
}

# 12/17 채널 주인 '경기도·서울만 돌리면 질린다' → 도 단위 지명 6곳(4×4) + 세계의 수도 추가.
# 2026년 12월 행정구역 기준. 가짜는 그 도에 같은 이름이 없는 다른 시·도의 시·군(같은 이름이 여러 도에 있는 '고성' 등은 가짜로 쓰지 않음).
def _prov(name, short, sigun, fakes):
    return {"members": sigun, "fakes": fakes, "n": 4,
            "q": f"{name}가 아닌 곳 하나" if name[-1] in "도" else f"{name}이 아닌 곳 하나",
            "sub": f"{short} 시·군 15개 + 가짜 1개", "title": f"{name}에 없는 시·군 하나, 찾으면 지리 박사 🗺️"}


THEMES["busan"] = {"members": [g + "구" for g in ["중", "서", "동", "영도", "부산진", "동래", "남", "북", "해운대", "사하",
                                                 "금정", "강서", "연제", "수영", "사상"]] + ["기장군"],
                   "fakes": {"수성구": "대구", "달서구": "대구", "부평구": "인천", "유성구": "대전", "광산구": "광주", "울주군": "울산", "달성군": "대구",
                             "연수구": "인천", "계양구": "인천", "미추홀구": "인천", "남동구": "인천"},
                   "n": 4, "q": "부산에 없는 구·군 하나", "sub": "부산 구·군 15개 + 가짜 1개", "title": "부산에 없는 구·군 하나, 찾으면 부산 박사 🌊"}
THEMES["chungnam"] = _prov("충청남도", "충남", [c + "시" for c in ["천안", "공주", "보령", "아산", "서산", "논산", "계룡", "당진"]]
                           + [g + "군" for g in ["금산", "부여", "서천", "청양", "홍성", "예산", "태안"]],
                           {"진천군": "충청북도", "옥천군": "충청북도", "청주시": "충청북도", "무주군": "전북특별자치도", "세종시": "세종특별자치시"})
THEMES["gangwon"] = _prov("강원도", "강원", [c + "시" for c in ["춘천", "원주", "강릉", "동해", "태백", "속초", "삼척"]]
                          + [g + "군" for g in ["홍천", "횡성", "영월", "평창", "정선", "철원", "화천", "양구", "인제", "고성", "양양"]],
                          {"가평군": "경기도", "연천군": "경기도", "포천시": "경기도", "단양군": "충청북도", "울진군": "경상북도"})
THEMES["gyeongbuk"] = _prov("경상북도", "경북", [c + "시" for c in ["포항", "경주", "김천", "안동", "구미", "영주", "영천", "상주", "문경", "경산"]]
                            + [g + "군" for g in ["의성", "청송", "영양", "영덕", "청도", "고령", "성주", "칠곡", "예천", "봉화", "울진", "울릉"]],
                            {"창녕군": "경상남도", "거창군": "경상남도", "단양군": "충청북도", "영동군": "충청북도", "군위군": "대구 (2023년부터)"})
THEMES["jeonnam"] = _prov("전라남도", "전남", [c + "시" for c in ["목포", "여수", "순천", "나주", "광양"]]
                          + [g + "군" for g in ["담양", "곡성", "구례", "고흥", "보성", "화순", "장흥", "강진", "해남", "영암", "무안",
                                               "함평", "영광", "장성", "완도", "진도", "신안"]],
                          {"남원시": "전북특별자치도", "고창군": "전북특별자치도", "순창군": "전북특별자치도", "하동군": "경상남도", "남해군": "경상남도"})
THEMES["gyeongnam"] = _prov("경상남도", "경남", [c + "시" for c in ["창원", "진주", "통영", "사천", "김해", "밀양", "거제", "양산"]]
                            + [g + "군" for g in ["의령", "함안", "창녕", "고성", "남해", "하동", "산청", "함양", "거창", "합천"]],
                            {"구례군": "전라남도", "고령군": "경상북도", "성주군": "경상북도", "기장군": "부산", "울주군": "울산",
                             "남원시": "전북특별자치도", "장수군": "전북특별자치도", "무주군": "전북특별자치도"})
# 세계의 수도: 수도 이전 중이거나 논란 있는 곳(자카르타·베른·암스테르담·워싱턴 표기 등)은 뺌
# 12/17 채널 주인 '수도 어려워, 나라이름-수도 매칭식으로' → 칸마다 '나라 / 수도' 짝, 틀린 짝 1개, 3×3.
# 수도 이전 중이거나 논란 있는 곳(인도네시아·스위스·네덜란드 등)은 뺌. 틀린 짝은 그 나라에서 가장 유명한 '수도 아닌' 도시.
CAPITALS = {"한국": "서울", "일본": "도쿄", "중국": "베이징", "프랑스": "파리", "영국": "런던", "이탈리아": "로마",
            "스페인": "마드리드", "독일": "베를린", "러시아": "모스크바", "이집트": "카이로", "태국": "방콕", "베트남": "하노이",
            "필리핀": "마닐라", "인도": "뉴델리", "캐나다": "오타와", "호주": "캔버라", "그리스": "아테네", "포르투갈": "리스본",
            "오스트리아": "빈", "체코": "프라하", "폴란드": "바르샤바", "스웨덴": "스톡홀름", "노르웨이": "오슬로", "핀란드": "헬싱키",
            "튀르키예": "앙카라", "케냐": "나이로비", "페루": "리마", "벨기에": "브뤼셀", "덴마크": "코펜하겐", "쿠바": "하바나",
            "뉴질랜드": "웰링턴", "몽골": "울란바토르", "모로코": "라바트", "파키스탄": "이슬라마바드"}
WRONG = {"호주": "시드니", "튀르키예": "이스탄불", "캐나다": "토론토", "중국": "상하이", "일본": "오사카", "인도": "뭄바이",
         "베트남": "호찌민", "스페인": "바르셀로나", "이탈리아": "밀라노", "뉴질랜드": "오클랜드", "모로코": "카사블랑카",
         "파키스탄": "카라치", "독일": "프랑크푸르트", "러시아": "상트페테르부르크"}
assert all(CAPITALS[k] != v for k, v in WRONG.items())
THEMES["capital"] = {"members": [f"{k}\n{v}" for k, v in CAPITALS.items()],
                     "fakes": {f"{k}\n{v}": f"{k} 수도는 {CAPITALS[k]}" for k, v in WRONG.items()},
                     "same_country": True, "n": 3,
                     "q": "나라와 수도가 틀린 짝 하나", "sub": "맞는 짝 8개 + 틀린 짝 1개", "head": "틀린 짝을 찾아라!",
                     "title": "나라와 수도, 틀린 짝 하나 찾으면 세계 박사 🌏"}

# 2026-07-01 광주·전남이 '전남광주통합특별시'로 통합돼 전라남도·광주광역시 이름이 없어짐(경향신문·뉴시스) → 이 지역이 들어간 테마·가짜·정답 줄은 쓰지 않는다.
# 대구·경북, 대전·충남은 통합되지 않음: 특별법이 2026-02 국회 법사위에서 보류됐고, 2026년 12월에도 '이철우 경북도지사'(12/22 도정성과 발표)·
# '박수현 충남도지사'(12/3 예산 회견)로 보도됨 → 12/30 되살림(research/2026-12-30.md). 행정구역 변동은 매주 월요일 다시 확인.
UNVERIFIED = ("전라남도", "광주")
for _k in list(THEMES):
    THEMES[_k]["fakes"] = {f: w for f, w in THEMES[_k]["fakes"].items() if not any(u in w for u in UNVERIFIED)}

for th in THEMES.values():
    assert not set(th["fakes"]) & set(th["members"]), "가짜 후보가 진짜 목록에 있음"
    assert len(th["members"]) >= th.get("n", 5) ** 2 - 1


def josa(word):
    """받침 있으면 '은', 없으면 '는'."""
    c = word[-1]
    return "은" if "가" <= c <= "힣" and (ord(c) - 0xAC00) % 28 else "는"

SPELL_TITLES = ["가짜 1개 찾으면 국어 박사, 맞춤법이 틀린 말은? ✍️", "매일 쓰는 말 16개, 혼자 맞춤법이 틀린 것은? ✍️",
                "바른 말 사이에 숨은 틀린 말은? 찾으면 맞춤법 박사 ✍️", "헷갈리는 맞춤법 16개, 딱 하나 틀린 말은? ✍️"]


def spell_title(date):
    """맞춤법 편은 1주일에 두 번쯤이라 제목 앞부분이 계속 같아진다(12/24·12/28) → 가장 오래 안 쓴 제목으로(거의 같은 제목은 덜 퍼짐, research/2026-11-05.md)."""
    past = [m["title"] for m in O.recent_one_all(date, 60)]  # 어제가 맨 앞
    return max(SPELL_TITLES, key=lambda h: next((i for i, t in enumerate(past) if t.startswith(h)), 999))


def question_title(t, theme):
    """12/21 주간 결정: 지식형 제목을 질문형으로('가짜 1개 찾으면 지리 박사, 경기도에 없는 시는?').
    근거 research/2026-12-19.md — 비교 채널에서 '…는?' 질문 제목 편당 3.2만 vs 0.6만, '박사' 4.7만 vs 2.5만."""
    if theme == "spelling":
        return "가짜 1개 찾으면 국어 박사, 맞춤법이 틀린 말은? ✍️"
    if theme == "capital":
        return "틀린 짝 1개 찾으면 세계 박사, 수도가 아닌 곳은? 🌏"
    m = re.match(r"(.+?) 하나, 찾으면 (\S+ 박사) (\S+)$", t)
    if not m:
        return t
    last = m.group(1)[-1]
    eun = "은" if "가" <= last <= "힣" and (ord(last) - 0xAC00) % 28 else "는"
    return f"가짜 1개 찾으면 {m.group(2)}, {m.group(1)}{eun}? {m.group(3)}"


TAILS = ["8초 안에 찾으면 상위 1%", "한 번에 찾으면 상위 1%", "점심시간 두뇌 테스트", "가족과 함께 풀어 보세요"]
N = 4  # 12/17 채널 주인 '5×5는 헷갈린다' → 기본 4×4 (나라-수도는 3×3)


def place_img(text, size):
    """칸 하나에 지명을 크게. 글자 수에 맞춰 크기를 줄인다. '나라\n수도'는 두 줄(나라는 작게)."""
    im = Image.new("RGBA", (240, 240), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if "\n" in text:
        top, bot = text.split("\n")
        d.text((120, 78), top, font=S.ko_font(min(44, int(220 / len(top)))), fill=(110, 115, 140), anchor="mm")
        f = S.ko_font(min(66, int(230 / len(bot))))
        d.text((120, 150), bot, font=f, fill=S.ICON_COLOR, anchor="mm", stroke_width=2, stroke_fill=S.ICON_COLOR)
    else:
        font = S.ko_font({1: 86, 2: 86, 3: 76, 4: 60}.get(len(text), 50))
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


ROTATION = ["place", "ox", "spelling", "place", "ox", "spelling"]  # 12/17: 지명·O/X·맞춤법을 주 2회씩
PLACE_THEMES = ["gyeonggi", "capital", "seoul", "busan", "gangwon", "gyeongnam", "gyeongbuk", "chungnam"]  # 전남은 이름이 없어져 뺌(위 설명)


def pick_theme(date):
    """ROTATION 순서대로 종류를 고르고, 지명은 가장 오래 안 쓴 지역으로. 최근 60일에 쓴 가짜는 다시 쓰지 않는다."""
    past = [m for m in O.recent_one_all(date, 60) if m.get("format") in ("place", "ox")]
    n = len([m for m in past if m["date"] >= "2026-12-18"])  # 12/18부터 순환 시작
    kind = ROTATION[n % len(ROTATION)]
    used = {m["rounds"][0]["fake"] for m in past if m.get("format") == "place"}
    if kind != "place":
        return kind, used
    last = {}
    for m in past:  # 어제가 맨 앞
        if m.get("format") == "place":
            last.setdefault(m["rounds"][0]["theme"], m["date"])
    theme = min(PLACE_THEMES, key=lambda t: (last.get(t, ""), PLACE_THEMES.index(t)))
    return theme, used


def build(rng, date, evening):
    theme, used = pick_theme(date)
    th = THEMES[theme]
    used = used | set((evening or {}).get("fakes", []))  # 같은 날 저녁 '틀린 이름'에 나온 말은 낮 맞춤법에 쓰지 않는다
    fakes = [f for f in th["fakes"] if f not in used] or list(th["fakes"])
    fake = rng.choice(fakes)
    pool = [m for m in th["members"] if not (th.get("pairs") and m == th["fakes"][fake])]  # 바른 짝은 칸에 넣지 않음
    if th.get("same_country"):  # 나라-수도: 틀린 짝의 나라는 다른 칸에 없게
        pool = [m for m in pool if m.split("\n")[0] != fake.split("\n")[0]]
    n = th.get("n", N)
    members = rng.sample(pool, n * n - 1)
    last_eve = (S.recent_meta(date, days=1) or [None])[0]
    past = [(m["rounds"][-1]["answer_row"] - 1, m["rounds"][-1]["answer_col"] - 1, m["rounds"][-1]["grid"])
            for m in [evening, last_eve] if m]
    ans = S.pick_answer(rng, n, past)
    cells = members[:ans] + [fake] + members[ans:]
    return {"kind": "place", "theme": theme, "fake": fake, "where": th["fakes"][fake], "cells": cells,
            "n": n, "answer": ans, "pair": None, "label": th["sub"]}


def header_place(r):
    th = THEMES[r["theme"]]

    def head(base, theme, label):
        d = ImageDraw.Draw(base)
        S.draw_text(d, (S.W // 2, 125), S.CHANNEL, 40, (255, 255, 255, 200), stroke=0)
        S.draw_text(d, (S.W // 2, 230), th.get("head", "가짜 하나를 찾아라!"), 92, (255, 255, 255))
        S.draw_text(d, (S.W // 2, 360), th["q"], 64, theme[2], stroke=6)
        d.rounded_rectangle((S.W // 2 - 270, 455, S.W // 2 + 270, 545), radius=45, fill=(0, 0, 0, 150))
        S.draw_text(d, (S.W // 2, 500), label, 46, (255, 255, 255), stroke=0)
    return head


def make_metadata(rng, date, r):
    th = THEMES[r["theme"]]
    seen = {m["title"] for m in O.recent_one_all(date, 30)}
    head = spell_title(date) if r["theme"] == "spelling" else question_title(th["title"], r["theme"])
    tails = [t for t in TAILS if f"{head} | {t} #shorts" not in seen]
    title = f"{head} | {rng.choice(tails or TAILS)} #shorts"
    spell = r["theme"] == "spelling"
    what = "틀린 맞춤법이" if spell else "다른 지역 이름이"
    desc = [f"{th['sub'].split(' + ')[0]} 사이에 {what} 하나 숨어 있어요. 8초 안에 찾아보세요! 🔍",
            "찾으셨으면 정답 칸(예: B3)을 댓글로 남겨 주세요 👇 가족·친구와 TV로 함께 풀어도 좋아요.",
            f"{S.CHANNEL}에서 매일 낮 12시 지식 퀴즈, 저녁 8시 틀린 이름 찾기가 올라옵니다.",
            "", "#shorts #두뇌퀴즈 " + ("#맞춤법퀴즈 #우리말" if spell else "#지리퀴즈") + " #치매예방 #눈썰미 #두뇌게임"]
    return {
        "date": date, "format": "place", "title": title[:100], "description": "\n".join(desc),
        "defaultLanguage": "ko", "defaultAudioLanguage": "ko",
        "tags": ["두뇌퀴즈", "맞춤법퀴즈" if spell else "지리퀴즈", "치매예방", "눈썰미", "두뇌게임", "상식퀴즈", "가짜찾기"],
        "categoryId": "24", "madeForKids": False, "containsSyntheticMedia": False, "style": "text",
        "rounds": [{"kind": "place", "theme": r["theme"], "fake": r["fake"], "where": r["where"], "grid": r["n"],
                    "cells": r["cells"], "answer_row": r["answer"] // r["n"] + 1, "answer_col": r["answer"] % r["n"] + 1}],
    }


def main(date, force=False):
    out = O.OUT_DIR / date
    old = out / "metadata.json"
    uploaded = {k: v for k, v in json.loads(old.read_text()).items()
                if k in ("videoId", "publishAt", "uploadedBy")} if old.exists() else {}
    if uploaded.get("videoId") and not force:
        raise SystemExit(f"{date} 낮 영상은 이미 올렸습니다 ({uploaded['videoId']}). 다시 만들려면 --force")
    if pick_theme(date)[0] == "ox":  # 12/17: O/X 상식 퀴즈 차례면 make_ox.py로
        import make_ox
        return make_ox.main(date, force)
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
            th = THEMES[r["theme"]]
            if r["theme"] == "spelling":
                line = f"{r['fake']}(×) → {r['where']}(○)"
            elif r["theme"] == "capital":
                line = f"{r['fake'].split(chr(10))[1]}(×) → {r['where']}"
            else:
                line = f"{r['fake']}{josa(r['fake'])} {r['where']}"
            S.draw_text(d, (S.W // 2, S.GRID_Y + S.GRID_SIZE + 340), line, min(66, int(960 / max(1, len(line)))), (255, 255, 255), stroke=6)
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
    print(f"완료: {mp4} ({O.SHOW + O.REVEAL:.0f}초, {r["theme"]})  제목: {meta['title']}  정답: {r['fake']} ({r['where']})")
