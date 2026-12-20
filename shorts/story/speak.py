"""대본 글자 → 읽을 글자. 숫자를 한글로 풀어 쓴다(복제 목소리가 숫자를 엉뚱하게 읽기 때문, 12/20 시험).

- 1947년 → 천구백사십칠 년, 4400만 → 사천사백만, 6월 → 유월, 10월 → 시월
- 개수(명·개·가지·번)는 대본에 처음부터 한글로 쓴다(세 명).
- AI → 에이아이
"""
import re

D = "영일이삼사오육칠팔구"


def _under10000(n):
    out = ""
    for unit, v in (("천", 1000), ("백", 100), ("십", 10)):
        q, n = divmod(n, v)
        if q:
            out += ("" if q == 1 else D[q]) + unit
    if n:
        out += D[n]
    return out


def sino(n):
    if n == 0:
        return "영"
    parts = []
    for unit, v in (("억", 10 ** 8), ("만", 10 ** 4)):
        q, n = divmod(n, v)
        if q:
            parts.append(_under10000(q) + unit)
    if n:
        parts.append(_under10000(n))
    return "".join(parts)


def spoken(text):
    t = text.replace("AI", "에이아이").replace("'", "").replace("\"", "")
    t = re.sub(r"(?<!\d)6월", "유월", t)
    t = re.sub(r"(?<!\d)10월", "시월", t)
    t = re.sub(r"(\d+)~(\d+)", lambda m: f"{m.group(1)}에서 {m.group(2)}", t)
    t = re.sub(r"(\d+)년대", lambda m: sino(int(m.group(1))) + " 년대", t)
    t = re.sub(r"(\d+)년", lambda m: sino(int(m.group(1))) + " 년", t)
    t = re.sub(r"\d+", lambda m: sino(int(m.group(0))), t)
    t = t.replace(" · ", ", ")
    return t


if __name__ == "__main__":
    for s in ["2024년 10월, 노벨", "1947년 12월 6일", "약 4400만 달러", "1970~80년대", "1위", "약 10년 동안", "2018년, AI의"]:
        print(s, "→", spoken(s))
