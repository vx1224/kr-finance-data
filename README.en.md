# kr-finance-data

[한국어](README.md) | English

Korean stock listings, interest rates and FX rates as **plain CSV files you can use without installing anything**.
GitHub Actions updates them every weekday after market close (17:30 KST).

**No API key or sign-up is needed to use the data.** Just read the files from the raw URLs below.
An API key is only needed if you fork this repository and run the collection yourself.

## What's inside

| Folder | Contents | Source |
| --- | --- | --- |
| `data/stocks/` | KOSPI, KOSDAQ and KONEX listed companies (code, name, sector, listing date, etc.) | Korea Exchange (KRX) KIND |
| `data/rates/` | BOK base rate, CD (91-day), Korea Treasury Bonds 3Y and 10Y, corporate bonds 3Y (AA-) | Bank of Korea ECOS |
| `data/fx/` | KRW per USD, KRW per 100 JPY, KRW per EUR | Bank of Korea ECOS |
| `data/latest.json` | Latest value of every series at a glance | — |

All files are UTF-8. Rate and FX files have two columns: `date,value` (`YYYY-MM-DD`).

### Files

| File | Series |
| --- | --- |
| `rates/base_rate.csv` | Bank of Korea base rate (%) |
| `rates/cd_91d.csv` | CD 91-day yield (%) |
| `rates/ktb_3y.csv` | Korea Treasury Bond 3Y yield (%) |
| `rates/ktb_10y.csv` | Korea Treasury Bond 10Y yield (%) |
| `rates/corp_aa_3y.csv` | Corporate bond 3Y, AA- (%) |
| `fx/usd_krw.csv` | KRW per 1 USD |
| `fx/jpy100_krw.csv` | KRW per 100 JPY |
| `fx/eur_krw.csv` | KRW per 1 EUR |
| `stocks/kospi.csv`, `kosdaq.csv`, `konex.csv`, `all.csv` | Listed companies by market (`all.csv` adds a `market` column) |

Stock columns: `code` (6-digit ticker, keep it as text to preserve leading zeros), `name`, `sector`, `products`, `listed_date`, `fiscal_month`, `homepage`, `region`.
Company names, sectors and regions are in Korean, as published by KRX.

### `latest.json` format

```json
{
  "updated": "2026-12-07T17:31:02+09:00",
  "updated_us_eastern": "2026-12-07T03:31:02-05:00",
  "series": {
    "usd_krw": {"name": "원/미국달러", "group": "fx", "date": "2026-12-07", "value": "1317.3"},
    "base_rate": {"name": "한국은행 기준금리", "group": "rates", "date": "2026-12-04", "value": "3.25"}
  }
}
```

| Field | Description |
| --- | --- |
| `updated` | Last update time in Korea Standard Time (`+09:00`) |
| `updated_us_eastern` | The same moment in US Eastern Time (New York), DST-aware (`-05:00` / `-04:00`) |
| `series.<id>` | Latest value per series. `<id>` matches the CSV file name (`usd_krw` → `data/fx/usd_krw.csv`) |
| `name` | Series name (Korean) |
| `group` | `rates` or `fx` |
| `date` | Reference date of the latest value. It can differ between series |
| `value` | Latest value as a string. Rates in %, FX in KRW |

## Quick start

Python (pandas):

```python
import pandas as pd

base = "https://raw.githubusercontent.com/vx1224/kr-finance-data/main/data"
stocks = pd.read_csv(f"{base}/stocks/all.csv", dtype={"code": str})
usd = pd.read_csv(f"{base}/fx/usd_krw.csv", parse_dates=["date"])
```

In Excel or Google Sheets, import the raw URL directly (e.g. `=IMPORTDATA("<raw URL>")` in Google Sheets).

## Running it yourself

Only Python 3.10+ is needed, no third-party packages.

```bash
python scripts/fetch_stocks.py
ECOS_API_KEY=your_key python scripts/fetch_ecos.py
```

- `fetch_stocks.py` needs no key.
- `fetch_ecos.py` needs a free Bank of Korea ECOS Open API key from [ecos.bok.or.kr/api](https://ecos.bok.or.kr/api/).
- Add or remove series in `scripts/series.json`.
- To look up item codes of a statistics table: `python scripts/fetch_ecos.py --list 817Y002`.

## Automatic updates (for forks)

1. In your fork, go to **Settings → Secrets and variables → Actions** and add `ECOS_API_KEY`.
2. In the **Actions** tab, enable workflows and run `데이터 업데이트` (Data update) once manually.

## Sources and terms

- Interest rates and FX: Bank of Korea Economic Statistics System (ECOS)
- Listed companies: Korea Exchange corporate disclosure channel (KIND)

The data belongs to the original sources; please credit them when you use it. This repository is not an official source for investment decisions and may differ from the originals.
The code in `scripts/` is MIT-licensed.

## Contributing

Found a missing indicator or a wrong item code? Open an issue or a PR. Adding one line to `series.json` is enough to add a new series.
