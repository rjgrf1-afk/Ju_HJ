"""채널별 설정 (12/1 채널 주인 승인: 인도네시아어 두 번째 채널).

환경 변수 NS_CHANNEL=id 로 실행하면 인도네시아어 채널용으로 만든다(기본 ko = 지금 한국 채널).
- 출력 폴더·기록 파일에 '_id'가 붙는다(output_one_id/, history_id.json 등). 한국 채널 파일은 건드리지 않는다.
- 문제를 고르는 씨앗에 채널 이름을 섞어, 같은 날 두 채널에 같은 문제가 올라가지 않게 한다.
- 화면 글자는 make_short.draw_text가 T()로 바꾼다.
- 업로드 토큰은 YT_REFRESH_TOKEN_ID (채널 주인이 새 채널을 골라 발급).
"""
import os

CH = os.environ.get("NS_CHANNEL", "ko")
SUFFIX = "" if CH == "ko" else f"_{CH}"
SEED = "" if CH == "ko" else f"{CH}-"
TOKEN_ENV = "YT_REFRESH_TOKEN" + ("" if CH == "ko" else f"_{CH.upper()}")
NAME = {"ko": "눈썰미 연구소", "id": "Tes Mata Jeli"}[CH]
HANDLE = {"ko": "@nunsseulmi_lab", "id": ""}[CH]
# 낮 한 문제 공개 시각(KST). 인도네시아는 오후 4시(WIB) = 한국 18시 (12/2 연구: Quiz Catch가 매일 16시 WIB)
ONE_HOUR = {"ko": 12, "id": 18}[CH]

# 12/4: 채널마다 고유한 색 조합(research/2026-12-03.md — 한 틀에서 찍어 낸 두 채널로 보이지 않게). 없으면 make_short 기본값
THEMES = {
    "id": [  # (배경 위, 배경 아래, 강조색)
        ((0, 70, 80), (0, 150, 140), (255, 200, 0)),
        ((120, 40, 10), (230, 110, 30), (255, 240, 120)),
        ((10, 50, 90), (20, 110, 200), (255, 210, 60)),
        ((40, 20, 80), (150, 40, 160), (120, 255, 220)),
    ],
}

TEXT = {
    "id": {
        "다른 하나를 찾아라!": "Cari yang berbeda!",
        "8초 안에 찾으면 상위 1%": "Temukan dalam 8 detik!",
        "정답!": "Jawaban!",
        "3단계 성공하면 상위 1%": "Lolos 3 level = top 1%",
        "이거 찾을 수 있어요?": "Bisakah kamu menemukannya?",
        "마지막 3단계 문제": "Soal level 3",
        "3단계 · 극악": "Level 3 · Sangat sulit",
        "2단계 · 보통": "Level 2 · Sedang",
        "1단계 · 쉬움": "Level 1 · Mudah",
        "1단계부터 도전!": "Mulai dari level 1!",
        "보너스 퀴즈!": "Kuis bonus!",
        "3초 안에 맞혀 보세요": "Jawab dalam 3 detik",
        "매일 저녁 8시 새 문제": "Soal baru setiap hari",
        "친구한테도 보내 보세요": "Kirim ke temanmu!",
        "구독하면 내일은 더 어렵게!": "Subscribe, besok lebih sulit!",
        "친구한테도 보여 주세요": "Tunjukkan ke temanmu!",
        "구독하면 다음 착시도 바로!": "Subscribe, ada ilusi baru lagi!",
        "구독하고 내일도 도전!": "Subscribe & main lagi besok!",
        "몇 단계까지 찾았어요?": "Sampai level berapa?",
        "댓글로 알려주세요": "Tulis di komentar!",
        "다른 3개를 찾아라!": "Cari 3 yang berbeda!",
        "3개 다 찾으면 상위 1%": "Temukan ketiganya = top 1%",
        "3개 찾기 · 극악": "Cari 3 · Sangat sulit",
        "몇 개 찾았어요?": "Berapa yang kamu temukan?",
        "어느 쪽으로 돌아요?": "Berputar ke arah mana?",
        "시계 방향? 반시계 방향?": "Searah jarum jam? Atau sebaliknya?",
        "도움 화면": "Petunjuk",
        "시계 방향으로 보면": "Kalau searah jarum jam",
        "반시계 방향으로 보면": "Kalau berlawanan arah",
        "앞쪽을 밝게 칠했어요": "Bagian depan dibuat terang",
        "Which way is she spinning?": "Otakmu yang memilih arahnya",
        "Which way is it spinning?": "Otakmu yang memilih arahnya",
        "Now flip it with your mind": "Tips: fokus pada satu bagian",
        "FIND THE ODD ONE": "TANTANGAN HARI INI",
        "BONUS QUIZ": "KUIS BONUS",
        "이제 생각만으로": "Coba sekarang",
        "방향을 바꿔 보세요!": "Balik arahnya di pikiranmu!",
        "처음엔 어느 쪽이었나요? 댓글로!": "Awalnya ke mana? Tulis di komentar!",
        "매주 월·수·토 새 착시": "Ilusi baru Senin, Rabu & Sabtu",
        "구독하고 또 만나요!": "Subscribe ya!",
        "눈썰미 연구소": "Tes Mata Jeli",
        "매일 저녁 6시 · 5초 안에 다른 하나 찾기": "Setiap hari · Cari yang berbeda dalam 5 detik!",
    },
}


def T(s):
    return TEXT.get(CH, {}).get(s, s)


def localize_default(meta):
    """한국 채널이 아니면 기본 제목·설명·언어를 그 채널 언어로 바꾸고 한국어는 번역으로 둔다."""
    if CH == "ko" or CH not in meta.get("localizations", {}):
        return meta
    loc = meta["localizations"].pop(CH)
    meta["localizations"]["ko"] = {"title": meta["title"], "description": meta["description"]}
    meta["title"], meta["description"] = loc["title"], loc["description"]
    meta["defaultLanguage"] = CH
    meta["channel"] = CH
    return meta
