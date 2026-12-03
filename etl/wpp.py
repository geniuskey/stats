"""UN 세계인구전망(World Population Prospects) 원자료 도구 (표준 라이브러리만).

- 최신판(2024): 지표별 CSV.gz를 그대로 받는다.
- 과거판(1998~2022): 판마다 CSV를 모은 zip이 하나씩 있다(2022판은 3.5GB).
  zip 전체를 받지 않고 HTTP Range로 목차만 읽은 뒤 필요한 파일 하나만 꺼낸다.
- 받은 파일은 data/raw/wpp/에 둔다(git 제외). CI에는 원자료가 없으므로 build_world는
  원자료가 없으면 건너뛰고 기존 world.json을 유지한다. 내려받기: python etl/wpp.py fetch
"""
from __future__ import annotations

import csv
import gzip
import io
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "wpp"
SITE = "https://population.un.org/wpp/"
CUR = SITE + "assets/Excel Files/1_Indicator (Standard)/CSV_FILES/"
ARCH = SITE + "assets/Excel Files/5_Archive/"

# 최신판에서 쓰는 파일
CURRENT = {
    "WPP2024_Demographic_Indicators_Medium.csv.gz",
    "WPP2024_PopulationByAge5GroupSex_Medium.csv.gz",
}
# 과거판 → 그 판에서 꺼낼 파일(이름 끝부분으로 찾는다)
ARCHIVE_REVS = [1998, 2000, 2002, 2004, 2006, 2008, 2010, 2012, 2015, 2017, 2019, 2022]


def _url(base: str, name: str) -> str:
    return urllib.parse.quote(base + name, safe=":/")


def _open(url: str, headers: dict | None = None, retries: int = 4):
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "stats-etl", **(headers or {})})
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read(), r.headers
        except Exception as e:  # 네트워크 오류 재시도
            last = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"요청 실패: {url}: {last}")


class RangeFile(io.RawIOBase):
    """HTTP Range로 읽는 파일 (zipfile이 목차와 필요한 조각만 읽게)."""

    def __init__(self, url: str):
        self.url, self.pos = url, 0
        _, h = _open(url, {"Range": "bytes=0-0"})
        self.size = int(h["Content-Range"].split("/")[1])

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.size + off
        return self.pos

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        if n == 0 or self.pos >= self.size:
            return b""
        end = min(self.size, self.pos + n) - 1
        b, _ = _open(self.url, {"Range": f"bytes={self.pos}-{end}"})
        self.pos += len(b)
        return b

    def readinto(self, buf):
        b = self.read(len(buf))
        buf[:len(b)] = b
        return len(b)


def archive_members(rev: int) -> list[str]:
    with zipfile.ZipFile(io.BufferedReader(RangeFile(_url(ARCH, f"WPP{rev}-CSV-data.zip")), 1 << 20)) as z:
        return [i.filename for i in z.infolist()]


def archive_extract(rev: int, member: str) -> Path:
    out = RAW / f"{rev}" / Path(member).name
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BufferedReader(RangeFile(_url(ARCH, f"WPP{rev}-CSV-data.zip")), 1 << 20)) as z:
        data = z.read(member)
    out.write_bytes(data)
    return out


def archive_member(rev: int, kind: str) -> str:
    """판별 파일 이름. kind: indicators(출산율·출생아) | pop(총인구)"""
    if rev == 2022:
        return {"indicators": "CSV_FILES/WPP2022_Demographic_Indicators_Medium.zip", "pop": "CSV_FILES/WPP2022_TotalPopulationBySex.zip"}[kind]
    return {"indicators": f"WPP{rev}_Period_Indicators_Medium.csv", "pop": f"WPP{rev}_TotalPopulationBySex.csv"}[kind]


def archive_path(rev: int, kind: str) -> Path:
    return RAW / f"{rev}" / Path(archive_member(rev, kind)).name


def fetch():
    for name in sorted(CURRENT):
        print("  2024", current_file(name).name)
    for rev in ARCHIVE_REVS:
        for kind in ("indicators", "pop"):
            print(f"  {rev}", archive_extract(rev, archive_member(rev, kind)).name)


def available() -> bool:
    return all((RAW / "2024" / n).exists() for n in CURRENT) and all(archive_path(r, k).exists() for r in ARCHIVE_REVS for k in ("indicators", "pop"))


def current_file(name: str) -> Path:
    out = RAW / "2024" / name
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        b, _ = _open(_url(CUR, name))
        out.write_bytes(b)
    return out


def rows(path: Path):
    """CSV(.gz/.zip 안 csv 포함) 행을 dict로. 인코딩은 판마다 달라 utf-8 → latin-1 순으로 시도."""
    raw = path.read_bytes()
    if path.suffix == ".gz":
        raw = gzip.decompress(raw)
    elif path.suffix == ".zip":
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            raw = z.read(z.namelist()[0])
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    return csv.DictReader(io.StringIO(text))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "fetch":
        fetch()
    elif cmd == "list":
        for rev in ARCHIVE_REVS:
            print(rev, archive_members(rev))
