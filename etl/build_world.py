"""「세계 속 한국」 데이터.

결합
  - UN 세계인구전망 2024 (1950~2100, 국가별 연령 구조·출산율·중위연령)
    → 나라 간 시차: "다른 나라가 지금 한국의 고령화 수준이었던 때는 몇 년 전인가"
    → 한국이 세계 순위에서 몇 위인지, 언제 1위가 되는지
  - 이 사이트 인구 추계(korea.json, 내국인) → 같은 시차를 우리 엔진으로도 계산
  - UN 세계인구전망 과거 판(1998~2022)의 한국 전망 + 통계청 실제 출생·합계출산율(births.json)
    → "UN은 한국 출산율을 얼마나 틀렸나" (외부 예측 채점)

원자료(data/raw/wpp)는 로컬에만 있다. 없으면 None을 돌려 기존 world.json을 유지한다.
내려받기: python etl/wpp.py fetch
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import wpp

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "src" / "data"
Y0, Y1 = 1950, 2100
KOR = "KOR"

# 비교 나라: ISO3 → (한국어 이름, 묶음)
PEERS = {
    "KOR": ("한국", "asia"),
    "JPN": ("일본", "asia"),
    "TWN": ("대만", "asia"),
    "HKG": ("홍콩", "asia"),
    "SGP": ("싱가포르", "asia"),
    "CHN": ("중국", "asia"),
    "THA": ("태국", "asia"),
    "ITA": ("이탈리아", "europe"),
    "ESP": ("스페인", "europe"),
    "DEU": ("독일", "europe"),
    "FRA": ("프랑스", "europe"),
    "SWE": ("스웨덴", "europe"),
    "GBR": ("영국", "europe"),
    "USA": ("미국", "america"),
}
WORLD_LOC = "900"
# 세계 순위에서 앞에 나올 수 있는 나라의 한국어 이름 (없으면 UN 영문 이름)
KO_NAMES = {
    **{k: v[0] for k, v in PEERS.items()},
    "PRI": "푸에르토리코", "PRT": "포르투갈", "GRC": "그리스", "FIN": "핀란드", "BGR": "불가리아", "HRV": "크로아티아",
    "LVA": "라트비아", "LTU": "리투아니아", "SVN": "슬로베니아", "MLT": "몰타", "CUB": "쿠바", "ALB": "알바니아",
    "BIH": "보스니아", "CRI": "코스타리카", "POL": "폴란드", "UKR": "우크라이나", "MDA": "몰도바", "ROU": "루마니아",
    "SRB": "세르비아", "AUT": "오스트리아", "CZE": "체코", "HUN": "헝가리", "EST": "에스토니아", "MAC": "마카오",
    "MKD": "북마케도니아", "SVK": "슬로바키아", "BLR": "벨라루스", "CHE": "스위스", "NLD": "네덜란드", "BEL": "벨기에",
    "DNK": "덴마크", "NOR": "노르웨이", "CAN": "캐나다", "AUS": "호주", "NZL": "뉴질랜드", "MUS": "모리셔스",
    "URY": "우루과이", "CHL": "칠레", "ARE": "아랍에미리트", "QAT": "카타르", "KWT": "쿠웨이트", "BHR": "바레인",
    "OMN": "오만", "MNG": "몽골", "VNM": "베트남", "IRN": "이란", "PRK": "북한", "GEO": "조지아", "ARM": "아르메니아",
    "IRL": "아일랜드", "ISR": "이스라엘", "RUS": "러시아", "TUR": "튀르키예", "COL": "콜롬비아", "BRA": "브라질",
    "ARG": "아르헨티나", "MEX": "멕시코", "IND": "인도", "MYS": "말레이시아", "JAM": "자메이카", "PAN": "파나마",
}
MIN_POP = 1000  # 순위는 인구 100만 명(천 명 단위 1000) 이상 나라만


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


# ── UN 2024: 나라별 연도별 지표 ──────────────────────────────────
def load_2024():
    ind = defaultdict(dict)  # iso → year → {...}
    names, types = {}, {}
    for r in wpp.rows(wpp.RAW / "2024" / "WPP2024_Demographic_Indicators_Medium.csv.gz"):
        iso = r["ISO3_code"] or ("WLD" if r["LocID"] == WORLD_LOC else None)
        if not iso:
            continue
        y = int(r["Time"])
        names[iso], types[iso] = r["Location"], r["LocTypeID"]
        ind[iso][y] = {"pop": f(r["TPopulation1July"]), "tfr": f(r["TFR"]), "medianAge": f(r["MedianAgePop"]),
                       "lex": f(r["LEx"]), "births": f(r["Births"])}
    age = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0.0, 0.0]))  # iso → year → [0-14, 15-64, 65+, 80+]
    for r in wpp.rows(wpp.RAW / "2024" / "WPP2024_PopulationByAge5GroupSex_Medium.csv.gz"):
        iso = r["ISO3_code"] or ("WLD" if r["LocID"] == WORLD_LOC else None)
        if not iso:
            continue
        a, v = int(r["AgeGrpStart"]), f(r["PopTotal"]) or 0.0
        g = age[iso][int(r["Time"])]
        g[0 if a < 15 else 1 if a < 65 else 2] += v
        if a >= 80:
            g[3] += v
    for iso, ys in age.items():
        for y, (k, w, o, o80) in ys.items():
            tot = k + w + o
            if tot and y in ind[iso]:
                ind[iso][y].update({"oldShare": o / tot, "old80Share": o80 / tot, "workShare": w / tot,
                                    "oldDep": o / w * 100 if w else None})
    return ind, names, types


# ── 시차: 같은 값에 도달한 해의 차이 ─────────────────────────────
def cross_year(series: dict, v: float, up: bool):
    """series(연도→값)가 처음으로 v에 도달한 해(선형 보간, 소수). 1950년에 이미 넘었으면 None."""
    ys = sorted(y for y in series if series[y] is not None)
    if not ys:
        return None
    first = series[ys[0]]
    if (first >= v) if up else (first <= v):
        return None
    for a, b in zip(ys, ys[1:]):
        va, vb = series[a], series[b]
        if (vb >= v) if up else (vb <= v):
            return a + (v - va) / (vb - va) * (b - a) if vb != va else b
    return None


def lag_series(kor: dict, other: dict, up: bool, start=1970):
    """한국이 해마다 새로 도달한 값(최고·최저 갱신)을 다른 나라가 언제 처음 겪었는지 → 시차(년).
    양수: 그 나라가 먼저 겪음(한국이 뒤따름). 음수: 한국이 먼저. 그 나라가 2100년까지 못 가면 None."""
    out = {}
    best = None
    for y in sorted(kor):
        v = kor[y]
        if v is None:
            continue
        if best is not None and ((v <= best) if up else (v >= best)):
            continue  # 새 기록이 아닌 해는 건너뜀 (한국이 처음 도달한 해만)
        best = v
        if y < start:
            continue
        t = cross_year(other, v, up)
        if t is not None:
            out[y] = round(y - t, 1)
    return out


def series_of(ind, iso, key, lo=Y0, hi=Y1):
    return {y: ind[iso][y][key] for y in range(lo, hi + 1) if y in ind[iso] and ind[iso][y].get(key) is not None}


def rank_of(ind, types, key, year, desc=True):
    rows = [(iso, ind[iso][year][key]) for iso in ind if types.get(iso) == "4" and year in ind[iso]
            and (ind[iso][year].get("pop") or 0) >= MIN_POP and ind[iso][year].get(key) is not None]
    rows.sort(key=lambda r: -r[1] if desc else r[1])
    return rows


def ko(iso, names):
    return KO_NAMES.get(iso, names.get(iso, iso))


# ── 과거 UN 전망 채점 ────────────────────────────────────────────
def un_revisions():
    """판별 한국(410) 중위 전망: 합계출산율·출생아(천 명). 과거 판은 5년 구간, 2022·2024판은 해마다."""
    revs = {}
    for rev in wpp.ARCHIVE_REVS:
        rows = [r for r in wpp.rows(wpp.archive_path(rev, "indicators")) if r["LocID"] == "410" and r["Variant"] == "Medium"]
        if rev == 2022:
            revs[rev] = {"kind": "annual", "rows": [{"from": int(r["Time"]), "to": int(r["Time"]) + 1, "tfr": f(r["TFR"]), "births": f(r["Births"])} for r in rows]}
        else:
            revs[rev] = {"kind": "period", "rows": [{"from": int(r["Time"][:4]), "to": int(r["Time"][5:]), "tfr": f(r["TFR"]), "births": f(r["Births"])} for r in rows]}
    rows = [r for r in wpp.rows(wpp.RAW / "2024" / "WPP2024_Demographic_Indicators_Medium.csv.gz") if r["LocID"] == "410"]
    revs[2024] = {"kind": "annual", "rows": [{"from": int(r["Time"]), "to": int(r["Time"]) + 1, "tfr": f(r["TFR"]), "births": f(r["Births"])} for r in rows]}
    pop = {}
    for rev in wpp.ARCHIVE_REVS:
        pop[rev] = {int(r["Time"]): f(r["PopTotal"]) for r in wpp.rows(wpp.archive_path(rev, "pop"))
                    if r["LocID"] == "410" and r["Variant"] == "Medium" and r["Time"].isdigit() and f(r["PopTotal"]) is not None}
    pop[2024] = {int(r["Time"]): f(r["TPopulation1July"]) for r in rows if f(r["TPopulation1July"]) is not None}
    return revs, pop


def first_proj(rev: int, kind: str) -> int:
    """그 판이 나왔을 때 아직 오지 않은 첫 구간의 시작 연도 (발표 연도 이후만 채점)."""
    return rev if kind == "annual" else rev + (-rev) % 5


def period_actual(series: dict, a: int, b: int, total: bool):
    """UN 5년 구간(a년 7월 ~ b년 6월)에 맞춘 실제값: 양 끝 해는 반만 센다. total=True면 합, 아니면 평균."""
    ys = range(a, b + 1)
    if any(y not in series for y in ys):
        return None
    w = {y: (0.5 if y in (a, b) else 1.0) for y in ys}
    s = sum(series[y] * w[y] for y in ys)
    return s if total else s / (b - a)


def grade(revs, act_births, act_tfr, nowcast):
    out = []
    for rev, d in sorted(revs.items()):
        fp = first_proj(rev, d["kind"])
        for r in d["rows"]:
            if r["from"] < fp or r["from"] > 2030:
                continue
            if d["kind"] == "annual":
                y = r["from"]
                at, ab = act_tfr.get(y), act_births.get(y)
                pending = at is None and y in nowcast
                if pending:
                    at, ab = nowcast[y]["tfr"], nowcast[y]["births"]
                pb = r["births"] * 1000 if r["births"] is not None else None
            else:
                at = period_actual(act_tfr, r["from"], r["to"], False)
                ab = period_actual(act_births, r["from"], r["to"], True)
                pending = False
                pb = r["births"] * 1000 if r["births"] is not None else None
            if at is None:
                continue
            out.append({"rev": rev, "from": r["from"], "to": r["to"], "kind": d["kind"], "ahead": r["from"] - rev,
                        "tfr": round(r["tfr"], 3), "tfrActual": round(at, 3), "tfrErr": round(r["tfr"] / at - 1, 4),
                        "births": round(pb) if pb else None, "birthsActual": round(ab) if ab else None,
                        "birthsErr": round(pb / ab - 1, 4) if pb and ab else None, "nowcast": pending})
    return out


def hedgehog(revs, key="tfr", until=2050):
    """판별 전망선(연 단위). 5년 구간 값은 구간 가운데 해(a+2)에 두고 그 사이를 직선으로 잇는다."""
    out = {}
    for rev, d in sorted(revs.items()):
        fp = first_proj(rev, d["kind"])
        pts = []
        for r in d["rows"]:
            if r[key] is None or r["from"] < fp - (5 if d["kind"] == "period" else 1):
                continue
            x = r["from"] + 2 if d["kind"] == "period" else r["from"]
            v = r[key] * (1000 / (r["to"] - r["from"]) if key == "births" else 1)  # 출생아: 연평균 명
            pts.append((x, v))
        pts = [p for p in pts if p[0] <= until]
        line = {}
        for (xa, va), (xb, vb) in zip(pts, pts[1:]):
            for x in range(xa, xb):
                line[x] = va + (vb - va) * (x - xa) / (xb - xa)
        if pts:
            line[pts[-1][0]] = pts[-1][1]
        # 그 판이 이미 알고 있던 마지막 실측 구간 뒤부터만 (전망 부분)
        out[rev] = {x: round(v, 3 if key == "tfr" else 0) for x, v in sorted(line.items()) if x >= fp - (2 if d["kind"] == "period" else 0)}
    return out


def load_json(name):
    try:
        return json.loads((DATA / f"{name}.json").read_text())
    except (OSError, ValueError):
        return None


def static_part():
    """UN 원자료에서만 나오는 부분 (원자료가 있을 때만 다시 계산)."""
    ind, names, types = load_2024()
    keys = ("oldShare", "old80Share", "workShare", "oldDep", "medianAge", "tfr", "lex", "pop")
    digits = {"oldShare": 4, "old80Share": 4, "workShare": 4, "oldDep": 1, "medianAge": 1, "tfr": 3, "lex": 1, "pop": 0}
    peers = list(PEERS) + ["WLD"]
    countries = [{
        "iso": iso, "name": "세계" if iso == "WLD" else PEERS[iso][0], "group": "world" if iso == "WLD" else PEERS[iso][1],
        "series": {k: {y: round(v, digits[k]) for y, v in series_of(ind, iso, k).items()} for k in keys},
    } for iso in peers]

    # 시차 (한국 기준)
    lags = {k: {iso: lag_series(series_of(ind, KOR, k), series_of(ind, iso, k), up) for iso in PEERS if iso != KOR}
            for k, up in UP.items()}
    # 같은 문턱을 넘은 해
    TH = {"oldShare": [0.07, 0.14, 0.20, 0.30, 0.40], "tfr": [2.1, 1.5, 1.3, 1.0], "medianAge": [30, 40, 50, 55]}
    thresholds = {k: [{"v": v, "years": {iso: (round(t) if (t := cross_year(series_of(ind, iso, k), v, UP[k])) is not None else None) for iso in peers}}
                      for v in vs] for k, vs in TH.items()}

    def overtake(k, other="JPN"):  # 같은 해 값으로 한국이 일본을 앞지르는 첫해
        ks, os_ = series_of(ind, KOR, k), series_of(ind, other, k)
        return next((y for y in range(1990, Y1 + 1) if y in ks and y in os_ and ((ks[y] > os_[y]) if UP[k] else (ks[y] < os_[y]))), None)
    overtakes = {k: overtake(k) for k in ("oldShare", "old80Share", "medianAge", "oldDep")}

    # 세계 순위 (인구 100만 이상)
    ranks = {}
    for k, desc in (("oldShare", True), ("medianAge", True), ("oldDep", True), ("tfr", False)):
        rk, ld = {}, {}
        for y in range(Y0, Y1 + 1):
            rows = rank_of(ind, types, k, y, desc)
            pos = next((i + 1 for i, (iso, _) in enumerate(rows) if iso == KOR), None)
            if pos:
                rk[y] = pos
                ld[y] = [ko(rows[0][0], names), round(rows[0][1], digits[k])]
        ranks[k] = {"rank": rk, "n": len(rank_of(ind, types, k, 2025, desc)), "leader": ld,
                    "first1": next((y for y in sorted(rk) if rk[y] == 1), None)}
    race = {"names": [PEERS[i][0] for i in PEERS], "iso": list(PEERS),
            "frames": [{"label": y, "values": [round(ind[i][y]["oldShare"], 4) for i in PEERS]} for y in range(1960, Y1 + 1, 5)]}
    tops = {y: [{"iso": i, "name": ko(i, names), "v": round(v, 4)} for i, v in rank_of(ind, types, "oldShare", y)[:10]] for y in (2025, 2050, 2075, 2100)}

    revs, upop = un_revisions()
    pop_revs = [{"rev": r, "pop2045": round(p[2045] * 1000), "pop2050": round(p[2050] * 1000) if p.get(2050) else None,
                 "pop2020": round(p[2020] * 1000) if p.get(2020) else None,
                 "peakYear": max(p, key=p.get), "peak": round(max(p.values()) * 1000)} for r, p in sorted(upop.items())]
    est = upop[2024]
    for pr in pop_revs:
        pr["err2020"] = round(pr["pop2020"] / (est[2020] * 1000) - 1, 4) if pr["pop2020"] else None
    return {
        "countries": countries, "lags": lags, "thresholds": thresholds, "overtakes": overtakes, "ranks": ranks,
        "race": race, "tops": tops,
        "un": {
            "revs": sorted(revs),
            "rows": {r: d for r, d in sorted(revs.items())},  # 판별 한국 중위 전망 원값 (CI에서 다시 채점할 때 씀)
            "hedgeTfr": hedgehog(revs, "tfr"),
            "hedgeBirths": hedgehog(revs, "births"),
            "pop": pop_revs,
            # 판별 한국 총인구 전망선 (명). 2024판은 2023년까지 추정을 실측 대용으로 쓴다
            "popLines": {r: {y: round(v * 1000) for y, v in sorted(p.items()) if 1995 <= y <= 2060 and (r == 2024 or y >= r)} for r, p in sorted(upop.items())},
            "now": {r["from"]: {"tfr": round(r["tfr"], 3), "births": round(r["births"] * 1000)} for r in revs[2024]["rows"] if 2023 <= r["from"] <= 2030},
        },
    }


UP = {"oldShare": True, "old80Share": True, "medianAge": True, "oldDep": True, "tfr": False}


def build():
    prev = load_json("world")
    if wpp.available():
        st = static_part()
    elif prev:
        print("  UN WPP 원자료 없음 → 기존 world.json의 UN 부분을 쓰고 채점·엔진 비교만 다시 계산")
        st = prev
        st["un"]["rows"] = {int(r): d for r, d in st["un"]["rows"].items()}
    else:
        print("  UN WPP 원자료와 기존 world.json이 모두 없음 (python etl/wpp.py fetch)")
        return None
    cty = {c["iso"]: c for c in st["countries"]}
    ser = lambda iso, k: {int(y): v for y, v in cty[iso]["series"][k].items()}

    # 이 사이트 추계(내국인)와 비교: 같은 일본 시차를 우리 엔진으로
    korea = load_json("korea")
    engine = None
    if korea:
        nat = korea["national"]
        es = {s: {int(y): {"oldShare": v["oldShare"], "medianAge": v["medianAge"], "oldDep": v["oldDep"]} for y, v in nat[s].items()} for s in nat}
        jp = ser("JPN", "oldShare")
        engine = {"series": es, "baseYear": korea["meta"]["baseYear"],
                  "lagJPN": {y: round(y - t, 1) for y, v in es["mid"].items() if (t := cross_year(jp, v["oldShare"], True)) is not None},
                  "overtakeJPN": next((y for y, v in sorted(es["mid"].items()) if y in jp and v["oldShare"] > jp[y]), None)}

    # UN 과거 판 채점: 실제 출생·합계출산율(통계청)과 올해 나우캐스트
    births = load_json("births")
    act_b = {int(y): v for y, v in births["annual"]["births"].items()}
    act_t = {int(y): v for y, v in births["annual"]["tfr"].items()}
    h, now_y = births["headline"], births["meta"]["year"]
    nowcast = {now_y: {"tfr": h["tfr"], "births": h["births"]}} if now_y not in act_t else {}
    graded = grade(st["un"]["rows"], act_b, act_t, nowcast)
    done = [g for g in graded if not g["nowcast"]]
    by_rev = {}
    for g in done:
        by_rev.setdefault(g["rev"], g)  # 판별 첫 채점 구간 (발표 직후 5년 또는 첫해)

    kor, jpn = ser(KOR, "oldShare"), ser("JPN", "oldShare")
    km = ser(KOR, "medianAge")
    rk = st["ranks"]
    headline = {
        "oldShare2025": kor[2025], "oldShareJPN2025": jpn[2025], "oldShare2050": kor[2050], "oldShareJPN2050": jpn[2050],
        "lagJPN2025": st["lags"]["oldShare"]["JPN"].get(2025, st["lags"]["oldShare"]["JPN"].get("2025")),
        "overtakeJPN": st["overtakes"]["oldShare"],
        "rank2025": rk["oldShare"]["rank"].get(2025, rk["oldShare"]["rank"].get("2025")),
        "rank2050": rk["oldShare"]["rank"].get(2050, rk["oldShare"]["rank"].get("2050")),
        "tfrFirst1": rk["tfr"]["first1"], "medianAge2025": km[2025], "medianAge2050": km[2050],
        "unOverCount": sum(1 for g in done if g["tfrErr"] > 0), "unGraded": len(done),
        "unTfrMae": round(sum(abs(g["tfrErr"]) for g in done) / len(done), 4) if done else None,
    }
    out = {k: v for k, v in st.items() if k not in ("meta", "headline", "engine")}
    out["un"] = {**st["un"], "graded": graded, "byRev": [by_rev[r] for r in sorted(by_rev)],
                 "nowcast": {"year": now_y, **nowcast[now_y]} if nowcast else None}
    return {
        "meta": {
            "unRev": 2024, "years": [Y0, Y1], "minPop": MIN_POP * 1000,
            "sources": [
                "UN 경제사회국 인구국, World Population Prospects 2024 (인구통계 지표·5세별 인구, 중위 전망)",
                "UN World Population Prospects 1998~2022년 판 (기간별 지표·총인구, 중위 전망)",
                "통계청 인구동향조사 출생아 수·합계출산율 (KOSIS DT_1B8000G, births.json)",
                "이 사이트 인구 추계 (korea.json, 주민등록 내국인)",
            ],
        },
        "headline": headline,
        "engine": engine,
        **out,
    }


if __name__ == "__main__":
    import run_all
    r = build()
    if r:
        run_all.write("world", r)
        import pprint
        pprint.pprint(r["headline"])
        pprint.pprint({k: v for k, v in r["engine"].items() if k != "series"})
