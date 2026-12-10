"""폰비서용 학습 데이터 생성기.

한국어 명령과 앱이 원하는 JSON 정답을 짝지어 수천 개 만든다.
같은 seed 로 돌리면 항상 같은 결과가 나온다.

    python generate.py                 # ../dataset/ 에 train.jsonl, val.jsonl, samples.md 생성
    python generate.py --scale 0.5     # 개수를 절반으로

각 줄은 {"command": "사용자 말", "output": "정답 JSON"} 이다.
앱이 실제로 보내는 긴 프롬프트는 학습할 때 app_contract.build_prompt 로 붙인다.
"""

import argparse
import json
import random
import re
from collections import Counter
from pathlib import Path

import app_contract as ac
import persona

# ---------------------------------------------------------------- 한국어 도우미


def _last_hangul(word):
    for ch in reversed(word.strip()):
        if "가" <= ch <= "힣":
            return ch
        if ch.isdigit():
            return "영일이삼사오육칠팔구"[int(ch)]
        if ch.isalpha():
            return None
    return None


def has_batchim(word):
    ch = _last_hangul(word)
    return ch is not None and (ord(ch) - 0xAC00) % 28 != 0


def batchim_is_rieul(word):
    ch = _last_hangul(word)
    return ch is not None and (ord(ch) - 0xAC00) % 28 == 8


def josa(word, pair):
    """josa("엄마", "이랑/랑") -> "엄마랑". "으로/로" 는 ㄹ 받침도 처리한다."""
    a, b = pair.split("/")
    if pair == "으로/로":
        return word + (a if has_batchim(word) and not batchim_is_rieul(word) else b)
    return word + (a if has_batchim(word) else b)


def name_forms():
    n = persona.NAME
    return {
        "name": n,
        "name_voc": n + ("아" if has_batchim(n) else "야"),
        "name_iya": n + ("이야" if has_batchim(n) else "야"),
        "name_irago": n + ("이라고" if has_batchim(n) else "라고"),
    }


SINO = "영일이삼사오육칠팔구"
NATIVE_HOUR = {1: "한", 2: "두", 3: "세", 4: "네", 5: "다섯", 6: "여섯", 7: "일곱",
               8: "여덟", 9: "아홉", 10: "열", 11: "열한", 12: "열두"}


def sino(n):
    """59 이하의 수를 한자어로: 15 -> 십오, 30 -> 삼십."""
    if n == 0:
        return "영"
    tens, ones = divmod(n, 10)
    s = ""
    if tens:
        s += ("" if tens == 1 else SINO[tens]) + "십"
    if ones:
        s += SINO[ones]
    return s


# ---------------------------------------------------------------- 공통 재료

R = random.Random()

PEOPLE = ["엄마", "아빠", "누나", "형", "언니", "오빠", "동생", "할머니", "할아버지", "이모", "삼촌",
          "고모", "여자친구", "남자친구", "와이프", "남편", "아들", "딸", "팀장님", "부장님", "과장님",
          "선생님", "교수님", "사장님", "민수", "지훈", "서연", "민지", "현우", "수빈", "도윤", "하은",
          "준호", "예린", "태민", "유진", "김대리", "이과장", "박민수", "최유리", "정우진", "강서윤",
          "윤아", "승현", "재민", "다은", "철수", "영희", "집", "회사", "경비실", "관리사무소"]
ELDERS = {"할머니", "할아버지", "부장님", "사장님", "교수님", "선생님"}

MESSAGES = [
    # (보낼 내용, 간접 인용형) 간접형이 None 이면 직접 인용만 쓴다
    ("나 지금 출발해", "나 지금 출발한다"), ("조금 늦을 것 같아", "조금 늦을 것 같다"),
    ("도착했어", "도착했다"), ("저녁 먹고 갈게", "저녁 먹고 간다"), ("집에 가는 중이야", "집에 가는 중이라"),
    ("이따 전화할게", "이따 전화한다"), ("사랑해", None), ("생일 축하해", None), ("보고 싶어", None),
    ("회의 10분 늦어요", None), ("오늘 야근해", "오늘 야근한다"), ("밥 먹었어?", None),
    ("문 앞에 놔주세요", None), ("지금 운전 중이야", "지금 운전 중이라"), ("5분만 기다려줘", None),
    ("우유 좀 사 와", None), ("내일 보자", None), ("잘 자", None), ("수고했어", None),
    ("오늘 못 갈 것 같아", "오늘 못 갈 것 같다"), ("지금 회의 중이라 이따 연락할게", None),
    ("주차장에 있어", "주차장에 있다"), ("거의 다 왔어", "거의 다 왔다"), ("고마워", None),
    ("오늘 저녁 뭐 먹어?", None), ("퇴근했어", "퇴근했다"), ("집에 일찍 들어갈게", "집에 일찍 들어간다"),
    ("약 꼭 챙겨 먹어", None), ("택배 왔어?", None), ("10시에 만나", None), ("괜찮아?", None),
    ("오늘 수업 휴강이래", None), ("회의실 바뀌었어요", None), ("곧 들어갈게", "곧 들어간다"),
]

# (앱이 알아듣는 이름, 사람들이 부르는 이름들)
APPS = [
    ("카카오톡", ["카톡", "카카오톡", "카톡방", "카카오 톡"]),
    ("유튜브", ["유튜브", "유튭", "유투브", "youtube"]),
    ("유튜브뮤직", ["유튜브 뮤직", "유튜브뮤직", "유튭 뮤직"]),
    ("인스타그램", ["인스타", "인스타그램", "인스타 그램"]),
    ("페이스북", ["페북", "페이스북"]),
    ("크롬", ["크롬", "구글 크롬", "크롬 브라우저"]),
    ("삼성인터넷", ["삼성 인터넷", "인터넷 브라우저", "삼성 브라우저"]),
    ("카메라", ["카메라", "사진기", "카메라 앱"]),
    ("갤러리", ["갤러리", "사진첩", "앨범"]),
    ("계산기", ["계산기"]),
    ("시계", ["시계", "시계 앱", "알람 앱"]),
    ("캘린더", ["캘린더", "달력", "일정 앱"]),
    ("삼성노트", ["메모장", "삼성 노트", "노트 앱", "메모 앱"]),
    ("플레이스토어", ["플레이스토어", "플레이 스토어", "구글 플레이"]),
    ("갤럭시스토어", ["갤럭시 스토어", "갤럭시스토어"]),
    ("메시지", ["메시지", "문자 앱", "메세지"]),
    ("전화", ["전화 앱", "키패드"]),
    ("연락처", ["연락처", "주소록"]),
    ("내파일", ["내 파일", "파일 앱", "파일 관리자"]),
    ("네이버", ["네이버", "네이버 앱"]),
    ("네이버지도", ["네이버 지도", "네이버지도"]),
    ("카카오맵", ["카카오맵", "카카오 지도", "카카오 맵"]),
    ("구글지도", ["구글 지도", "구글맵", "구글 맵"]),
    ("티맵", ["티맵", "T맵"]),
    ("카카오택시", ["카카오택시", "카카오 T", "카카오티", "카카오 택시"]),
    ("넷플릭스", ["넷플릭스", "넷플"]),
    ("쿠팡", ["쿠팡"]),
    ("배달의민족", ["배민", "배달의민족", "배달의 민족"]),
    ("당근마켓", ["당근", "당근마켓"]),
    ("멜론", ["멜론"]),
    ("스포티파이", ["스포티파이"]),
    ("지메일", ["지메일", "G메일"]),
    ("메일", ["메일 앱", "이메일 앱"]),
    ("음성녹음", ["녹음기", "음성 녹음", "녹음 앱"]),
    ("날씨", ["날씨 앱"]),
    ("삼성헬스", ["삼성 헬스", "헬스 앱", "삼성헬스"]),
    ("토스", ["토스"]),
    ("쿠팡이츠", ["쿠팡이츠", "쿠팡 이츠"]),
    ("요기요", ["요기요"]),
    ("티빙", ["티빙"]),
    ("웨이브", ["웨이브"]),
    ("디즈니플러스", ["디즈니플러스", "디즈니 플러스"]),
    ("밴드", ["밴드", "네이버 밴드"]),
    ("네이버웹툰", ["네이버 웹툰", "웹툰 앱"]),
    ("카카오페이지", ["카카오페이지", "카카오 페이지"]),
    ("지니뮤직", ["지니", "지니뮤직"]),
    ("틱톡", ["틱톡"]),
    ("디스코드", ["디스코드"]),
    ("텔레그램", ["텔레그램"]),
    ("카카오뱅크", ["카카오뱅크", "카뱅"]),
    ("삼성월렛", ["삼성페이", "삼성 월렛", "삼페"]),
    ("빅스비", ["빅스비"]),
]

# 앱 이름을 말하지 않고 하고 싶은 일만 말할 때
APP_INTENTS = [
    ("카메라", ["사진 찍고 싶어", "사진 좀 찍자", "셀카 찍을래", "동영상 찍어야 돼", "사진 찍게 해줘",
             "이 풍경 남겨야겠다", "영수증 찍어둬야 해"]),
    ("갤러리", ["사진 좀 보자", "어제 찍은 사진 보여줘", "내 사진들 보여줘", "찍은 영상 보고 싶어"]),
    ("계산기", ["계산 좀 해야 돼", "더치페이 계산해야 돼", "숫자 계산할 거 있어"]),
    ("배달의민족", ["배고파 뭐 시켜 먹자", "치킨 시켜야겠다", "배달 시키고 싶어", "야식 주문할래"]),
    ("카카오택시", ["택시 좀 불러줘", "택시 타야 돼", "택시 잡아줘", "택시 부를래", "너무 늦었다 택시 타고 가야겠어",
                "비 와서 걸어가기 싫어 택시"]),
    ("지도", ["지도 좀 보자", "여기가 어디지", "지도 앱 켜줘", "내 위치 보여줘", "지금 어디쯤인지 보자"]),
    ("멜론", ["노래 듣고 싶어", "음악 앱 켜줘", "음악 좀 듣자", "노래 들을래"]),
    ("넷플릭스", ["드라마 보고 싶어", "영화 볼래", "볼 만한 영화 보자"]),
    ("삼성노트", ["메모 좀 할게", "받아 적을 거 있어", "메모해야 돼", "적어둘 게 있어"]),
    ("캘린더", ["일정 확인할래", "이번 주 일정 뭐 있지", "내 스케줄 보여줘", "약속 날짜 확인하고 싶어",
             "내일 약속 몇 시였지", "다음 주에 뭐 있더라"]),
    ("지메일", ["메일 왔나 보자", "메일 확인할래", "이메일 확인해야 돼"]),
    ("당근마켓", ["중고로 팔고 싶어", "중고 거래 하고 싶어", "안 쓰는 물건 팔래"]),
    ("쿠팡", ["물건 좀 사야 돼", "온라인 쇼핑 할래", "생필품 주문해야 돼"]),
    ("음성녹음", ["녹음 좀 해줘", "녹음 시작하고 싶어", "회의 녹음해야 돼"]),
    ("날씨", ["오늘 날씨 어때", "밖에 비 와?", "우산 챙겨야 돼?", "내일 날씨 알려줘", "오늘 추워?",
              "날씨 좀 알려줘"]),
    ("삼성헬스", ["오늘 몇 걸음 걸었지", "걸음 수 보여줘", "운동 기록 보자"]),
    ("플레이스토어", ["앱 설치하고 싶어", "앱 다운받을래", "새 앱 깔고 싶어"]),
    ("토스", ["송금해야 돼", "돈 보내야 돼", "계좌 이체 할래"]),
    ("네이버웹툰", ["웹툰 볼래", "웹툰 보자"]),
    ("연락처", ["연락처 좀 보자", "전화번호 찾아봐야 돼"]),
    ("시계", ["알람 목록 보여줘", "맞춰놓은 알람 보자"]),
]

OPEN_ENDS = ["열어줘", "켜줘", "실행해줘", "열어", "켜", "열어줄래", "켜줄래", "열어주세요", "켜주세요",
             "좀 열어줘", "좀 켜줘", "들어가줘", "띄워줘", "실행", "열기", "좀 켜봐", "열어 봐", "켜 줄 수 있어?"]

PREFIXES = ["", "", "", "", "", "", "", "야 ", "저기 ", "음 ", "있잖아 ", "{name} ", "{name_voc} ",
            "헤이 {name} ", "{name_voc} "]


def pick(xs):
    return R.choice(xs)


def decorate(cmd):
    """사람이 실제로 말하는 것처럼 앞뒤에 군말을 붙이거나 띄어쓰기를 흐트러뜨린다."""
    pre = pick(PREFIXES).format(**name_forms())
    cmd = pre + cmd
    r = R.random()
    if r < 0.05:
        cmd = cmd.replace(" ", "", R.randint(1, 3))  # 음성 인식이 띄어쓰기를 빼먹는 경우
    elif r < 0.09:
        cmd += pick(["?", ".", "!"])
    return cmd


# ---------------------------------------------------------------- 명령 종류별 생성기


def gen_open():
    if R.random() < 0.3:
        app, phrases = pick(APP_INTENTS)
        return pick(phrases), {"a": "open", "app": app}
    app, aliases = pick(APPS)
    alias = pick(aliases)
    t = pick([
        "{x} {end}", "{x} {end}", "{x} {end}", "{xr} {end}", "{x} 앱 {end}",
        "{x} 좀 보자", "{x} 들어가볼래", "{xr} 켜봐", "{x} 실행 좀", "{x} 앱 실행해줄래",
        "지금 {x} {end}", "{x} {end} 빨리",
    ])
    cmd = t.format(x=alias, xr=josa(alias, "을/를"), end=pick(OPEN_ENDS))
    return cmd, {"a": "open", "app": app}


def gen_call():
    if R.random() < 0.1:
        num, said = pick([
            ("01012345678", "010 1234 5678"), ("01098765432", "010-9876-5432"), ("01055554444", "010 5555 4444"),
            ("0212345678", "02 1234 5678"), ("119", "119"), ("112", "112"), ("114", "114"),
            ("01033337777", "공일공 삼삼삼삼 칠칠칠칠"), ("0317778888", "031 777 8888"),
        ])
        t = pick(["{n}{ro} 전화해줘", "{n}{ro} 전화 걸어", "{n}번으로 전화", "{n}에 전화 좀 해줘"])
        ro = "으로" if has_batchim(said) and not batchim_is_rieul(said) else "로"
        return t.format(n=said, ro=ro), {"a": "call", "who": num}
    who = pick(PEOPLE)
    hante = pick(["한테", "에게"]) if who not in ELDERS else pick(["께", "한테"])
    if who in ("집", "회사", "경비실", "관리사무소"):
        hante = "에"
    t = pick([
        "{w}{h} 전화해줘", "{w}{h} 전화 걸어줘", "{w}{h} 전화 좀 해줘", "{w}{h} 전화 좀 넣어줘",
        "{w}{h} 전화", "{w}{h} 전화 걸어", "{w}{h} 전화해", "{w}{h} 전화 연결해줘", "{w} 전화 연결",
        "{wr} 통화하고 싶어", "{wr} 통화할래", "{w}{h} 전화 걸 수 있어?", "{w}{h} 전화 부탁해",
        "{w}{h} 전화 좀 해줄래", "{w} 목소리 듣고 싶다 전화 걸어줘", "{w}{h} 빨리 전화해", "{w}{h} 콜",
        "{w} 번호로 전화해줘", "{w}{h} 연락 좀 해줘 전화로",
    ])
    if who in ELDERS and R.random() < 0.5:
        t = pick(["{w}{h} 전화 드려줘", "{w}{h} 전화 좀 드려", "{w}께 전화 드리고 싶어"])
    cmd = t.format(w=who, h=hante, wr=josa(who, "이랑/랑") if R.random() < 0.6 else who + "하고")
    return cmd, {"a": "call", "who": who}


def gen_sms():
    who = pick([p for p in PEOPLE if p not in ("집", "회사", "경비실", "관리사무소")])
    hante = pick(["한테", "에게"]) if who not in ELDERS else pick(["께", "한테"])
    msg, indirect = pick(MESSAGES)
    r = R.random()
    if r < 0.12:  # 내용 없이 문자 보내기만
        t = pick(["{w}{h} 문자 보내줘", "{w}{h} 문자 좀 쓸래", "{w}{h} 메시지 보내고 싶어", "{w}{h} 문자"])
        return t.format(w=who, h=hante), {"a": "sms", "who": who, "text": ""}
    if indirect and r < 0.4:
        t = pick(["{w}{h} {i}고 문자 보내줘", "{w}{h} {i}고 문자해줘", "{w}{h} {i}고 메시지 좀 보내",
                  "{w}{h} 문자로 {i}고 전해줘", "{w}{h} {i}고 보내줘"])
        return t.format(w=who, h=hante, i=indirect), {"a": "sms", "who": who, "text": msg}
    t = pick([
        "{w}{h} '{m}'라고 문자 보내줘", "{w}{h} '{m}'라고 문자해줘", "{w}{h} {m}라고 문자 보내",
        "{w}{h} 문자 보내줘. {m}", "{w}{h} 문자 보내줘 {m}", "{w}{h} 메시지 보내줘 내용은 {m}",
        "{w}{h} 문자로 '{m}' 보내줘", "{w}{h} '{m}' 메시지 보내", "{w}{h} 카톡 말고 문자로 {m}라고 보내줘",
        "{w}{h} 문자 좀 보내줄래? {m}", "문자 보내줘 {w}{h} {m}", "{w}{h} {m} 이렇게 문자 보내줘",
    ])
    return t.format(w=who, h=hante, m=msg), {"a": "sms", "who": who, "text": msg}


def _period_hour(h24):
    """24시간 값을 사람이 말하는 '오후 3시' 같은 표현으로. (앞말, 12시간제 시)"""
    if h24 == 0:
        return pick(["밤", "오전", "새벽"]), 12
    if 1 <= h24 <= 5:
        return pick(["새벽", "오전"]), h24
    if 6 <= h24 <= 11:
        return pick(["아침", "오전"]), h24
    if h24 == 12:
        return pick(["낮", "오후", "점심"]), 12
    if 13 <= h24 <= 16:
        return pick(["오후", "낮"]), h24 - 12
    if 17 <= h24 <= 20:
        return pick(["저녁", "오후"]), h24 - 12
    return pick(["밤", "저녁"]), h24 - 12


def _say_hour(h12):
    return pick([f"{h12}시", f"{NATIVE_HOUR[h12]}시", f"{NATIVE_HOUR[h12]} 시"])


def _say_minute(m):
    if m == 0:
        return pick(["", "", " 정각"])
    if m == 30:
        return pick([" 반", " 반", " 30분", " 삼십 분"])
    return pick([f" {m}분", f" {m}분", f" {sino(m)} 분"])


def gen_alarm():
    m = pick([0, 0, 0, 30, 30, 15, 45, 10, 20, 40, 50, 5, 25, 35, 55, R.randint(1, 59)])
    style = R.random()
    if style < 0.25:  # 깨워줘 + 시간대 말 없음 -> 아침으로 본다
        h = R.randint(4, 11)
        when = _say_hour(h) + _say_minute(m)
        day = pick(["", "", "내일 ", "내일 ", "모레 "])
        t = pick(["{d}{w}에 깨워줘", "{d}{w}에 좀 깨워줄래", "{d}{w}에 일어나야 돼 깨워줘", "{d}{w}에 깨워",
                  "{d}{w} 기상 알람 맞춰줘", "{d}{w}에 나 좀 깨워줘"])
        return t.format(d=day, w=when), {"a": "alarm", "h": h, "m": m}
    if style < 0.33:  # 24시간제 숫자
        h = R.randint(13, 23)
        when = pick([f"{h}시{_say_minute(m)}", f"{h}:{m:02d}"])
        t = pick(["{w}에 알람 맞춰줘", "{w} 알람", "{w}에 알람 설정해줘", "알람 {w}"])
        return t.format(w=when), {"a": "alarm", "h": h, "m": m}
    if style < 0.38:  # 자정, 정오
        h, word = pick([(0, "자정"), (12, "정오"), (12, "낮 열두시"), (0, "밤 열두시")])
        t = pick(["{w}에 알람 맞춰줘", "{w}에 알려줘", "{w} 알람 해줘"])
        return t.format(w=word), {"a": "alarm", "h": h, "m": 0}
    h = R.randint(0, 23)
    period, h12 = _period_hour(h)
    if R.random() < 0.15:
        when = f"{period} {h12}:{m:02d}"
    else:
        when = f"{period} " + _say_hour(h12) + _say_minute(m)
    day = pick(["", "", "", "내일 ", "오늘 ", "모레 "])
    last = when.split()[-1]
    t = pick([
        "{d}{w}에 알람 맞춰줘", "{d}{w}에 알람 좀 해줘", "{d}{w} 알람", "{d}{w}에 깨워줘",
        "{d}{w}{ro} 알람 설정해줘", "{d}{w}에 알람 하나 맞춰줄래", "{d}{w}에 알려줘", "알람 {d}{w}",
        "{d}{w}에 알람 울리게 해줘", "{d}{w}에 일어나야 돼", "{d}{w}에 알람 맞춰 놔",
    ])
    ro = josa(last, "으로/로")[len(last):]
    return t.format(d=day, w=when, ro=ro), {"a": "alarm", "h": h, "m": m}


def _say_duration(sec):
    h, rest = divmod(sec, 3600)
    m, s = divmod(rest, 60)
    parts = []
    if h:
        if m == 30 and not s and R.random() < 0.6:
            return pick([f"{NATIVE_HOUR[h]} 시간 반", f"{h}시간 반"])
        parts.append(pick([f"{h}시간", f"{NATIVE_HOUR[h]} 시간"]))
    if m:
        if not h and s == 30 and R.random() < 0.5:
            return pick([f"{m}분 반", f"{sino(m)} 분 반"])
        parts.append(pick([f"{m}분", f"{m}분", f"{sino(m)} 분"]))
    if s:
        parts.append(pick([f"{s}초", f"{sino(s)} 초"]))
    return " ".join(parts)


def gen_timer():
    r = R.random()
    if r < 0.15:  # 초만
        sec = R.choice([10, 15, 20, 30, 40, 45, 50, R.randint(5, 59)])
    elif r < 0.50:  # 자주 쓰는 분
        sec = 60 * R.choice([1, 2, 3, 3, 4, 5, 5, 7, 10, 10, 15, 20, 25, 30, 40, 45, 50])
    elif r < 0.75:  # 아무 분
        sec = 60 * R.randint(1, 59)
    elif r < 0.85:  # 시간만
        sec = 3600 * R.choice([1, 1, 2, 3])
    elif r < 0.95:  # 시간 + 분
        sec = 3600 * R.choice([1, 1, 2]) + 60 * R.choice([10, 15, 20, 30, 40, 45, R.randint(1, 59)])
    else:  # 분 + 초
        sec = 60 * R.choice([1, 2, 3, 5]) + R.choice([10, 15, 20, 30])
    d = _say_duration(sec)
    t = pick([
        "{d} 타이머 맞춰줘", "{d} 타이머", "타이머 {d}", "{d} 타이머 좀 해줘", "{d} 뒤에 알려줘",
        "{d} 있다가 알려줘", "{d}만 재줘", "{d} 재줘", "{d} 세줘", "{d} 후에 알려줘", "{d} 후에 깨워줘",
        "라면 끓일 거야 {d} 재줘", "{d} 동안 공부할 거야 타이머 해줘", "{d} 뒤에 알람 울려줘",
        "{d} 지나면 말해줘", "타이머 {d} 설정", "{d} 카운트다운 해줘", "{d} 뒤에 깨워줘",
        "{d}만 잘게 깨워줘", "빨래 {d} 남았어 알려줘",
    ])
    return t.format(d=d), {"a": "timer", "sec": sec}


QUERIES = ["고양이 영상", "김치찌개 레시피", "강남 맛집", "축구 하이라이트", "비트코인 가격", "영화 순위",
           "홈트 루틴", "다이어트 식단", "제주도 여행 코스", "부산 숙소", "노트북 추천", "갤럭시 꿀팁",
           "영어 회화", "코딩 강의", "로또 당첨 번호", "야구 경기 결과", "오늘 뉴스", "환율", "미세먼지",
           "버스 시간표", "지하철 노선도", "근처 약국", "근처 카페", "강아지 훈련법", "캠핑 장비",
           "피아노 연주", "롤 하이라이트", "먹방", "브이로그", "요가", "명상 음악", "수면 음악",
           "공부할 때 듣는 노래", "자전거 추천", "주말 가볼 만한 곳", "아이폰 갤럭시 비교", "주식 시세",
           "삼성전자 주가", "에어프라이어 요리", "닭가슴살 요리", "파스타 만드는 법", "빨래 냄새 없애는 법",
           "벌레 퇴치법", "운전면허 시험", "토익 공부법", "청년 지원금", "연말정산 방법", "택배 조회",
           "고속버스 예매", "KTX 시간표", "날씨 예보", "손흥민 골", "뉴진스 무대", "아이유 콘서트",
           "레고 조립", "종이접기", "마술 배우기", "기타 코드", "엑셀 함수", "파이썬 기초", "포토샵 강좌"]
MUSIC = ["아이유", "뉴진스", "BTS", "에스파", "임영웅", "세븐틴", "블랙핑크", "르세라핌", "아이브",
         "성시경", "악뮤", "데이식스", "잔나비", "이무진", "태연"]
QUESTIONS = [  # 사실을 묻는 질문은 지어내지 말고 검색으로 넘긴다
    ("오늘 환율 얼마야", "오늘 환율"), ("비트코인 지금 얼마야", "비트코인 시세"), ("손흥민 몇 살이야", "손흥민 나이"),
    ("광합성이 뭐야", "광합성"), ("서울에서 부산까지 몇 킬로야", "서울 부산 거리"),
    ("오늘 야구 누가 이겼어", "오늘 야구 결과"), ("이번 주 로또 번호 뭐야", "이번 주 로또 번호"),
    ("미국 대통령 누구야", "미국 대통령"), ("대한민국 인구 몇 명이야", "대한민국 인구"),
    ("블랙홀이 뭐야", "블랙홀"), ("김치 유통기한 얼마나 돼", "김치 유통기한"), ("감기 빨리 낫는 법", "감기 빨리 낫는 법"),
    ("근처에 약국 어디 있어", "근처 약국"), ("지금 문 연 병원 있어?", "지금 문 연 병원"),
    ("오늘 미세먼지 어때", "오늘 미세먼지"), ("MBTI가 뭐야", "MBTI"),
    ("에펠탑 높이가 얼마야", "에펠탑 높이"), ("세종대왕 언제 태어났어", "세종대왕 출생"),
    ("요즘 볼만한 영화 뭐 있어", "요즘 볼만한 영화"), ("강남역 가는 길 알려줘", "강남역 가는 길"),
    ("파이썬 리스트 정렬 어떻게 해", "파이썬 리스트 정렬"), ("1달러 몇 원이야", "달러 환율"),
    ("오늘 무슨 날이야", "오늘 무슨 날"), ("삼성전자 주가 얼마야", "삼성전자 주가"),
]


def gen_search():
    r = R.random()
    if r < 0.2:
        cmd, q = pick(QUESTIONS)
        return cmd, {"a": "search", "q": q, "in": "google" if "파이썬" in q else "naver"}
    if r < 0.33:
        artist = pick(MUSIC)
        q = f"{artist} 노래" if R.random() < 0.7 else f"{artist} 신곡"
        t = pick(["{q} 틀어줘", "{q} 들려줘", "유튜브에서 {q} 틀어줘", "{q} 듣고 싶어", "{q} 좀 틀어봐"])
        return t.format(q=q), {"a": "search", "q": q, "in": "youtube"}
    q = pick(QUERIES)
    engine = pick(["youtube", "youtube", "naver", "naver", "google", "none"])
    if engine == "youtube":
        yt = pick(["유튜브", "유튭", "유투브"])
        t = pick(["{yt}에서 {q} 찾아줘", "{yt}에서 {q} 보여줘", "{yt}로 {q} 틀어줘", "{yt}에 {q} 검색해줘",
                  "{q} {yt}에서 찾아봐", "{yt} {q} 검색", "{yt}에서 {q} 좀 보여줄래", "{q} 영상 {yt}에서 보여줘"])
        return t.format(yt=yt, q=q), {"a": "search", "q": q, "in": "youtube"}
    if engine == "google":
        t = pick(["구글에서 {q} 검색해줘", "{q} 구글링 해줘", "구글에 {q} 찾아봐", "{q} 구글에서 검색",
                  "구글로 {q} 알아봐줘"])
        return t.format(q=q), {"a": "search", "q": q, "in": "google"}
    if engine == "naver":
        t = pick(["네이버에서 {q} 검색해줘", "네이버에 {q} 찾아봐", "{q} 네이버에서 찾아줘", "네이버 {q} 검색",
                  "네이버로 {q} 알아봐줘"])
        return t.format(q=q), {"a": "search", "q": q, "in": "naver"}
    t = pick(["{q} 검색해줘", "{q} 찾아줘", "{q} 찾아봐", "{q} 알아봐줘", "{q} 검색", "{q} 좀 검색해볼래",
              "{q} 알려줘", "{q} 정보 찾아줘"])
    return t.format(q=q), {"a": "search", "q": q, "in": "naver"}


BUTTONS = ["확인", "취소", "다음", "이전", "로그인", "허용", "거부", "건너뛰기", "보내기", "좋아요", "구독",
           "재생", "닫기", "더보기", "설치", "열기", "동의", "저장", "전송", "업데이트", "나중에", "예", "아니요",
           "계속", "시작하기", "완료", "삭제", "편집", "공유", "검색", "새로고침", "결제하기", "장바구니",
           "구매하기", "알림 받기", "모두 동의", "회원가입", "비밀번호 찾기", "광고 건너뛰기", "전체 보기"]


# 개인 장소: 앱은 별칭도 알아듣지만 정답은 대표 이름으로 쓴다 (폰비서 1.0.2 규격)
PERSONAL_PLACES = {
    "집": ["집", "우리 집", "우리집", "내 집", "저희 집", "울집"],
    "회사": ["회사", "우리 회사", "직장", "사무실"],
    "학교": ["학교"],
    "본가": ["본가", "부모님 댁", "부모님 집"],
    "친정": ["친정"],
    "시댁": ["시댁"],
    "처가": ["처가", "처갓집"],
}
PLACES = ["강남역", "서울역", "부산역", "홍대입구역", "인천공항", "김포공항", "롯데월드", "코엑스", "해운대",
          "경복궁", "남산타워", "이마트", "홈플러스", "스타벅스", "올리브영", "다이소", "시청", "판교역", "수원역",
          "대전역", "동대구역", "광주 터미널", "고속버스터미널", "에버랜드", "한강공원", "헬스장",
          "스타벅스 역삼점", "이마트 성수점", "롯데마트 잠실점", "서울대병원", "잠실야구장", "명동", "광화문",
          "서울 강남구 테헤란로 123", "부산 해운대구 해운대해변로 264", "경기 성남시 분당구 판교역로 235",
          "대구 중구 동성로 10"]
NEARBY = ["근처 약국", "근처 편의점", "가까운 병원", "가까운 주유소", "근처 주차장", "가까운 지하철역"]
NAV_APPS = {"tmap": ["티맵", "T맵"], "kakaonavi": ["카카오내비", "카카오 내비"],
            "naver": ["네이버 지도", "네이버지도", "네이버 맵"], "kakaomap": ["카카오맵", "카카오 맵", "카카오 지도"],
            "google": ["구글 지도", "구글맵", "구글 맵"]}
NAV_TEMPLATES = [
    "{to}까지 안내해줘", "{to} 가는 길 알려줘", "{to}{ro} 길 안내 시작해", "{to}까지 내비 켜줘",
    "{to} 가자", "{to}{ro} 가는 길 찾아줘", "{to} 어떻게 가", "{to}까지 길 좀 찾아줘",
    "{to}{ro} 안내해줘", "{to}까지 얼마나 걸려", "{to} 길 안내", "{to}{ro} 출발",
    "지금 {to} 가야 돼 길 알려줘", "{to}까지 운전해서 갈 거야", "{to} 내비 찍어줘", "{to}{ro} 가는 중이야 안내 좀",
]
NAV_PERSONAL_NATURAL = [  # 규칙이 못 잡는 자연스러운 말
    ("집", ["퇴근하자 {x}까지 안내 부탁", "{x}에 가고 싶다 길 알려줘", "이제 {x} 가야겠다 안내해줘",
           "피곤해 {x} 가자", "{x}{ro} 빨리 가는 길 알려줘", "오늘은 일찍 {x} 들어갈래 길 안내 해줘"]),
    ("회사", ["{x} 늦겠다 빨리 가는 길", "출근하자 {x}까지 안내해", "{x} 가는 길 막히나 안내해줘"]),
    ("본가", ["{x} 가는 중이야 내비 좀", "이번 주말에 {x} 간다 길 안내 해줘", "{x}까지 얼마나 걸리나 안내해줘"]),
    ("친정", ["{x} 가야 돼 길 안내해줘", "애들 데리고 {x} 간다 안내 부탁"]),
    ("시댁", ["{x} 가야 해 길 좀 알려줘", "명절이라 {x} 간다 안내해줘"]),
    ("처가", ["{x} 가는 길 안내해줘", "장인어른 댁 가야 돼 {x}까지 안내"]),
    ("학교", ["{x} 늦었다 빨리 가는 길", "{x}까지 안내해줘 수업 늦겠어"]),
]
NAV_EMPTY = ["내비 켜줘", "내비게이션 켜줘", "네비 켜줘", "운전할 거야 길 안내 켜줘", "길 안내 시작해줘",
             "운전하게 내비 좀 켜줘", "길 좀 찾아야 돼", "길 찾기 해줘", "운전 시작할게 내비 켜", "길 안내 앱 켜줘",
             "차 탔어 내비 켜줘", "드라이브 갈 거야 내비 좀"]


def _ro(x):
    return josa(x, "으로/로")[len(x):]


def gen_nav():
    r = R.random()
    if r < 0.15:  # 목적지 없이 내비만
        if R.random() < 0.25:
            via, names = pick(list(NAV_APPS.items()))
            app = pick(names)
            t = pick(["{a}{ro} 길 안내 시작해", "{a}{ro} 안내해줘", "{a} 켜서 길 안내해줘"])
            return t.format(a=app, ro=_ro(app)), {"a": "nav", "to": "", "via": via}
        return pick(NAV_EMPTY), {"a": "nav", "to": ""}
    if r < 0.40:  # 개인 장소 (별칭 -> 대표 이름)
        canon, aliases = pick(list(PERSONAL_PLACES.items()))
        x = pick(aliases)
        natural = dict(NAV_PERSONAL_NATURAL).get(canon)
        t = pick(natural) if natural and R.random() < 0.5 else pick(NAV_TEMPLATES)
        cmd = t.replace("{x}", "{to}").format(to=x, ro=_ro(x))
        to = canon
    elif r < 0.50:  # 근처 장소
        to = pick(NEARBY)
        t = pick(["{to} 안내해줘", "{to}까지 길 알려줘", "{to} 가는 길 찾아줘", "{to}{ro} 데려가줘", "{to} 찾아서 안내해줘"])
        cmd = t.format(to=to, ro=_ro(to))
    else:
        to = pick(PLACES)
        cmd = pick(NAV_TEMPLATES).format(to=to, ro=_ro(to))
    if R.random() < 0.2:  # 말에 내비 앱 이름이 있을 때만 via
        via, names = pick(list(NAV_APPS.items()))
        app = pick(names)
        t = pick(["{a}{ro} {d} 가자", "{a} 켜서 {d}까지 안내해줘", "{d}까지 {a}{ro} 길 찾아줘", "{a}{ro} {d} 안내해줘"])
        said = pick(PERSONAL_PLACES[to]) if to in PERSONAL_PLACES else to
        return t.format(a=app, ro=_ro(app), d=said), {"a": "nav", "to": to, "via": via}
    return cmd, {"a": "nav", "to": to}


def gen_tap():
    b = pick(BUTTONS)
    t = pick(["{b} 눌러줘", "{b} 버튼 눌러", "{b} 클릭해줘", "{b} 터치해", "{b} 좀 눌러줄래", "{b} 눌러",
              "화면에 {b} 있지? 그거 눌러", "'{b}' 눌러줘", "{b} 버튼 좀 눌러줘", "{b} 탭해줘", "{b} 선택해줘",
              "{b} 버튼 클릭", "저기 {b} 눌러줘"])
    return t.format(b=b), {"a": "tap", "text": b}


TYPE_TEXTS = ["안녕하세요", "맛집", "오늘 저녁 뭐 먹지", "감사합니다", "서울역", "강남역 카페", "생일 축하해",
              "내일 회의 몇 시야", "잘 부탁드립니다", "확인했습니다", "지금 갈게", "아이유 노래", "부산 여행",
              "택배 언제 와요", "네 알겠습니다", "고양이 사료 추천", "주말에 시간 돼?", "010 1234 5678",
              "도착하면 연락 줘", "수고하셨습니다", "오늘 날씨", "김치찌개 레시피", "좋은 하루 보내세요"]


def gen_type():
    x = pick(TYPE_TEXTS)
    t = pick(["{x} 입력해줘", "'{x}'라고 써줘", "{x}라고 입력해", "검색창에 {x} 쳐줘", "여기에 {x} 적어줘",
              "{x} 타이핑해줘", "'{x}' 입력", "입력창에 {x} 써줘", "{x}라고 적어", "글자 입력해줘 {x}",
              "칸에 {x} 넣어줘"])
    return t.format(x=x), {"a": "type", "text": x}


def gen_scroll():
    if R.random() < 0.55:
        cmd = pick(["아래로 내려줘", "스크롤 내려", "더 내려줘", "밑으로 내려", "스크롤 다운", "아래로 스크롤",
                    "좀 더 내려봐", "화면 내려줘", "다음 내용 보여줘", "밑에 뭐 있어? 내려줘", "쭉 내려줘",
                    "페이지 내려줘", "아래 보여줘", "내려"])
        return cmd, {"a": "scroll", "dir": "down"}
    cmd = pick(["위로 올려줘", "스크롤 올려", "다시 올려줘", "위로 올려", "스크롤 업", "위로 스크롤", "좀 올려봐",
                "화면 올려줘", "맨 위로 올려줘", "아까 거 다시 보여줘 올려서", "위에 다시 보자", "올려"])
    return cmd, {"a": "scroll", "dir": "up"}


KEY_PHRASES = {
    "back": ["뒤로 가줘", "뒤로가기", "뒤로", "이전 화면으로", "뒤로 가", "백 버튼 눌러줘", "전 화면으로 돌아가줘",
             "나가기", "이전으로 돌아가"],
    "home": ["홈으로 가줘", "홈 화면", "홈 버튼 눌러", "바탕화면으로", "메인 화면으로 가줘", "홈으로", "첫 화면으로 가줘",
             "다 닫고 홈으로"],
    "recents": ["최근 앱 보여줘", "최근 실행한 앱", "멀티태스킹 화면", "켜져 있는 앱 보여줘", "최근 앱",
                "열려 있는 앱 목록 보여줘"],
    "notifications": ["알림창 내려줘", "알림 보여줘", "알림 온 거 확인하자", "알림창 열어", "알림 뭐 왔어",
                      "상단바 내려줘", "알림 센터 열어줘"],
    "lock": ["화면 잠가줘", "화면 꺼줘", "폰 잠금", "화면 잠금", "폰 잠가", "잠금 화면으로", "화면 좀 꺼줄래"],
    "screenshot": ["캡처해줘", "스크린샷 찍어", "화면 캡처", "이 화면 저장해줘", "스샷 찍어줘", "화면 찍어줘",
                   "캡쳐", "지금 화면 캡처해"],
    "quick_settings": ["빠른 설정 열어줘", "상단바 끝까지 내려줘", "빠른 설정창 보여줘", "퀵 패널 열어"],
}


def gen_key():
    k = pick(list(KEY_PHRASES) + ["back", "home"])
    return pick(KEY_PHRASES[k]), {"a": "key", "k": k}


VOLUME_PHRASES = {
    "up": ["소리 키워줘", "볼륨 올려", "소리 좀 크게", "잘 안 들려", "소리가 작아", "볼륨 업", "소리 더 키워",
           "음량 올려줘", "크게 해줘 소리", "소리 좀 올려줄래"],
    "down": ["소리 줄여줘", "볼륨 낮춰", "너무 시끄러워", "소리 좀 작게", "소리가 너무 커", "볼륨 다운", "음량 줄여줘",
             "귀 아파 소리 줄여", "조금만 작게 해줘"],
    "mute": ["무음으로 해줘", "소리 꺼줘", "음소거", "무음 모드", "조용히 해야 돼 무음으로", "소리 다 꺼",
             "음소거 해줘", "회의 들어가 무음으로 바꿔줘", "매너모드로 해줘"],
}


def gen_volume():
    d = pick(list(VOLUME_PHRASES))
    return pick(VOLUME_PHRASES[d]), {"a": "volume", "dir": d}


def gen_flash():
    if R.random() < 0.65:
        return pick(["플래시 켜줘", "손전등 켜줘", "후레쉬 켜", "어두워서 안 보여", "불 좀 켜줘", "손전등",
                     "플래시", "깜깜해", "라이트 켜줘", "너무 어두워 아무것도 안 보여", "열쇠 찾게 불 좀 비춰줘",
                     "랜턴 켜줘"]), {"a": "flash", "on": True}
    return pick(["플래시 꺼줘", "손전등 꺼", "후레쉬 꺼줘", "이제 불 꺼도 돼", "라이트 꺼", "플래시 끄기",
                 "손전등 이제 꺼줘", "밝아졌어 플래시 꺼"]), {"a": "flash", "on": False}


SETTINGS_PHRASES = {
    "wifi": ["와이파이 켜줘", "와이파이 설정", "와이파이 꺼줘", "와이파이 연결해줘", "와파 켜", "와이파이 잡아줘",
             "무선 인터넷 설정 열어줘"],
    "bluetooth": ["블루투스 켜줘", "블루투스 설정", "블루투스 꺼", "이어폰 연결하게 블루투스 켜줘", "블투 켜줘",
                  "스피커 연결하게 블루투스"],
    "internet": ["데이터 켜줘", "모바일 데이터 켜", "인터넷이 안 돼", "데이터 꺼줘", "인터넷 연결 설정",
                 "데이터 설정 열어줘", "인터넷 켜줘"],
    "display": ["화면 밝기 조절", "화면이 너무 어두워", "화면 좀 밝게", "화면 너무 밝아", "밝기 설정", "화면 밝기 낮춰줘",
                "디스플레이 설정"],
    "battery": ["배터리 얼마나 남았어", "배터리 설정", "절전 모드 켜줘", "배터리 확인", "배터리 아껴줘",
                "충전 얼마나 됐어"],
    "sound": ["소리 설정", "벨소리 바꾸고 싶어", "진동 설정", "소리 설정 열어줘", "알림음 바꾸고 싶어"],
    "main": ["설정 열어줘", "설정 들어가줘", "설정", "설정 앱 켜줘", "환경설정 열어"],
}


def gen_settings():
    p = pick(list(SETTINGS_PHRASES))
    return pick(SETTINGS_PHRASES[p]), {"a": "settings", "p": p}


def gen_read():
    return pick(["화면 읽어줘", "이거 뭐라고 써 있어?", "지금 화면에 뭐 있어", "글씨가 작아서 안 보여 읽어줘",
                 "여기 뭐라고 쓰여 있어", "이 화면 읽어줄래", "화면 내용 읽어줘", "읽어줘", "소리 내서 읽어줘",
                 "이 글 좀 읽어줘", "무슨 내용인지 읽어줘"]), {"a": "read"}


def gen_time():
    return pick(["지금 몇 시야", "몇 시지", "시간 알려줘", "지금 시간", "몇 시야", "지금 몇 시 몇 분이야",
                 "시간 좀 알려줄래", "현재 시각", "몇 시 됐어", "지금 몇 시쯤 됐어"]), {"a": "time"}


def gen_none():
    nf = name_forms()
    if R.random() < 0.1:
        users, replies = persona.UNCLEAR
    else:
        users, replies = pick(persona.SMALL_TALK)
    return pick(users).format(**nf), {"a": "none", "say": pick(replies).format(**nf)}


# ---------------------------------------------------------------- 돌려 말하기
# 앱은 정형 문장을 규칙으로 먼저 처리하고, 규칙이 못 잡은 자연스러운 말만 AI에게 넘긴다.
# 그래서 이런 문장을 많이 넣는다.

NATURAL = [
    (["앞이 하나도 안 보여", "정전됐나 봐 아무것도 안 보여", "계단이 너무 깜깜하다", "가방 안이 안 보여 좀 비춰봐",
      "침대 밑에 뭐 떨어뜨렸는데 안 보여", "밤길이라 무서워 불 좀", "차 안에서 뭐 찾아야 되는데 어두워",
      "열쇠 구멍이 안 보여"], {"a": "flash", "on": True}),
    (["이제 밝아서 괜찮아", "다 찾았어 불 꺼도 돼", "눈부셔 그 불 좀 꺼", "찾았다 이제 됐어 불 꺼"],
     {"a": "flash", "on": False}),
    (["하나도 안 들리네", "목소리가 너무 작게 들려", "영상 소리가 안 들려", "밖이라 시끄러워서 안 들려",
      "뭐라는지 하나도 안 들려"], {"a": "volume", "dir": "up"}),
    (["옆 사람이 쳐다봐", "귀 아파", "애기 자고 있어 소리 좀", "밤이라 너무 시끄럽다", "지하철인데 소리가 다 들려"],
     {"a": "volume", "dir": "down"}),
    (["도서관 들어왔어", "영화 시작한다", "회의 들어간다", "수업 시작했어", "지금 장례식장이야", "시험 보러 들어가"],
     {"a": "volume", "dir": "mute"}),
    (["와이파이가 자꾸 끊겨", "와이파이 연결이 안 돼", "집 와이파이 잡고 싶어", "카페 와이파이 연결할래"],
     {"a": "settings", "p": "wifi"}),
    (["이어폰이 연결이 안 돼", "차랑 폰 연결하고 싶어", "갤럭시 버즈 연결할래", "스피커랑 연결해야 돼",
      "워치랑 연결이 끊겼어"], {"a": "settings", "p": "bluetooth"}),
    (["유튜브가 안 켜져 인터넷 문제인가", "데이터가 안 터져", "인터넷이 너무 느려", "밖에서 인터넷이 안 돼"],
     {"a": "settings", "p": "internet"}),
    (["눈부셔 화면 좀 어둡게", "화면이 잘 안 보여 밝게 해줘", "밤이라 화면이 너무 밝아", "햇빛 때문에 화면이 안 보여"],
     {"a": "settings", "p": "display"}),
    (["배터리 빨리 닳네", "충전 얼마나 남았지", "배터리가 금방 없어져", "폰이 곧 꺼질 것 같아"],
     {"a": "settings", "p": "battery"}),
    (["전화 와도 소리가 안 나", "벨소리가 너무 커", "진동이 너무 약해", "알림 소리 바꾸고 싶어"],
     {"a": "settings", "p": "sound"}),
    (["잘못 눌렀어 돌아가", "아 이거 아니야 전으로", "실수로 들어왔네", "여기 아니야 돌아가자"],
     {"a": "key", "k": "back"}),
    (["처음 화면으로 돌아가고 싶어", "다 끄고 처음으로", "앱 말고 바탕화면 보여줘", "이 앱 그만 볼래 나가자"],
     {"a": "key", "k": "home"}),
    (["아까 쓰던 앱으로 가고 싶어", "방금 보던 앱 다시 열래", "앱 전환하고 싶어", "뭐 켜져 있는지 보자"],
     {"a": "key", "k": "recents"}),
    (["방금 뭐 알림 왔는데", "누가 연락했나 보자", "알림 온 거 뭐야", "아까 뭐 왔던데 보여줘"],
     {"a": "key", "k": "notifications"}),
    (["폰 잠깐 내려놓을게 잠가줘", "누가 볼까 봐 화면 꺼줘", "나 잠깐 자리 비워 잠가", "이제 폰 그만 볼래 꺼줘"],
     {"a": "key", "k": "lock"}),
    (["이 화면 나중에 보게 저장해줘", "이거 증거로 남겨야 돼 찍어줘", "이 대화 저장해 두고 싶어 캡처",
      "이거 친구한테 보여주게 찍어놔"], {"a": "key", "k": "screenshot"}),
    (["밑에 내용 더 보고 싶어", "다음 거 더 보여줘", "아래에 뭐 더 있어?", "계속 읽고 싶어 넘겨줘"],
     {"a": "scroll", "dir": "down"}),
    (["아까 위에 있던 거 다시 보자", "방금 지나간 거 다시 보여줘", "처음 부분 다시 보고 싶어", "너무 내려갔다 다시"],
     {"a": "scroll", "dir": "up"}),
    (["눈이 침침해서 글씨가 안 보여", "이거 뭐라고 쓴 거야 읽어줘", "운전 중이라 화면 못 봐 읽어줘",
      "안경을 안 써서 안 보여 읽어줄래", "글씨가 너무 작다"], {"a": "read"}),
    (["약속 늦었나? 지금 몇 시야", "벌써 시간이 이렇게 됐나", "버스 놓친 거 아니야? 몇 시지", "점심시간 됐나",
      "퇴근 시간 얼마나 남았지"], {"a": "time"}),
]

TIMER_CONTEXT = ["라면 물 올렸어 {d} 재줘", "계란 삶는 중인데 {d} 뒤에 말해줘", "낮잠 {d}만 잘게", "팩 붙였어 {d} 뒤에 알려줘",
                 "빨래 끝나려면 {d} 남았대", "고기 재우는 중이야 {d} 뒤에 알려줘", "{d} 동안 집중할 거야",
                 "주차 {d}만 할 거야 알려줘", "{d} 뒤에 약 먹어야 돼", "{d}만 쉬었다가 다시 할래", "오븐에 넣었어 {d}"]
ALARM_CONTEXT = ["내일 일찍 출근해야 돼 {w}에", "{w}에 일어나야 하는데 깨워줄 수 있어?", "출근하게 {w}에 좀 깨워",
                 "{w}에 약속 있어 알람 맞춰줘", "내일 시험이라 {w}에는 꼭 일어나야 돼", "{w}에 약 먹어야 하니까 알려줘",
                 "{w} 회의 잊지 않게 알람"]
CALL_CONTEXT = ["{w} 목소리 듣고 싶다", "{w} 잘 지내나 궁금하네 전화 한 통 해야겠다", "{w}{h} 급하게 할 말 있어 전화",
                "{w}{h} 연락 좀 해봐야겠어 전화로", "오랜만에 {w}{h} 안부 전화 해야지", "{w} 지금 통화 되나 걸어봐"]
SMS_CONTEXT = ["{w}{h} {i}고 전해줘", "{w}{h} {i}고 알려줘 문자로", "{w}{h} 나 {i}고 말 좀 해줘", "{w}{h} {i}고 연락 남겨줘"]


def gen_natural():
    r = R.random()
    if r < 0.55:
        users, action = pick(NATURAL)
        return pick(users), dict(action)
    if r < 0.68:
        sec = 60 * R.choice([1, 2, 3, 3, 4, 5, 7, 10, 15, 20, 25, 30, 40, 45]) + R.choice([0, 0, 0, 30])
        return pick(TIMER_CONTEXT).format(d=_say_duration(sec)), {"a": "timer", "sec": sec}
    if r < 0.80:
        h = R.randint(5, 22)
        m = pick([0, 0, 30, 15, 45, 10, 20, 40, 50])
        period, h12 = _period_hour(h)
        when = f"{period} " + _say_hour(h12) + _say_minute(m)
        return pick(ALARM_CONTEXT).format(w=when), {"a": "alarm", "h": h, "m": m}
    if r < 0.90:
        who = pick([p for p in PEOPLE if p not in ("집", "회사", "경비실", "관리사무소")])
        hante = "께" if who in ELDERS and R.random() < 0.5 else pick(["한테", "에게"])
        return pick(CALL_CONTEXT).format(w=who, h=hante), {"a": "call", "who": who}
    who = pick([p for p in PEOPLE if p not in ("집", "회사", "경비실", "관리사무소")])
    hante = "께" if who in ELDERS and R.random() < 0.5 else pick(["한테", "에게"])
    msg, indirect = pick([m for m in MESSAGES if m[1]])
    return pick(SMS_CONTEXT).format(w=who, h=hante, i=indirect), {"a": "sms", "who": who, "text": msg}


GENERATORS = {  # 이름: (함수, 기본 개수)
    "open": (gen_open, 750), "call": (gen_call, 400), "sms": (gen_sms, 500), "alarm": (gen_alarm, 650),
    "timer": (gen_timer, 400), "search": (gen_search, 650), "tap": (gen_tap, 220), "type": (gen_type, 220),
    "scroll": (gen_scroll, 120), "key": (gen_key, 220), "volume": (gen_volume, 160), "flash": (gen_flash, 120),
    "settings": (gen_settings, 200), "nav": (gen_nav, 450), "read": (gen_read, 80), "time": (gen_time, 70),
    "none": (gen_none, 900), "natural": (gen_natural, 1300),
}


# ---------------------------------------------------------------- 실행


def build(scale=1.0, seed=42):
    R.seed(seed)
    seen = {}
    rows = []
    for kind, (fn, count) in GENERATORS.items():
        target = max(1, int(count * scale))
        made, tries = 0, 0
        while made < target and tries < target * 30:
            tries += 1
            cmd, action = fn()
            cmd = ac.sanitize(re.sub(r"\s+", " ", decorate(cmd)).strip())
            out = ac.to_json(action)
            if cmd in seen:
                if seen[cmd] != out and kind != "none":
                    raise ValueError(f"같은 말에 정답이 둘: {cmd!r} -> {seen[cmd]} / {out}")
                continue
            ok, why = ac.validate(action)
            if not ok:
                raise ValueError(f"앱이 거절할 정답: {cmd!r} -> {out} ({why})")
            if ac.extract_json(out + ac.QWEN_END) != out:
                raise ValueError(f"앱이 JSON을 못 꺼냄: {out}")
            seen[cmd] = out
            rows.append({"command": cmd, "output": out, "kind": kind})
            made += 1
    R.shuffle(rows)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--val", type=float, default=0.05, help="검증용으로 떼어둘 비율")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "dataset"))
    args = ap.parse_args()

    rows = build(args.scale, args.seed)
    n_val = int(len(rows) * args.val)
    val, train = rows[:n_val], rows[n_val:]

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, part in (("train", train), ("val", val)):
        with open(out / f"{name}.jsonl", "w", encoding="utf-8") as f:
            for r in part:
                f.write(json.dumps({"command": r["command"], "output": r["output"]}, ensure_ascii=False) + "\n")

    counts = Counter(r["kind"] for r in rows)
    with open(out / "samples.md", "w", encoding="utf-8") as f:
        f.write(f"# 학습 데이터 미리보기\n\n이름: {persona.NAME} / 전체 {len(rows)}개 "
                f"(학습 {len(train)}, 검증 {len(val)}) / seed {args.seed}\n\n")
        f.write("| 종류 | 개수 |\n|---|---|\n")
        for k, _ in GENERATORS.items():
            f.write(f"| {k} | {counts[k]} |\n")
        for k in GENERATORS:
            f.write(f"\n## {k}\n\n")
            for r in [r for r in rows if r["kind"] == k][:12]:
                f.write(f"- `{r['command']}` → `{r['output']}`\n")
    print(f"{len(rows)}개 생성 (학습 {len(train)}, 검증 {len(val)}) -> {out}")
    for k in GENERATORS:
        print(f"  {k:9s} {counts[k]}")


if __name__ == "__main__":
    main()
