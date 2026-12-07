# kr-finance-data

한국어 | [English](README.en.md)

한국 증시 상장 종목 목록과 금리·환율을 **설치 없이 바로 받아 쓸 수 있는 CSV**로 모아 둔 저장소입니다.
평일 장 마감 후(17:30 KST) GitHub Actions가 자동으로 업데이트합니다.

## 들어 있는 데이터

| 폴더 | 내용 | 출처 |
| --- | --- | --- |
| `data/stocks/` | 코스피·코스닥·코넥스 상장 종목 (종목코드, 회사명, 업종, 상장일 등) | 한국거래소 KIND |
| `data/rates/` | 기준금리, CD(91일), 국고채 3년·10년, 회사채 3년(AA-) | 한국은행 ECOS |
| `data/fx/` | 원/달러, 원/엔(100엔), 원/유로 | 한국은행 ECOS |
| `data/latest.json` | 각 시리즈의 최신 값 한눈에 보기 | — |

금리·환율 파일은 모두 `date,value` 두 열로 되어 있습니다.

### `latest.json` 형식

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

| 필드 | 설명 |
| --- | --- |
| `updated` | 마지막 업데이트 시각, 한국 시간(`+09:00`) |
| `updated_us_eastern` | 같은 시각의 미국 동부(뉴욕) 시간. 서머타임 반영(`-05:00` / `-04:00`) |
| `series.<id>` | 시리즈별 최신 값. `<id>`는 CSV 파일 이름과 같습니다 (`usd_krw` → `data/fx/usd_krw.csv`) |
| `name` | 지표 이름 |
| `group` | `rates`(금리) 또는 `fx`(환율) |
| `date` | 최신 값의 기준일. 지표마다 다를 수 있습니다 |
| `value` | 최신 값(문자열). 금리는 %, 환율은 원 |

## 바로 쓰기

파이썬(pandas):

```python
import pandas as pd

base = "https://raw.githubusercontent.com/vx1224/kr-finance-data/main/data"
stocks = pd.read_csv(f"{base}/stocks/all.csv", dtype={"code": str})
usd = pd.read_csv(f"{base}/fx/usd_krw.csv", parse_dates=["date"])
```

엑셀이나 구글 시트에서는 위 raw 주소를 그대로 가져오기 하면 됩니다.

## 직접 실행하기

외부 라이브러리 없이 파이썬 3.10 이상만 있으면 됩니다.

```bash
python scripts/fetch_stocks.py
ECOS_API_KEY=발급받은키 python scripts/fetch_ecos.py
```

- ECOS 인증키는 [한국은행 ECOS Open API](https://ecos.bok.or.kr/api/)에서 무료로 발급받을 수 있습니다.
- 수집 항목은 `scripts/series.json`에서 추가하거나 뺄 수 있습니다.
- 통계표의 항목코드를 찾을 때는 `python scripts/fetch_ecos.py --list 817Y002`처럼 실행하세요.

## 자동 업데이트 설정 (포크한 경우)

1. 저장소 **Settings → Secrets and variables → Actions**에서 `ECOS_API_KEY`를 등록합니다.
2. **Actions** 탭에서 워크플로를 활성화하고 `데이터 업데이트`를 한 번 수동 실행합니다.

## 출처와 이용 조건

- 금리·환율: 한국은행 경제통계시스템(ECOS)
- 상장 종목 목록: 한국거래소 기업공시채널(KIND)

데이터의 권리는 각 출처 기관에 있으며, 이용 시 출처를 밝혀 주세요. 이 저장소는 투자 판단의 근거로 쓰기 위한 공식 자료가 아니며, 원본과 차이가 있을 수 있습니다.
코드(`scripts/`)는 MIT 라이선스입니다.

## 기여

빠진 지표나 잘못된 항목코드를 발견하면 이슈나 PR로 알려 주세요. `series.json`에 한 줄 추가하는 것만으로도 새 지표를 넣을 수 있습니다.
