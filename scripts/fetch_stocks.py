"""한국거래소 KIND의 상장법인 목록을 받아 data/stocks 에 CSV로 저장합니다.

사용법:
    python scripts/fetch_stocks.py

결과:
    data/stocks/kospi.csv, kosdaq.csv, konex.csv, all.csv

외부 라이브러리 없이 파이썬 표준 라이브러리만 사용합니다.
"""
import csv
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "stocks"
URL = "https://kind.krx.co.kr/corpgeneral/corpList.do?method=download&marketType={}"
MARKETS = {"kospi": "stockMkt", "kosdaq": "kosdaqMkt", "konex": "konexMkt"}

# KIND 열 이름 -> 저장할 열 이름
COLUMNS = {
    "종목코드": "code",
    "회사명": "name",
    "업종": "sector",
    "주요제품": "products",
    "상장일": "listed_date",
    "결산월": "fiscal_month",
    "홈페이지": "homepage",
    "지역": "region",
}


class TableParser(HTMLParser):
    """첫 번째 <table>의 셀을 행 단위로 모읍니다."""

    def __init__(self):
        super().__init__()
        self.rows, self._row, self._cell, self._in_cell = [], None, [], False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th"):
            self._in_cell, self._cell = True, []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._row is not None:
            self._row.append(" ".join("".join(self._cell).split()))  # 줄바꿈·연속 공백 정리
            self._in_cell = False
        elif tag == "tr" and self._row:
            self.rows.append(self._row)
            self._row = None

    def handle_data(self, data):
        if self._in_cell:
            self._cell.append(data)


def parse(html: str) -> list[dict]:
    p = TableParser()
    p.feed(html)
    if not p.rows:
        raise ValueError("표를 찾지 못했습니다")
    header, out = p.rows[0], []
    for r in p.rows[1:]:
        raw = dict(zip(header, r))
        row = {new: raw.get(old, "") for old, new in COLUMNS.items()}
        if not row["code"]:
            continue
        row["code"] = row["code"].zfill(6)
        out.append(row)
    return sorted(out, key=lambda x: x["code"])


def download(market_type: str) -> str:
    req = urllib.request.Request(URL.format(market_type), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("euc-kr", errors="replace")


def write(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    fields = list(COLUMNS.values())
    everything = []
    for market, mtype in MARKETS.items():
        try:
            rows = parse(download(mtype))
        except Exception as e:  # 한 시장이 실패해도 나머지는 계속
            print(f"  ! {market}: {e}", file=sys.stderr)
            continue
        if len(rows) < 50 and market != "konex":
            print(f"  ! {market}: {len(rows)}건만 받아져 저장하지 않습니다", file=sys.stderr)
            continue
        write(OUT / f"{market}.csv", rows, fields)
        everything += [{"market": market, **r} for r in rows]
        print(f"  {market:<7} {len(rows):>5}개 종목")
    if {x["market"] for x in everything} != set(MARKETS):  # 한 시장이라도 빠지면 all.csv 는 이전 것을 유지
        return 1
    write(OUT / "all.csv", sorted(everything, key=lambda x: x["code"]), ["market"] + fields)
    print(f"완료: 총 {len(everything)}개 종목")
    return 0


if __name__ == "__main__":
    sys.exit(main())
