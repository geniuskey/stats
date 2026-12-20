"""「OECD 속 한국」 데이터: 사이트의 각 주제를 OECD 38개 회원국과 나란히 놓는다.

출처
  - OECD Data Explorer (SDMX API, sdmx.oecd.org) — 임금·노동시간·성별 임금격차·소득분배·연금·보건·교육·가계부채
  - 세계은행 World Development Indicators API — 출산율·고령 인구·기대수명·제조업·R&D·자영업·교사 1인당 학생

계산
  - 나라마다 가장 최근 값(기준 연도에서 5년 안)을 고르고, 높은 순 순위·OECD 단순 평균·중앙값을 구한다.
  - 해마다 회원국 70% 이상이 값을 낸 해만 그해 순위와 평균을 계산해 한국 순위의 변화를 본다.
  - trend=True인 지표(연간 노동시간)는 출처가 나라 사이 같은 해 수준 비교에 맞지 않다고 밝히므로
    순위·평균·다른 나라 값을 만들지 않고 한국의 시계열만 남긴다.

인증키가 필요 없는 공개 API라 CI에서도 받는다. 지표 하나를 받지 못하면 직전 intl.json의
그 지표를 그대로 쓴다(사이트가 빈칸이 되지 않게).
원자료 캐시: data/raw/intl/ (--fresh면 다시 받음)
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import statistics
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "raw" / "intl"
OUT = ROOT / "src" / "data" / "intl.json"
FRESH = "--fresh" in sys.argv
RUN_START = time.time()
Y0 = 2000
COVER = 0.7  # 그해 순위·평균을 내려면 회원국 중 이만큼이 값을 내야 함
STALE = 5    # 기준 연도보다 이만큼 넘게 오래된 값은 비교에서 뺌

# OECD 38개 회원국 (2021년 코스타리카 가입 이후)
MEMBERS = {
    "AUS": "호주", "AUT": "오스트리아", "BEL": "벨기에", "CAN": "캐나다", "CHL": "칠레", "COL": "콜롬비아",
    "CRI": "코스타리카", "CZE": "체코", "DNK": "덴마크", "EST": "에스토니아", "FIN": "핀란드", "FRA": "프랑스",
    "DEU": "독일", "GRC": "그리스", "HUN": "헝가리", "ISL": "아이슬란드", "IRL": "아일랜드", "ISR": "이스라엘",
    "ITA": "이탈리아", "JPN": "일본", "KOR": "한국", "LVA": "라트비아", "LTU": "리투아니아", "LUX": "룩셈부르크",
    "MEX": "멕시코", "NLD": "네덜란드", "NZL": "뉴질랜드", "NOR": "노르웨이", "POL": "폴란드", "PRT": "포르투갈",
    "SVK": "슬로바키아", "SVN": "슬로베니아", "ESP": "스페인", "SWE": "스웨덴", "CHE": "스위스", "TUR": "튀르키예",
    "GBR": "영국", "USA": "미국",
}
PEERS = ["KOR", "JPN", "USA", "DEU", "FRA", "GBR"]  # 추이 그림에 넣는 나라

OECD = "https://sdmx.oecd.org/public/rest/data"
WB = "https://api.worldbank.org/v2"

SRC_OECD = "OECD Data Explorer"
SRC_WB = "세계은행 World Development Indicators"

# ── 지표 ──────────────────────────────────────────────────
# src: ("oecd", 데이터흐름, 키, {차원: 값}) 또는 ("wb", 지표 코드)
# scale: 원자료에 곱할 값 (퍼센트는 0.01을 곱해 비율로 저장 → 화면에서 % 표기)
# fmt: pct | pct1 | dec1 | dec2 | int | man (화면 표기), unit: 숫자 뒤에 붙는 말
# pages: 이 지표를 보여 줄 사이트 페이지 (첫 번째가 대표)
# trend: True면 순위 없이 한국 추세만 (caveat에 그 까닭을 적는다)
INDICATORS = [
    # 인구
    dict(key="tfr", label="합계출산율", unit="명", fmt="dec2", pages=["korea", "births"],
         desc="여성 1명이 평생 낳을 것으로 예상되는 아이 수",
         src=("wb", "SP.DYN.TFRT.IN"), srcName=f"{SRC_WB} (SP.DYN.TFRT.IN)"),
    dict(key="old", label="65세 이상 인구 비율", fmt="pct1", scale=0.01, pages=["korea", "care"],
         desc="전체 인구 중 65세 이상",
         src=("wb", "SP.POP.65UP.TO.ZS"), srcName=f"{SRC_WB} (SP.POP.65UP.TO.ZS)"),
    dict(key="lifeExp", label="기대수명", unit="세", fmt="dec1", pages=["retire", "korea"],
         desc="그해 태어난 아이가 살 것으로 예상되는 햇수",
         src=("wb", "SP.DYN.LE00.IN"), srcName=f"{SRC_WB} (SP.DYN.LE00.IN)"),
    # 일과 소득
    dict(key="wage", label="평균 연봉", unit="달러", fmt="man", pages=["wage", "me"],
         desc="전일제 환산 근로자 1인당 연평균 임금, 구매력(PPP) 환산·불변가격 달러",
         src=("oecd", "OECD.ELS.SAE,DSD_EARNINGS@AV_AN_WAGE,", "all", {"UNIT_MEASURE": "USD_PPP", "PRICE_BASE": "Q"}),
         srcName=f"{SRC_OECD}: Average annual wages"),
    dict(key="hours", label="연간 노동시간", unit="시간", fmt="int", pages=["wage", "industry"],
         desc="취업자 1인당 연간 실제 노동시간",
         src=("oecd", "OECD.ELS.SAE,DSD_HW@DF_AVG_ANN_HRS_WKD,", "all", {"WORKER_STATUS": "_T"}),
         srcName=f"{SRC_OECD}: Average annual hours actually worked per worker",
         trend=True,
         caveat="OECD는 이 자료가 나라마다 원자료와 계산 방식이 달라 같은 해의 수준을 나라끼리 견주기에는 맞지 않고, "
                "한 나라의 시간에 따른 변화를 보는 데 쓰라고 밝힙니다. 그래서 순위를 매기지 않고 한국의 추세만 봅니다."),
    dict(key="gwg", label="성별 임금격차", fmt="pct1", scale=0.01, pages=["wage"],
         desc="전일제 남성 중위임금 대비 남녀 중위임금 차이",
         src=("oecd", "OECD.ELS.SAE,DSD_EARNINGS@GENDER_WAGE_GAP,", "all", {"AGGREGATION_OPERATION": "MEDIAN"}),
         srcName=f"{SRC_OECD}: Gender wage gap"),
    dict(key="gini", label="소득 지니계수", fmt="dec2", pages=["me"],
         desc="처분가능소득(가구원 수 보정) 불평등, 0이면 완전 평등·1이면 한 사람이 다 가짐",
         src=("oecd", "OECD.WISE.INE,DSD_WISE_IDD@DF_IDD,", "all", {"MEASURE": "INC_DISP_GINI", "AGE": "_T", "METHODOLOGY": "METH2012", "DEFINITION": "D_CUR"}),
         srcName=f"{SRC_OECD}: Income distribution database"),
    dict(key="poverty", label="상대 빈곤율", fmt="pct1", scale=0.01, pages=["me"],
         desc="처분가능소득이 중위소득의 50% 미만인 사람의 비율",
         src=("oecd", "OECD.WISE.INE,DSD_WISE_IDD@DF_IDD,", "all", {"MEASURE": "PR_INC_DISP", "AGE": "_T", "POVERTY_LINE": "PL_50", "METHODOLOGY": "METH2012", "DEFINITION": "D_CUR"}),
         srcName=f"{SRC_OECD}: Income distribution database"),
    dict(key="debt", label="가계부채", fmt="pct", scale=0.01, pages=["housing"],
         desc="가계(비영리단체 포함) 부채 ÷ 순처분가능소득",
         src=("oecd", "OECD.SDD.NAD,DSD_FIN_DASH@DF_FIN_DASH_S1M,", "all", {"MEASURE": "LES1M_FD4", "UNIT_MEASURE": "PT_B6N_S1M", "FREQ": "A"}),
         srcName=f"{SRC_OECD}: Financial indicators dashboard, households"),
    # 노후
    dict(key="oldPoverty", label="66세 이상 빈곤율", fmt="pct1", scale=0.01, pages=["retire"],
         desc="66세 이상 중 처분가능소득이 중위소득의 50% 미만인 사람의 비율",
         src=("oecd", "OECD.WISE.INE,DSD_WISE_IDD@DF_IDD,", "all", {"MEASURE": "PR_INC_DISP", "AGE": "Y_GT65", "POVERTY_LINE": "PL_50", "METHODOLOGY": "METH2012", "DEFINITION": "D_CUR"}),
         srcName=f"{SRC_OECD}: Income distribution database"),
    dict(key="nrr", label="연금 소득대체율", fmt="pct1", scale=0.01, pages=["retire"],
         desc="평균임금 근로자가 지금 일을 시작해 정년까지 일하면 받을 의무 연금 ÷ 은퇴 전 세후 소득 (남성)",
         src=("oecd", "OECD.ELS.SPD,DSD_PAG@DF_PRR,", "all", {"MEASURE": "NPRR100", "SEX": "M", "OPTIONALITY": "M"}),
         srcName=f"{SRC_OECD}: Pension replacement rates"),
    dict(key="exitAge", label="실제 은퇴 나이 (남성)", unit="세", fmt="dec1", pages=["retire"],
         desc="노동시장에서 실제로 물러나는 평균 나이",
         src=("oecd", "OECD.ELS.SPD,DSD_PAG@DF_PAG,", "all", {"MEASURE": "ELMEA", "SEX": "M"}),
         srcName=f"{SRC_OECD}: Pensions at a glance"),
    # 의료
    dict(key="phys", label="인구 1,000명당 의사", unit="명", fmt="dec1", pages=["care"],
         desc="실제 진료하는 의사(임상 의사) 수",
         src=("oecd", "OECD.ELS.HD,DSD_HEALTH_EMP_REAC@DF_PHYS,", "all", {"UNIT_MEASURE": "10P3HB", "HEALTH_PROF_ACTIVITY_STATUS": "P"}),
         srcName=f"{SRC_OECD}: Health statistics, physicians"),
    dict(key="consult", label="1인당 연간 외래 진료", unit="회", fmt="dec1", pages=["care"],
         desc="의사 대면 진료 횟수, 1인당 1년",
         src=("oecd", "OECD.ELS.HD,DSD_HEALTH_PROC@DF_CONSULT,", "all", {"OCCUPATION": "OC221", "CONSULTATION_TYPE": "CIP"}),
         srcName=f"{SRC_OECD}: Health statistics, consultations"),
    dict(key="beds", label="인구 1,000명당 병상", unit="개", fmt="dec1", pages=["care"],
         desc="병원 병상 수 (요양병원 포함)",
         src=("oecd", "OECD.ELS.HD,DSD_HEALTH_REAC_HOSP@DF_BEDS_SECT,", "all", {"MEASURE": "HB", "UNIT_MEASURE": "10P3HB", "OWNERSHIP_TYPE": "_T"}),
         srcName=f"{SRC_OECD}: Health statistics, hospital beds"),
    # 교육
    dict(key="attain", label="25~34세 대학 졸업자 비율", fmt="pct", scale=0.01, pages=["univ"],
         desc="25~34세 중 전문대 이상(ISCED 5~8) 졸업자",
         src=("oecd", "OECD.EDU.IMEP,DSD_EAG_LSO_EA@DF_LSO_NEAC_DISTR_EA,", "._T.Y25T34.ISCED11A_5T8._T.POP.._T...POP..PT_POP_SEX_AGE.OBS..NEAC.A", {}),
         srcName=f"{SRC_OECD}: Education at a Glance, educational attainment"),
    dict(key="ptr", label="초등 교사 1명당 학생", unit="명", fmt="dec1", pages=["school"],
         desc="초등학교 학생 수 ÷ 교사 수",
         src=("wb", "SE.PRM.ENRL.TC.ZS"), srcName=f"{SRC_WB} (SE.PRM.ENRL.TC.ZS, UNESCO 통계연구소)"),
    # 산업
    dict(key="manuf", label="GDP 중 제조업 비중", fmt="pct1", scale=0.01, pages=["industry"],
         desc="제조업 부가가치 ÷ GDP",
         src=("wb", "NV.IND.MANF.ZS"), srcName=f"{SRC_WB} (NV.IND.MANF.ZS)"),
    dict(key="rnd", label="GDP 대비 연구개발비", fmt="pct1", scale=0.01, pages=["industry"],
         desc="국내 총 연구개발 지출 ÷ GDP",
         src=("wb", "GB.XPD.RSDV.GD.ZS"), srcName=f"{SRC_WB} (GB.XPD.RSDV.GD.ZS, UNESCO 통계연구소)"),
    dict(key="selfEmp", label="자영업자 비율", fmt="pct1", scale=0.01, pages=["commerce"],
         desc="취업자 중 자영업자·무급가족종사자 (ILO 모형 추정)",
         src=("wb", "SL.EMP.SELF.ZS"), srcName=f"{SRC_WB} (SL.EMP.SELF.ZS, ILO)"),
]


# ── 받기 ──────────────────────────────────────────────────
_LOCKS: dict[str, threading.Lock] = {}
_LOCKS_GUARD = threading.Lock()


def _fetch(url: str, headers: dict | None = None, retries: int = 4) -> bytes:
    # 같은 데이터흐름을 여러 지표가 쓰므로 URL마다 한 번만 받는다(병렬 실행)
    with _LOCKS_GUARD:
        lock = _LOCKS.setdefault(url, threading.Lock())
    with lock:
        return _fetch_locked(url, headers, retries)


def _fetch_locked(url: str, headers: dict | None, retries: int) -> bytes:
    cf = CACHE / (hashlib.sha1(url.encode()).hexdigest() + ".bin")
    if cf.exists() and (not FRESH or cf.stat().st_mtime >= RUN_START):
        return cf.read_bytes()
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "stats-etl/1.0", **(headers or {})})
            with urllib.request.urlopen(req, timeout=300) as r:
                body = r.read()
            CACHE.mkdir(parents=True, exist_ok=True)
            cf.write_bytes(body)
            return body
        except Exception as e:  # 네트워크 오류 재시도
            last = e
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"요청 실패: {url}: {last}")


def oecd(flow: str, key: str, where: dict) -> dict[str, dict[int, float]]:
    url = f"{OECD}/{flow}/{key}?startPeriod={Y0}&dimensionAtObservation=AllDimensions&format=csvfile"
    text = _fetch(url).decode("utf-8-sig")
    out: dict[str, dict[int, float]] = {}
    for r in csv.DictReader(io.StringIO(text)):
        iso = r["REF_AREA"]
        if iso not in MEMBERS or not r["OBS_VALUE"] or any(r.get(k) != v for k, v in where.items()):
            continue
        y = r["TIME_PERIOD"]
        if not y.isdigit():
            continue
        v = float(r["OBS_VALUE"])
        prev = out.setdefault(iso, {}).get(int(y))
        if prev is not None and abs(prev - v) > 1e-9:
            raise RuntimeError(f"{flow}: {iso} {y} 값이 둘 ({prev}, {v}) — 거르는 조건이 부족")
        out[iso][int(y)] = v
    return out


def worldbank(code: str) -> dict[str, dict[int, float]]:
    url = f"{WB}/country/{';'.join(MEMBERS)}/indicator/{code}?format=json&date={Y0}:{time.gmtime().tm_year}&per_page=5000"
    data = json.loads(_fetch(url))
    if not isinstance(data, list) or len(data) < 2 or data[1] is None:
        raise RuntimeError(f"세계은행 {code}: 빈 응답")
    if data[0].get("pages", 1) > 1:
        raise RuntimeError(f"세계은행 {code}: 한 쪽에 다 담기지 않음")
    out: dict[str, dict[int, float]] = {}
    for r in data[1]:
        if r["value"] is None or r["countryiso3code"] not in MEMBERS:
            continue
        out.setdefault(r["countryiso3code"], {})[int(r["date"])] = float(r["value"])
    return out


# ── 계산 ──────────────────────────────────────────────────
def rank_of(vals: dict[str, float], iso: str = "KOR") -> int | None:
    if iso not in vals:
        return None
    return 1 + sum(1 for v in vals.values() if v > vals[iso])


def build_one(ind: dict) -> dict:
    src = ind["src"]
    raw = worldbank(src[1]) if src[0] == "wb" else oecd(src[1], src[2], src[3])
    scale = ind.get("scale", 1)
    series = {iso: {y: v * scale for y, v in sorted(s.items())} for iso, s in raw.items() if s}
    if "KOR" not in series:
        raise RuntimeError(f"{ind['key']}: 한국 값 없음")
    if ind.get("trend"):
        return build_trend(ind, series["KOR"])

    # 기준 연도: 회원국 절반 이상이 값을 낸 가장 최근 해
    years = sorted({y for s in series.values() for y in s})
    ref = max(y for y in years if sum(1 for s in series.values() if y in s) >= len(MEMBERS) / 2)
    latest = {}
    for iso, s in series.items():
        ys = [y for y in s if y >= ref - STALE]
        if ys:
            y = max(ys)
            latest[iso] = (round(s[y], 6), y)
    vals = {i: v for i, (v, _) in latest.items()}
    n = len(vals)
    kv, ky = latest["KOR"]

    # 해마다 순위·평균 (회원국 70% 이상이 값을 낸 해만)
    hist = {}
    for y in years:
        vy = {i: s[y] for i, s in series.items() if y in s}
        if len(vy) >= COVER * len(MEMBERS) and "KOR" in vy:
            hist[y] = {"rank": rank_of(vy), "n": len(vy), "mean": round(statistics.fmean(vy.values()), 6)}

    return {
        "key": ind["key"], "label": ind["label"], "unit": ind.get("unit", ""), "fmt": ind["fmt"],
        "pages": ind["pages"], "desc": ind["desc"], "source": ind["srcName"],
        "kor": kv, "year": ky, "refYear": ref,
        "rank": rank_of(vals), "n": n,
        "mean": round(statistics.fmean(vals.values()), 6), "median": round(statistics.median(vals.values()), 6),
        "max": max(vals, key=vals.get), "min": min(vals, key=vals.get),
        "values": {i: list(latest[i]) for i in sorted(latest, key=lambda i: -latest[i][0])},
        "series": {i: {str(y): round(v, 6) for y, v in series[i].items()} for i in PEERS if i in series},
        "hist": {str(y): h for y, h in hist.items()},
    }


def build_trend(ind: dict, s: dict[int, float]) -> dict:
    """나라 사이 수준 비교가 맞지 않는 지표: 한국 시계열과 처음·마지막 값만."""
    ys = sorted(s)
    if len(ys) < 5:
        raise RuntimeError(f"{ind['key']}: 한국 시계열이 너무 짧음")
    return {
        "key": ind["key"], "label": ind["label"], "unit": ind.get("unit", ""), "fmt": ind["fmt"],
        "pages": ind["pages"], "desc": ind["desc"], "source": ind["srcName"],
        "trendOnly": True, "caveat": ind["caveat"],
        "kor": round(s[ys[-1]], 6), "year": ys[-1],
        "first": [ys[0], round(s[ys[0]], 6)],
        "series": {"KOR": {str(y): round(s[y], 6) for y in ys}},
    }


def build():
    prev = {}
    if OUT.exists():
        prev = {d["key"]: d for d in json.loads(OUT.read_text()).get("indicators", [])}
    def attempt(ind):
        try:
            return build_one(ind), None
        except Exception as e:  # 실패는 아래에서 지표별로 처리
            return None, e

    # OECD API는 응답이 느려(데이터흐름 하나에 수십 초) 여러 개를 함께 받는다
    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(attempt, INDICATORS))
    inds, failed = [], []
    for ind, (d, e) in zip(INDICATORS, results):
        if e is not None:
            if ind["key"] not in prev:
                raise e
            print(f"  ! {ind['key']}: 받지 못해 직전 값 유지 ({e})")
            failed.append(ind["key"])
            d = prev[ind["key"]]
        if bool(d.get("trendOnly")) != bool(ind.get("trend")):  # 직전 값이 다른 형식이면 쓰지 않는다
            raise RuntimeError(f"{ind['key']}: 직전 값의 형식(순위/추세)이 지금 설정과 다름")
        inds.append(d)
        if d.get("trendOnly"):
            print(f"  {d['key']:<11} 한국 {d['kor']:>10.4g} ({d['year']}) · 순위 없음, {d['first'][0]}년 {d['first'][1]:.4g}부터 추세만")
        else:
            print(f"  {d['key']:<11} 한국 {d['kor']:>10.4g} ({d['year']}) · {d['n']}개국 중 높은 순 {d['rank']}위 · 평균 {d['mean']:.4g}")

    # 한국이 맨 위(1~3위) 또는 맨 아래(뒤에서 1~3위)인 지표 (추세만 보는 지표는 뺀다)
    ranked = [d for d in inds if not d.get("trendOnly")]
    top = sorted([d for d in ranked if d["rank"] <= 3], key=lambda d: d["rank"])
    bottom = sorted([d for d in ranked if d["n"] - d["rank"] < 3], key=lambda d: d["n"] - d["rank"])
    return {
        "meta": {
            "members": len(MEMBERS),
            "peers": PEERS,
            "cover": COVER,
            "stale": STALE,
            "stale_kept": failed,
            "sources": [
                "OECD Data Explorer (sdmx.oecd.org): 임금·노동시간·성별 임금격차·소득분배·연금·보건·교육·가계부채",
                "세계은행 World Development Indicators (api.worldbank.org): 출산율·고령 인구·기대수명·제조업·연구개발·자영업·교사 1인당 학생",
            ],
        },
        "names": MEMBERS,
        "headline": {
            "n": len(ranked),
            "trend": [d["key"] for d in inds if d.get("trendOnly")],
            "top": [d["key"] for d in top],
            "bottom": [d["key"] for d in bottom],
        },
        "indicators": inds,
    }


if __name__ == "__main__":
    r = build()
    print(json.dumps(r["headline"], ensure_ascii=False))
