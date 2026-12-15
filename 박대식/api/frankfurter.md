# Frankfurter API 최신 환율

- 조회 일시: 2026-11-30 14:23 KST (Asia/Seoul)
- 환율 기준일: **2026-11-30** — 아래 두 API 응답의 모든 통화쌍에 표시된 `date`
- 대상: 일본 엔(JPY), 미국 달러(USD), 대한민국 원(KRW), 베트남 동(VND)
- 조회 방식: 날짜를 지정하지 않은 Frankfurter v2 최신 환율 요청
- 이 문서는 조회 시점의 스냅샷이며 자동 갱신되지는 않습니다.

## 미국 달러 기준

**1 USD를 각 통화로 환산한 값**입니다.

| 통화 | 코드 | 1 USD당 금액 |
|---|---|---:|
| 일본 엔 | JPY | 159.47 |
| 미국 달러 | USD | 1 |
| 대한민국 원 | KRW | 1,338.38 |
| 베트남 동 | VND | 25,861 |

출처: [Frankfurter API 달러 기준 최신 환율](https://api.frankfurter.dev/v2/rates?base=USD&quotes=JPY,KRW,VND). USD = 1은 기준 통화의 정의입니다.

## 원화 기준

**1 KRW를 각 통화로 환산한 값**입니다.

| 통화 | 코드 | 1 KRW당 금액 |
|---|---|---:|
| 일본 엔 | JPY | 0.11915 |
| 미국 달러 | USD | 0.00074717 |
| 대한민국 원 | KRW | 1 |
| 베트남 동 | VND | 19.3222 |

출처: [Frankfurter API 원화 기준 최신 환율](https://api.frankfurter.dev/v2/rates?base=KRW&quotes=JPY,USD,VND). KRW = 1은 기준 통화의 정의입니다.

예: 10,000원은 약 1,191.5엔, 7.4717달러, 193,222동입니다. 이 예시는 위 원화 기준 API 응답에 10,000을 곱한 계산값입니다.

## 원화 1,000원 기준 비교

| 통화 | 코드 | 1,000 KRW당 금액 |
|---|---|---:|
| 일본 엔 | JPY | 119.15 |
| 미국 달러 | USD | 0.74717 |
| 대한민국 원 | KRW | 1,000 |
| 베트남 동 | VND | 19,322.2 |

환율 기준일: **2026-11-30**. 위 원화 기준 API 응답의 `rate`에 1,000을 곱한 계산값이며, 환전 수수료는 포함하지 않습니다.

## 조회 방법

API 키 없이 아래 URL을 GET으로 호출합니다.

```text
https://api.frankfurter.dev/v2/rates?base=USD&quotes=JPY,KRW,VND
https://api.frankfurter.dev/v2/rates?base=KRW&quotes=JPY,USD,VND
```

응답 필드:
- `date`: 해당 환율의 기준일
- `base`: 기준 통화
- `quote`: 상대 통화
- `rate`: 기준 통화 1단위에 해당하는 상대 통화 금액

### 달러 기준 실제 응답

```json
[
  {"date":"2026-11-30","base":"USD","quote":"JPY","rate":159.47},
  {"date":"2026-11-30","base":"USD","quote":"KRW","rate":1338.38},
  {"date":"2026-11-30","base":"USD","quote":"VND","rate":25861}
]
```

### 원화 기준 실제 응답

```json
[
  {"date":"2026-11-30","base":"KRW","quote":"JPY","rate":0.11915},
  {"date":"2026-11-30","base":"KRW","quote":"USD","rate":0.00074717},
  {"date":"2026-11-30","base":"KRW","quote":"VND","rate":19.3222}
]
```

## 데이터 해석

Frankfurter의 기본 응답은 여러 제공자의 데이터를 혼합한 참고 환율입니다. 실시간 시장 호가나 은행의 실제 환전 매매율이 아니므로 수수료·스프레드가 포함된 환전 금액과 다를 수 있습니다. 최신 요청이라도 통화쌍별 기준일은 다를 수 있으므로 갱신할 때 각 응답의 `date`를 확인합니다.

출처: [Frankfurter 공식 API 문서](https://frankfurter.dev/).
