"""판정용 숫자: 형식별 조회·좋아요·순구독과 하루 조회를 한 번에 낸다 (읽기 전용, 12/24 1월 운영 방향).

    python3 shorts/judge.py --since 2026-12-24 --until 2027-01-09 [--base-since 2026-12-07 --base-until 2026-12-20]

읽는 법
- 분석 자료(순구독·넘기지 않고 본 비율)는 3~4일 늦다. 덜 찬 주의 순구독은 실제보다 크게 낮게 나온다
  (9주차 보고서 0.20명 → 자료가 다 찬 뒤 0.56명). 채널 전체 순구독은 '구독자 집계' 줄을 먼저 본다.
- 형식 하나는 8편 이상일 때만 판정한다. '편수 부족'이 붙은 줄은 참고만.
"""
import argparse
import glob
import json
import statistics as S
from datetime import date, timedelta
from pathlib import Path

import requests

from upload import access_token

ROOT = Path(__file__).resolve().parent
MIN_N = 8
KO = {"number": "숫자", "mirror": "좌우반전", "emoji": "그림", "icon": "아이콘", "color": "색", "hard": "그림"}


def kind(v, meta):
    m, slot = meta.get(v["id"], ({}, "")); f, t = m.get("format"), v["title"]
    if f == "names":
        return "틀린 이름 3개"
    if f == "scene":
        return {"change": "뭐가 바뀌었을까", "witness": "목격자 테스트"}[m["mode"]]
    if f == "ox":
        return "O/X"
    if f == "place":
        return {"spelling": "맞춤법", "capital": "나라-수도"}.get(m["rounds"][0]["theme"], "지명")
    if f == "spin" or "착시" in t:
        return "착시"
    if slot == "긴 영상":
        return slot
    if "3개" in t:
        return "3개 찾기"
    k = (m.get("rounds") or [{}])[-1].get("kind")
    return f"{slot} {KO.get(k, k)}" if k else "초기(기록 없음)"


def table(videos, an, meta, a, b):
    g = {}
    for v in videos:
        if v["privacyStatus"] == "public" and a <= v["publishedAt"][:10] <= b:
            for k in (kind(v, meta), "[저녁 전체]" if v["publishedAt"][11:13] == "11" else "[낮 전체]" if v["publishedAt"][11:13] == "03" else None):
                if k:
                    g.setdefault(k, []).append(v)
    print(f"\n{a} ~ {b} 공개분\n{'형식':<16}편수  조회중앙  좋아요/천  순구독/천  넘기지않음")
    for k, l in sorted(g.items(), key=lambda t: (t[0][0] != "[", -len(t[1]))):
        tv = sum(v["views"] for v in l) or 1
        x = [an[v["id"]] for v in l if v["id"] in an]
        av = sum(r[0] for r in x)
        sub = f"{sum(r[2] - r[3] for r in x) / av * 1000:8.2f}  {sum(r[1] for r in x) / av * 100:8.0f}%" if av else "    자료 없음"
        print(f"{k:<16}{len(l):>3}  {S.median(v['views'] for v in l):>7,.0f}  {sum(v['likes'] for v in l) / tv * 1000:>8.1f}  {sub}"
              + ("" if len(l) >= MIN_N else "   (편수 부족)") + (f"   (분석 {len(x)}편만)" if len(x) < len(l) else ""))

    print("참고(판정 기준 아님): 공개 3일 넘은 편 중 300회 미만 = 시험 노출을 못 받은 편, 3,000회 이상 = 통과한 편 (research/2026-12-26.md)")
    old = (date.today() - timedelta(3)).isoformat()
    for k in ("[낮 전체]", "[저녁 전체]"):
        l = [v["views"] for v in g.get(k, []) if v["publishedAt"][:10] <= old]
        ok = [x for x in l if x >= 300]
        if l:
            print(f"  {k} {len(l)}편: 300 미만 {len(l) - len(ok)} · 3,000 이상 {sum(x >= 3000 for x in l)} · 노출받은 편 중앙 {S.median(ok) if ok else 0:,.0f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", required=True)
    ap.add_argument("--base-since", default="2026-12-07")
    ap.add_argument("--base-until", default="2026-12-20")
    a = ap.parse_args()
    h = {"Authorization": f"Bearer {access_token()}"}

    def ga(**p):
        r = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", params={"ids": "channel==MINE", **p}, headers=h, timeout=60)
        r.raise_for_status()
        return r.json().get("rows", [])
    today = date.today().isoformat()
    an = {r[0]: r[1:] for r in ga(startDate="2026-10-19", endDate=today, dimensions="video", maxResults=200, sort="-views",
                                  metrics="views,engagedViews,subscribersGained,subscribersLost")}
    day = ga(startDate="2026-10-19", endDate=today, dimensions="day", sort="day", metrics="views,subscribersGained,subscribersLost")
    stats = {Path(f).stem: json.loads(Path(f).read_text()) for f in sorted(glob.glob(str(ROOT / "stats" / "*.json")))}
    meta = {}
    for d, slot in (("output", "저녁"), ("output_one", "낮"), ("output_long", "긴 영상")):
        for f in (ROOT / d).glob("*/metadata.json"):
            m = json.loads(f.read_text())
            if m.get("videoId"):
                meta[m["videoId"]] = (m, slot)
    videos = stats[max(stats)]["videos"]
    print(f"조회·좋아요: {max(stats)} 아침 통계 · 분석 자료: {day[-1][0]}까지")
    for s, u in ((a.base_since, a.base_until), (a.since, a.until)):
        table(videos, an, meta, s, u)
        x = [r for r in day if s <= r[0] <= u]
        n = (date.fromisoformat(u) - date.fromisoformat(s)).days + 1
        if x:
            print(f"하루 조회 평균 {sum(r[1] for r in x) / len(x):,.0f}회 (분석 자료 {len(x)}/{n}일)")
        end = (date.fromisoformat(u) + timedelta(1)).isoformat()  # 그날 아침 집계 ~ 끝난 다음 날 아침 집계
        i, j = [k for k in stats if k <= s], [k for k in stats if k <= end]
        if i and j and max(j) > max(i):
            c0, c1 = stats[max(i)]["channel"], stats[max(j)]["channel"]
            ds, dv = c1["subscribers"] - c0["subscribers"], c1["views"] - c0["views"]
            print(f"구독자 집계 {max(i)}→{max(j)}: +{ds}명 / {dv:,}회 = 1,000회당 {ds / max(1, dv) * 1000:.2f}명 (목표 1.0)")


if __name__ == "__main__":
    main()
