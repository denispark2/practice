# ACC → 주변 가게 도보 경로 — TMAP 보행자 경로안내 시험

- 작성: 신희연 (Claude 보조) / 2026-11-30
- 관련: `spec/spec.md` F3 주변 음식 · 리서치 R9
- 표시: 출발 · 도착 좌표는 시험용 대략값 (상상). 실제 서비스에서는 ACC 출구와 가게 좌표를 넣는다

## 무엇을 했나
- SK open API에 앱 'OUR ACC JOURNEY'를 만들고 **TMAP Free** 요금제를 연결했다 (결제금액 무료)
- TMAP **보행자 경로안내 API**를 호출해 응답을 받았다 (2026-11-30)

## 호출 방법
```
POST https://apis.openapi.sk.com/tmap/routes/pedestrian?version=1
헤더: appKey: (SK open API 마이페이지 › 앱 › 앱키) · Content-Type: application/json
```
| 파라미터 | 뜻 | 시험 값 |
|---|---|---|
| startX · startY | 출발 경도 · 위도 | 126.9206 · 35.1469 (ACC 근처, 대략값) |
| endX · endY | 도착 경도 · 위도 | 126.9260 · 35.1490 (동명동 쪽, 대략값) |
| startName · endName | 출발 · 도착 이름 (UTF-8 URL 인코딩) | 출발 · 도착 |
| reqCoordType · resCoordType | 좌표계 | WGS84GEO |
| searchOption | 0 추천 · 4 대로 우선 · 10 최단 · 30 최단+계단 제외 | 0 |

```bash
curl -s -X POST "https://apis.openapi.sk.com/tmap/routes/pedestrian?version=1" -H "appKey: $TMAP_APP_KEY" -H "Content-Type: application/json" -d '{"startX":126.9206,"startY":35.1469,"endX":126.9260,"endY":35.1490,"startName":"%EC%B6%9C%EB%B0%9C","endName":"%EB%8F%84%EC%B0%A9","reqCoordType":"WGS84GEO","resCoordType":"WGS84GEO","searchOption":"0"}'
```
- 앱키는 환경 변수 `TMAP_APP_KEY`에만 넣는다. 저장소 · 채팅에 올리지 않는다 (`README.md` 유의사항)

## 결과
| 항목 | 값 |
|---|---|
| 총 거리 (`totalDistance`) | **685m** |
| 총 소요 시간 (`totalTime`) | **577초 ≈ 9분 37초** |
| 응답 형식 | GeoJSON `FeatureCollection` — `Point`(안내 지점) 10개 · `LineString`(구간) 9개 |

**단계별 안내** (응답의 `description`)
| # | 안내 | 거리 |
|---|---|---|
| 1 | 보행자도로를 따라 이동 | 22m |
| 2 | 좌회전 후 보행자도로 | 49m |
| 3 | 우회전 후 보행자도로 | 66m |
| 4 | 좌회전 후 제봉로 | 109m |
| 5 | 우측 횡단보도 후 이동 | 35m |
| 6 | 직진 | 230m |
| 7 | '화사해'에서 우회전 | 10m |
| 8 | '화사해'에서 좌측 횡단보도 | 7m |
| 9 | '미리아드'에서 우회전 후 보행자도로 | 157m |
| — | 도착 | 합계 685m |

## 서비스에 쓰는 법
- **경로 선**: `geometry.type = LineString` 조각의 `coordinates`를 이어 지도에 선으로 그린다
- **단계 안내**: `Point` 조각의 `description`을 순서대로 보여 준다
- **가게 카드 "걸어서 ○분"**: `totalTime ÷ 60`. 지금 `신희연/research/storelist.md`의 도보 시간은 네이버 지도에서 본 값이라, 이 API로 바꾸면 계산값으로 통일된다
- **도착 이름**: 인코딩된 이름이 그대로 돌아온다(`%EB%8F%84%EC%B0%A9`). 화면에는 우리 쪽 가게 이름을 쓴다

## 지켜야 할 것
- **24시간 저장 제한**: TMAP 상품약관 — API로 얻은 데이터는 저장 후 24시간 이상 쓸 수 없다 → 경로는 누를 때마다 새로 부른다
- **무료 한도**: 경로안내 하루 1,000건 (Free 요금제)
- **같은 서비스로 프로젝트 여러 개 만들기 · 과다 호출 금지**, 받은 API를 남에게 주거나 팔 수 없다 (상품약관)
- **앱키 재발급**: 시험 중 앱키가 대화 기록에 한 번 노출되어 재발급을 권한다

## 남은 것 (미정)
- 실제 출발점(ACC 몇 번 출구)과 가게 좌표 넣기
- 12/22에는 '길찾기' 버튼(지도 앱 연결)으로 갈지, 이 API로 화면 안에 경로를 그릴지
- 지도 배경을 무엇으로 그릴지 (TMAP 지도보기 · 카카오맵 등, 하루 한도 확인)
