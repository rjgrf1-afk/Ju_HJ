"""저녁 8시 메인 쇼츠 '글자가 틀린 이름 3개 찾기' (12/23 채널 주인: '다른 것 하나 찾기를 대신할 메인 쇼츠도 찾아보자').

근거(research/2026-12-23.md 5절): 최근 한 달 작은 한국 채널의 쇼츠 12형식 비교에서 '가짜 이름 찾기'만 편당 중앙 2.7만 회, 나머지는 대부분 1천 회 안팎.
우리만의 점: 없는 이름을 지어내지 않고, 누구나 아는 이름의 **글자 하나를 비슷한 소리·모양으로 틀리게** 쓴다 → 상식 + 눈썰미.
정답 장면에서 틀린 글자만 빨갛게 짚고 바른 이름을 보여 준다.

자료 규칙 (TOPICS):
- names: 바른 표기(표준국어대사전·공식 지명). 표기가 둘 다 맞는 말, 논란 있는 말은 넣지 않는다.
- wrong: {틀린 표기: 바른 표기}. 틀린 표기가 실제로 있는 다른 이름이면 안 된다(예: 식해·젓나무·상치·무녕왕릉은 뺌).
- 바른 짝은 칸에 넣지 않는다. 같은 가짜는 60일 안에 다시 내지 않는다.

    python3 shorts/make_names.py --date 2026-12-24 --out <폴더>   # 견본. 평소에는 make_short.py가 부른다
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

import make_short as S

N = 4  # 4×4 (12/17 채널 주인 '5×5는 헷갈려')
THINK, EACH, END = 11.0, 1.7, 2.4
TOTAL = THINK + 3 * EACH + END

T = lambda s: s.split()
TOPICS = {
    # 12/28 10주차 결정: 같은 방식의 도시 이름 편이 비교 채널 세 곳에서 중앙 6만 회 이상(research/2026-12-25.md). 소속(도)은 묻지 않아 행정통합과 무관
    "city": {"ko": "도시", "icon": "📍", "names": T("수원시 성남시 의정부시 안양시 부천시 평택시 동두천시 안산시 고양시 구리시 남양주시 파주시 이천시 김포시 용인시 춘천시 원주시 강릉시 동해시 태백시 속초시 삼척시 청주시 충주시 제천시 전주시 군산시 익산시 남원시 김제시 포항시 경주시 김천시 안동시 구미시 상주시 문경시 창원시 진주시 통영시 김해시 밀양시 거제시 양산시 제주시 서귀포시"),
             "wrong": {"의정뷰시": "의정부시", "남양쥬시": "남양주시", "동두쳔시": "동두천시", "태벡시": "태백시", "삼쳑시": "삼척시", "재천시": "제천시", "밀량시": "밀양시", "굼산시": "군산시", "포향시": "포항시", "김쳔시": "김천시", "서귀표시": "서귀포시", "상쥬시": "상주시"}},
    "mountain": {"ko": "산", "icon": "🌲", "names": T("설악산 한라산 지리산 북한산 속리산 치악산 월악산 계룡산 덕유산 내장산 오대산 소백산 태백산 주왕산 무등산 관악산 도봉산 청계산 팔공산 가야산 마이산 마니산 월출산 두륜산 인왕산"),
                 "wrong": {"송리산": "속리산", "치약산": "치악산", "게룡산": "계룡산", "네장산": "내장산", "무둥산": "무등산", "월축산": "월출산", "더규산": "덕유산", "관약산": "관악산", "설학산": "설악산"}},
    "greens": {"ko": "나물·채소", "icon": "🥬", "names": T("시금치 고사리 콩나물 숙주나물 도라지 취나물 냉이 달래 쑥갓 미나리 깻잎 상추 부추 열무 배추 양배추 더덕 두릅 씀바귀 고들빼기 애호박 우엉 연근 토란 마늘종"),
               "wrong": {"시금취": "시금치", "쓴바귀": "씀바귀", "고들배기": "고들빼기", "두릎": "두릅", "깻닢": "깻잎", "달레": "달래", "숙쥬나물": "숙주나물", "도라찌": "도라지", "마늘쫑": "마늘종"}},
    "kimchi": {"ko": "김치", "icon": "🥬", "names": T("배추김치 깍두기 총각김치 열무김치 동치미 나박김치 백김치 파김치 갓김치 부추김치 오이소박이 겉절이 보쌈김치 물김치 묵은지 깻잎김치 섞박지 얼갈이김치 양배추김치 오이김치"),
               "wrong": {"깍뚜기": "깍두기", "오이소배기": "오이소박이", "겉저리": "겉절이", "석박지": "섞박지", "나막김치": "나박김치", "동치메": "동치미", "뭉은지": "묵은지"}},
    "seafood": {"ko": "바다 먹거리", "icon": "🐟", "names": T("고등어 갈치 꽁치 삼치 멸치 조기 대구 광어 우럭 연어 가자미 장어 홍어 전어 방어 오징어 낙지 주꾸미 꼴뚜기 문어 전복 꽃게 새우 홍합 바지락 꼬막 멍게 해삼 미역 다시마"),
                "wrong": {"쭈꾸미": "주꾸미", "가재미": "가자미", "꼴두기": "꼴뚜기", "꽃개": "꽃게", "낚지": "낙지", "멍개": "멍게", "바지랑": "바지락", "칼치": "갈치", "젼복": "전복"}},
    "flower": {"ko": "꽃", "icon": "🌸", "names": T("무궁화 진달래 개나리 철쭉 벚꽃 목련 장미 튤립 해바라기 코스모스 국화 백합 수국 동백꽃 봉선화 채송화 나팔꽃 맨드라미 할미꽃 민들레 제비꽃 연꽃 유채꽃 매화 라일락 수선화 카네이션 안개꽃"),
               "wrong": {"벗꽃": "벚꽃", "철죽": "철쭉", "진달레": "진달래", "맨드래미": "맨드라미", "민들래": "민들레", "해바래기": "해바라기", "목년": "목련", "채송아": "채송화", "카네이숀": "카네이션", "코스모쓰": "코스모스"}},
    "tree": {"ko": "나무", "icon": "🌳", "names": T("소나무 잣나무 은행나무 단풍나무 느티나무 버드나무 대나무 참나무 밤나무 감나무 향나무 자작나무 회화나무 벚나무 동백나무 뽕나무 대추나무 오동나무 측백나무 편백나무 이팝나무 배롱나무"),
             "wrong": {"느타나무": "느티나무", "단퐁나무": "단풍나무", "은횅나무": "은행나무", "이팥나무": "이팝나무", "베롱나무": "배롱나무", "측벽나무": "측백나무", "벗나무": "벚나무", "회하나무": "회화나무"}},
    "ricecake": {"ko": "떡", "icon": "🍡", "names": T("인절미 송편 시루떡 가래떡 백설기 절편 꿀떡 찹쌀떡 경단 무지개떡 쑥떡 콩떡 수수팥떡 약식 증편 술떡 호박떡 두텁떡 망개떡 화전 바람떡 감자떡 호떡"),
                 "wrong": {"인절이": "인절미", "시르떡": "시루떡", "백썰기": "백설기", "찹살떡": "찹쌀떡", "무지게떡": "무지개떡", "망게떡": "망개떡", "수수팟떡": "수수팥떡", "두텀떡": "두텁떡", "가레떡": "가래떡"}},
    "food": {"ko": "한식", "icon": "🍜", "names": T("김치찌개 된장찌개 부대찌개 육개장 갈비탕 설렁탕 삼계탕 감자탕 미역국 떡국 곰탕 해장국 추어탕 매운탕 콩나물국 비빔밥 떡볶이 잡채 불고기 제육볶음 닭갈비 수제비 칼국수 냉면 만둣국"),
             "wrong": {"김치찌게": "김치찌개", "육계장": "육개장", "떡볶기": "떡볶이", "재육볶음": "제육볶음", "수재비": "수제비", "미억국": "미역국", "헤장국": "해장국", "설롱탕": "설렁탕", "된장찌게": "된장찌개", "비빕밥": "비빔밥"}},
    "snack": {"ko": "옛날 간식", "icon": "🍠", "names": T("식혜 수정과 약과 강정 호박엿 유과 쌍화차 대추차 유자차 생강차 모과차 보리차 호떡 붕어빵 군고구마 군밤 뻥튀기 달고나 누룽지 미숫가루 곶감 번데기 찐빵 꽈배기 떡꼬치"),
              "wrong": {"식헤": "식혜", "미싯가루": "미숫가루", "누릉지": "누룽지", "곳감": "곶감", "번대기": "번데기", "뻥튀끼": "뻥튀기", "꽈베기": "꽈배기", "굼고구마": "군고구마", "떡꽂이": "떡꼬치"}},
    "heritage": {"ko": "문화유산", "icon": "🏆", "names": T("숭례문 흥인지문 경복궁 창덕궁 창경궁 덕수궁 불국사 석굴암 첨성대 다보탑 석가탑 팔만대장경 훈민정음 수원화성 종묘 남한산성 해인사 고려청자 측우기 거북선 자격루 천마총 광화문 독립문"),
                 "wrong": {"경북궁": "경복궁", "숭레문": "숭례문", "첨선대": "첨성대", "석굴안": "석굴암", "훈민정은": "훈민정음", "측후기": "측우기", "불극사": "불국사", "흥인진문": "흥인지문", "창덩궁": "창덕궁", "천마촌": "천마총"}},
    "line2": {"ko": "서울 2호선 역", "icon": "🚃", "names": T("시청 을지로입구 신당 상왕십리 왕십리 한양대 뚝섬 성수 건대입구 구의 강변 잠실나루 잠실 잠실새내 삼성 선릉 역삼 강남 교대 서초 방배 사당 낙성대 봉천 신림 신대방 대림 신도림 문래 당산 합정 홍대입구 신촌 이대 아현 충정로"),
              "wrong": {"낚성대": "낙성대", "뚝썸": "뚝섬", "상왕십니": "상왕십리", "선능": "선릉", "문레": "문래", "충정노": "충정로", "봉촌": "봉천", "합전": "합정", "신돌림": "신도림"}},
    "island": {"ko": "섬", "icon": "🌴", "names": T("제주도 울릉도 독도 강화도 거제도 진도 완도 안면도 영종도 보길도 청산도 홍도 흑산도 백령도 연평도 선유도 욕지도 우도 마라도 거문도 대부도 월미도 오동도 추자도 가파도"),
               "wrong": {"울능도": "울릉도", "백영도": "백령도", "흙산도": "흑산도", "안민도": "안면도", "거재도": "거제도", "말아도": "마라도", "연펑도": "연평도", "윌미도": "월미도"}},
    "bird": {"ko": "새", "icon": "🦜", "names": T("참새 까치 까마귀 비둘기 제비 독수리 갈매기 꿩 부엉이 올빼미 딱따구리 뻐꾸기 종달새 두루미 기러기 오리 닭 꾀꼬리 앵무새 공작 백로 왜가리 원앙 타조 펭귄 거위"),
             "wrong": {"까마기": "까마귀", "비들기": "비둘기", "올뺌이": "올빼미", "딱다구리": "딱따구리", "뻐꾹이": "뻐꾸기", "갈메기": "갈매기", "꾀꼴이": "꾀꼬리", "부엉히": "부엉이", "펭권": "펭귄"}},
    "insect": {"ko": "곤충", "icon": "🐞", "names": T("나비 잠자리 매미 메뚜기 방아깨비 사마귀 귀뚜라미 무당벌레 장수풍뎅이 사슴벌레 개미 꿀벌 말벌 모기 파리 반딧불이 하루살이 여치 소금쟁이 물방개 베짱이 풍뎅이 하늘소 노린재"),
               "wrong": {"메뚝이": "메뚜기", "배짱이": "베짱이", "귀뚜래미": "귀뚜라미", "소금장이": "소금쟁이", "장수풍댕이": "장수풍뎅이", "방아개비": "방아깨비", "무당벌래": "무당벌레", "물방게": "물방개", "잠잘이": "잠자리"}},
    "animal": {"ko": "동물", "icon": "🦔", "names": T("호랑이 사자 코끼리 기린 원숭이 너구리 다람쥐 고슴도치 두더지 토끼 여우 늑대 곰 사슴 노루 고라니 멧돼지 하마 코뿔소 얼룩말 낙타 캥거루 족제비 오소리 수달 표범 치타 박쥐 돌고래 청설모"),
               "wrong": {"두더쥐": "두더지", "맷돼지": "멧돼지", "청솔모": "청설모", "코키리": "코끼리", "원승이": "원숭이", "다람지": "다람쥐", "족재비": "족제비", "고란이": "고라니", "늑데": "늑대", "고슴돛이": "고슴도치"}},
    "kitchen": {"ko": "부엌 물건", "icon": "☕", "names": T("냄비 주전자 국자 주걱 숟가락 젓가락 프라이팬 도마 식칼 밥그릇 접시 쟁반 뚝배기 소쿠리 항아리 절구 맷돌 가마솥 행주 수세미 밥솥 찜통 강판 바가지 양푼"),
                "wrong": {"남비": "냄비", "숫가락": "숟가락", "뚝빼기": "뚝배기", "후라이팬": "프라이팬", "멧돌": "맷돌", "수새미": "수세미", "소꾸리": "소쿠리", "주젼자": "주전자", "헹주": "행주", "가마솟": "가마솥"}},
    "home": {"ko": "집 안 물건", "icon": "🔑", "names": T("베개 이불 장롱 빗자루 쓰레받기 걸레 우산 거울 옷걸이 방석 돗자리 재떨이 손톱깎이 이쑤시개 수건 비누 칫솔 치약 다리미 선풍기 냉장고 세탁기 텔레비전 부채 지팡이"),
             "wrong": {"배게": "베개", "장농": "장롱", "쓰레받이": "쓰레받기", "손톱깍이": "손톱깎이", "이쑤시게": "이쑤시개", "재털이": "재떨이", "돋자리": "돗자리", "빗자로": "빗자루", "지팽이": "지팡이", "텔레비젼": "텔레비전"}},
    "play": {"ko": "옛날 놀이", "icon": "🧩", "names": T("윷놀이 연날리기 제기차기 팽이치기 딱지치기 널뛰기 그네뛰기 구슬치기 공기놀이 줄넘기 숨바꼭질 술래잡기 말뚝박기 사방치기 비석치기 강강술래 줄다리기 씨름 투호 땅따먹기 쥐불놀이 닭싸움"),
             "wrong": {"윳놀이": "윷놀이", "숨박꼭질": "숨바꼭질", "강강술레": "강강술래", "술레잡기": "술래잡기", "재기차기": "제기차기", "널띄기": "널뛰기", "말뚝밖기": "말뚝박기", "쥐뿔놀이": "쥐불놀이", "그내뛰기": "그네뛰기"}},
}
LAND = ("city", "mountain", "island", "line2", "heritage")  # 땅·유적 이름: 다른 소재보다 2~3배 잘됨(research/2026-12-24.md 3절) → 하루걸러 낸다
for _k, _t in TOPICS.items():
    _bad = set(_t["wrong"]) & {n for t in TOPICS.values() for n in t["names"]}
    assert not _bad, (_k, _bad)                                   # 가짜가 다른 주제의 진짜 이름이면 안 됨
    assert set(_t["wrong"].values()) <= set(_t["names"]), (_k, set(_t["wrong"].values()) - set(_t["names"]))
    assert len(set(_t["names"])) == len(_t["names"]) and len(_t["names"]) >= 20 and len(_t["wrong"]) >= 7, _k
    assert _t["icon"] in S.FLUENT, _k

GAP, TW, TH, GX, GY = 14, 240, 196, 39, 470


def past_metas(date, days=60):
    day = datetime.strptime(date, "%Y-%m-%d")
    out = []
    for k in range(1, days + 1):
        f = S.OUT_DIR / (day - timedelta(days=k)).strftime("%Y-%m-%d") / "metadata.json"
        if f.exists():
            m = json.loads(f.read_text())
            if m.get("format") == "names":
                out.append(m)
    return out


def build(rng, date):
    past = past_metas(date)
    last = {}
    for m in past:
        last.setdefault(m["topic"], m["date"])
    group = [k for k in TOPICS if (k in LAND) != bool(past and past[0]["topic"] in LAND)]  # 직전 편이 땅 이름이 아니면 이번은 땅 이름
    oldest = min(last.get(k, "") for k in group)
    topic = next((k for k in LAND if k in group and last.get(k, "") == oldest), None) or rng.choice([k for k in group if last.get(k, "") == oldest])  # 가장 오래 안 쓴 주제
    t = TOPICS[topic]
    used = {w for m in past for w in m["fakes"]}
    pool = [w for w in t["wrong"] if w not in used]
    if len({t["wrong"][w] for w in pool}) < 3:
        pool = list(t["wrong"])
    fakes, rights = [], set()
    for w in rng.sample(pool, len(pool)):
        if t["wrong"][w] not in rights:
            fakes.append(w)
            rights.add(t["wrong"][w])
        if len(fakes) == 3:
            break
    good = rng.sample([n for n in t["names"] if n not in rights], N * N - 3)
    for w in fakes:  # 글자 수가 혼자 다른 칸은 눈에 띄므로, 같은 길이의 바른 이름을 하나는 넣는다
        same = [n for n in t["names"] if len(n) == len(w) and n not in rights and n not in good]
        if same and all(len(n) != len(w) for n in good):
            good[rng.randrange(len(good))] = rng.choice(same)
    while True:  # 가짜끼리 붙어 있지 않게
        pos = sorted(rng.sample(range(N * N), 3))
        if all(max(abs(a // N - b // N), abs(a % N - b % N)) > 1 for a in pos for b in pos if a < b):
            break
    cells = good[:]
    for p, w in zip(pos, fakes):
        cells.insert(p, w)
    assert [cells[p] for p in pos] == fakes and len(set(cells)) == N * N
    return topic, t, cells, pos


def diff_at(wrong, right):
    """바른 이름과 다른 글자 자리. 길이가 같을 때만 글자별로 짚는다."""
    return [i for i, (a, b) in enumerate(zip(wrong, right)) if a != b] if len(wrong) == len(right) else list(range(len(wrong)))


def word(d, cx, cy, text, size, col, mark=(), mark_col=(230, 30, 40)):
    f = S.ko_font(size)
    x = cx - sum(d.textlength(c, font=f) for c in text) / 2
    for i, c in enumerate(text):
        k = mark_col if i in mark else col
        d.text((x, cy), c, font=f, fill=k, anchor="lm", stroke_width=max(1, size // 40), stroke_fill=k)
        x += d.textlength(c, font=f)


def tile_xy(p):
    return GX + (p % N) * (TW + GAP), GY + (p // N) * (TH + GAP)


def draw_board(bg, theme, t, cells, pos, wrongs, shown, pulse=0.0):
    im = bg.copy()
    d = ImageDraw.Draw(im)
    S.draw_text(d, (S.W // 2, 105), S.CHANNEL, 40, (255, 255, 255), stroke=0)
    S.draw_text(d, (S.W // 2, 215), "틀린 이름 3개!", 104, (255, 255, 255))
    line = f"{t['ko']} 이름 16개 중 글자가 틀린 3개"
    size = 52 if len(line) < 22 else 46
    S.draw_text(d, (S.W // 2, 345), line, size, theme[2], stroke=6)
    for x in (105, 975):
        art = S.emoji_img(t["icon"], 120, style="fluent")
        im.paste(art, (x - 60, 150), art)
    for p, c in enumerate(cells):
        x, y = tile_xy(p)
        k = pos.index(p) if p in pos else -1
        hit, now = 0 <= k < shown, k == shown - 1
        dim = shown and not hit
        d.rounded_rectangle((x + 4, y + 8, x + TW + 4, y + TH + 8), 26, fill=(0, 0, 0, 70))
        d.rounded_rectangle((x, y, x + TW, y + TH), 26, fill=(255, 232, 110) if hit else (170, 172, 184) if dim else (252, 252, 255),
                            outline=(240, 40, 50) if hit else None, width=int(10 + (6 * pulse if now else 0)))
        size = min(74, int(228 / len(c)))
        word(d, x + TW / 2, y + TH / 2, c, size, (30, 32, 52) if not dim else (84, 86, 104), diff_at(c, wrongs[c]) if hit else ())
    return im, d


def frames(bg, theme, t, cells, pos):
    W = t["wrong"]
    fakes = [cells[p] for p in pos]
    wrongs = {w: W[w] for w in fakes}
    base, _ = draw_board(bg, theme, t, cells, pos, wrongs, 0)
    y = GY + N * (TH + GAP) + 28
    for f in range(int(THINK * S.FPS)):
        s = f / S.FPS
        im = base.copy()
        d = ImageDraw.Draw(im)
        frac = 1 - s / THINK
        d.rounded_rectangle((GX, y, S.W - GX, y + 34), 17, fill=(0, 0, 0, 130))
        d.rounded_rectangle((GX, y, GX + max(34, int((S.W - 2 * GX) * frac)), y + 34), 17, fill=theme[2] if frac > .3 else (255, 70, 70))
        pop = 1 + .2 * max(0, 1 - (s % 1) * 4)
        S.draw_text(d, (S.W // 2, y + 140), str(math.ceil(THINK - s)), int(112 * pop), (255, 255, 255))
        yield im
    for k in range(3):
        for f in range(int(EACH * S.FPS)):
            s = f / S.FPS
            im, d = draw_board(bg, theme, t, cells, pos, wrongs, k + 1, abs(math.sin(s * 6)))
            w = fakes[k]
            d.rounded_rectangle((GX, y - 4, S.W - GX, y + 196), 34, fill=(255, 255, 255, 255))
            size = min(92, int(400 / max(len(w), 4)))
            word(d, 285, y + 96, w, size, (30, 32, 52), diff_at(w, W[w]))
            word(d, S.W / 2, y + 96, "→", 80, (120, 124, 140))
            word(d, 795, y + 96, W[w], size, (30, 32, 52), diff_at(W[w], w), (0, 140, 70))
            yield im
    im, d = draw_board(bg, theme, t, cells, pos, wrongs, 3)
    S.draw_text(d, (S.W // 2, y + 50), "몇 개 찾으셨나요?", 82, (255, 230, 60))
    S.draw_text(d, (S.W // 2, y + 160), "구독하면 내일은 다른 이름으로!", 54, (255, 255, 255), stroke=6)
    for _ in range(int(END * S.FPS)):
        yield im


def make_audio(path, date):
    import music
    a = music.bed(TOTAL, date, "evening")

    def add(sig, at):
        i = int(at * S.SR)
        a[i:i + len(sig)] += sig[: len(a) - i]
    add(S.whoosh(), 0)
    for s in range(int(THINK)):
        add(S.tone(1500 if s >= THINK - 3 else 1000, .07, 40, .28), s)
    for k in range(3):
        add(S.tone(880 * 1.122 ** (2 * k), .5, 6, .34) + S.tone(1320 * 1.122 ** (2 * k), .5, 7, .18), THINK + k * EACH)
    a = np.clip(a[:int(TOTAL * S.SR)], -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(S.SR)
        w.writeframes((a * 32767).astype(np.int16).tobytes())


TAILS = ["3개 다 찾으면 눈썰미 박사", "11초 안에 찾아보세요", "2개까지는 쉬워요", "가족과 함께 풀어 보세요", "몇 개 보이세요?"]


def make_metadata(rng, date, topic, t, cells, pos):
    fakes = [cells[p] for p in pos]
    seen = {m["title"] for m in past_metas(date, 30)}
    heads = [f"{t['ko']} 이름 16개 중 글자가 틀린 3개는?", f"틀린 {t['ko']} 이름 3개, 다 찾으셨나요?", f"늘 보던 {t['ko']} 이름, 이 중 틀린 3개는?"]
    opts = [f"{h} 🔍 | {u} #shorts" for h in heads for u in TAILS]
    title = rng.choice([o for o in opts if o not in seen] or opts)
    desc = [f"누구나 아는 {t['ko']} 이름 16개 중 3개는 글자가 살짝 틀렸어요. 11초 안에 모두 찾아보세요! 🔍",
            "몇 개 찾으셨는지 댓글로 남겨 주세요 👇", f"{S.CHANNEL}에서 매일 저녁 8시에 새 문제가 올라옵니다.", "",
            "#shorts #틀린이름찾기 #맞춤법 #두뇌퀴즈 #눈썰미테스트 #치매예방"]
    return {
        "date": date, "format": "names", "title": title[:100], "description": "\n".join(desc),
        "defaultLanguage": "ko", "defaultAudioLanguage": "ko",
        "tags": ["틀린이름찾기", "가짜찾기", "맞춤법퀴즈", "두뇌퀴즈", "상식퀴즈", "치매예방", "눈썰미", t["ko"]],
        "categoryId": "24", "madeForKids": False, "containsSyntheticMedia": False, "style": "text",
        "topic": topic, "cells": cells, "fakes": fakes, "rights": [t["wrong"][w] for w in fakes],
        "answers": [[p // N + 1, p % N + 1] for p in pos],
        "rounds": [{"kind": "names", "grid": N, "answer_row": p // N + 1, "answer_col": p % N + 1} for p in pos],
    }


def make(out, date):
    rng = random.Random(f"nunsseulmi-names-{date}")
    topic, t, cells, pos = build(rng, date)
    theme = S.THEMES[datetime.strptime(date, "%Y-%m-%d").toordinal() % len(S.THEMES)]
    bg = S.background(theme)
    out.mkdir(parents=True, exist_ok=True)
    wav = out / "audio.wav"
    make_audio(wav, date)
    mp4 = out / "short.mp4"
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S.W}x{S.H}", "-r", str(S.FPS), "-i", "-",
                             "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                             "-shortest", "-movflags", "+faststart", str(mp4)], stdin=subprocess.PIPE)
    for k, fr in enumerate(frames(bg, theme, t, cells, pos)):
        rgb = fr.convert("RGB")
        if k == int(.5 * S.FPS):
            rgb.save(out / "cover.jpg", quality=90)
        proc.stdin.write(rgb.tobytes())
    proc.stdin.close()
    if proc.wait():
        raise SystemExit("ffmpeg 인코딩 실패")
    wav.unlink()
    return make_metadata(rng, date, topic, t, cells, pos)


def main(date, uploaded):
    """make_short.py가 부른다. uploaded: 이미 올린 기록(--force로 다시 만들 때 보존)."""
    out = S.OUT_DIR / date
    meta = make(out, date) | uploaded
    (out / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    print(f"완료: {out / 'short.mp4'} ({TOTAL:.1f}초, {meta['topic']})  제목: {meta['title']}  정답: "
          + ", ".join(f"{a}→{b}" for a, b in zip(meta["fakes"], meta["rights"])))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    m = make(Path(a.out), a.date)
    print(json.dumps({k: m[k] for k in ("title", "topic", "cells", "fakes", "rights", "answers")}, ensure_ascii=False))
