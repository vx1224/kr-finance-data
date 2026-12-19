"""한국은행 ECOS API에서 금리·환율을 받아 data/rates, data/fx 에 CSV로 저장합니다.

사용법:
    ECOS_API_KEY=발급받은키 python scripts/fetch_ecos.py          # 전체 수집(증분 업데이트)
    ECOS_API_KEY=발급받은키 python scripts/fetch_ecos.py --list 817Y002   # 통계표의 항목코드 목록 보기

외부 라이브러리 없이 파이썬 표준 라이브러리만 사용합니다.
"""
import argparse
import csv
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CONFIG = Path(__file__).resolve().parent / "series.json"
BASE = "https://ecos.bok.or.kr/api"
START_DATE = "20000101"   # 처음 수집할 때 시작일
OVERLAP_DAYS = 14         # 증분 수집 시 겹쳐서 다시 받는 기간(수정치 반영용)
PAGE = 10000
KST = dt.timezone(dt.timedelta(hours=9))  # 한국은 서머타임이 없어 고정 +09:00


def get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "kr-finance-data/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def ecos_url(api_key: str, service: str, start: int, end: int, *parts: str) -> str:
    tail = "/".join(urllib.parse.quote(p) for p in parts)
    return f"{BASE}/{service}/{api_key}/json/kr/{start}/{end}/{tail}"


def fetch_series(api_key: str, s: dict, start: str, end: str) -> list[tuple[str, str]]:
    rows, i = [], 1
    while True:
        url = ecos_url(api_key, "StatisticSearch", i, i + PAGE - 1,
                       s["stat_code"], s["cycle"], start, end, s["item_code"])
        data = get_json(url)
        if "StatisticSearch" not in data:
            msg = data.get("RESULT", {}).get("MESSAGE", data)
            print(f"  ! {s['id']}: {msg}", file=sys.stderr)
            return rows
        body = data["StatisticSearch"]
        for r in body["row"]:
            t, v = r["TIME"], r["DATA_VALUE"]
            if len(t) == 8:  # YYYYMMDD -> YYYY-MM-DD
                t = f"{t[:4]}-{t[4:6]}-{t[6:]}"
            rows.append((t, v))
        if i + PAGE - 1 >= int(body["list_total_count"]):
            return rows
        i += PAGE


def read_csv(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        return {r["date"]: r["value"] for r in csv.DictReader(f)}


def write_csv(path: Path, data: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "value"])
        for d in sorted(data):
            w.writerow([d, data[d]])


def start_for(existing: dict[str, str]) -> str:
    if not existing:
        return START_DATE
    last = dt.date.fromisoformat(max(existing))
    return (last - dt.timedelta(days=OVERLAP_DAYS)).strftime("%Y%m%d")


def updated_times() -> dict[str, str]:
    """업데이트 시각을 한국 시간과 미국 동부 시간(서머타임 반영)으로 돌려줍니다."""
    now = dt.datetime.now(dt.timezone.utc)
    out = {"updated": now.astimezone(KST).isoformat(timespec="seconds")}
    try:
        out["updated_us_eastern"] = now.astimezone(ZoneInfo("America/New_York")).isoformat(timespec="seconds")
    except ZoneInfoNotFoundError:  # tzdata가 없는 윈도우 파이썬에서는 한국 시간만 적습니다
        pass
    return out


def list_items(api_key: str, stat_code: str) -> None:
    data = get_json(ecos_url(api_key, "StatisticItemList", 1, 2000, stat_code))
    for r in data.get("StatisticItemList", {}).get("row", []):
        print(f"{r['ITEM_CODE']:>12}  {r['CYCLE']}  {r['ITEM_NAME']}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", metavar="STAT_CODE", help="통계표의 항목코드 목록 출력")
    args = ap.parse_args()

    api_key = os.environ.get("ECOS_API_KEY")
    if not api_key:
        print("ECOS_API_KEY 환경변수가 없습니다. https://ecos.bok.or.kr/api 에서 발급받으세요.", file=sys.stderr)
        return 1
    if args.list:
        list_items(api_key, args.list)
        return 0

    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    end = dt.date.today().strftime("%Y%m%d")
    latest, failed = {}, 0

    for group in ("rates", "fx"):
        for s in config[group]:
            path = DATA / group / f"{s['id']}.csv"
            existing = read_csv(path)
            try:
                new = fetch_series(api_key, s, start_for(existing), end)
            except (urllib.error.URLError, TimeoutError, KeyError, ValueError) as e:
                print(f"  ! {s['id']}: {e}", file=sys.stderr)
                new = []
            if not new:  # 최근 14일을 겹쳐 받으므로 0건이면 실패 (ECOS 오류는 예외 없이 빈 값으로 온다)
                failed += 1
            if not new and not existing:
                continue
            existing.update(dict(new))
            write_csv(path, existing)
            d = max(existing)
            latest[s["id"]] = {"name": s["name"], "group": group, "date": d, "value": existing[d]}
            print(f"  {s['id']:<12} {len(new):>5}건 수신, 최신 {d} = {existing[d]}")

    if not latest:
        print("받은 데이터가 없어 latest.json을 갱신하지 않습니다.", file=sys.stderr)
        return 1
    (DATA / "latest.json").write_text(
        json.dumps({**updated_times(), "series": latest},
                   ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"완료: {len(latest)}개 시리즈, 실패 {failed}개")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
