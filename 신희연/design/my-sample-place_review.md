# my-sample-place_review — 방문자 리뷰 (공통 형식)

- 표 이름: `place_review`
- 한 줄: 네이버 플레이스 방문자 리뷰 1개
- 상태: 예시 있음
- 출처 파일: `정선아/자료/reviews_naver.csv` (2026-11-24 삭제) (15건, 수집 정선아) · 같은 리뷰가 `practice/신희연/brand/naver_visitor.json`에 N 번호로 있음
- 수집: 수동
- 용도: 기대치 카드, 불만 경보. `place_output` · `place_input`을 만드는 원본

## 열
| 열 이름 | 뜻 | 예시 값 |
|---|---|---|
| review_id | 리뷰 번호. N으로 시작 (`naver_visitor.json`의 id = `reviews_naver.csv`의 번호) | N7 |
| visit_date | 날짜 (화면의 방문일, YYYY-MM-DD) | 2026-10-24 |
| star | 별점 | 5 |
| text | 본문 원문 (아래 예시는 앞부분만) | 광주에 여행왔다 방문한 국립아시아 문화전당 마침 식객 전시회와… |
| summary | 본문 요약 | 확인 필요 |
| tag_kid_family | 태그: 아이·가족 (1 / 0) | 0 |
| tag_travel | 태그: 여행·관광 (1 / 0) | 1 |
| tag_date_friend | 태그: 데이트·친구 (1 / 0) | 0 |
| tag_hard_boring | 태그: 어렵다·볼 게 없다 (1 / 0) | 1 |
| tag_building | 태그: 건물·공간 (1 / 0) | 0 |
| tag_exhibition | 태그: 전시 이름 언급 (1 / 0) | 1 |
| exhibition_names | 언급된 전시명 (여러 개면 ; 로 구분) | 식객 전시회; 빛의 마술 인상파 |

## 이어 주는 열
| 이 표의 열 | 이어지는 표 | 설명 |
|---|---|---|
| review_id | `place_input.review_id` | 리뷰 1개에서 뽑은 방문객 정보와 1:1 |
| review_id | `place_output.review_ids` | 전시 요약의 근거 리뷰 |
| exhibition_names | `exhibition.exhibition_name` | 리뷰에 나온 전시. 이름이 제각각이라 맞춰 주는 작업이 필요 (아래 메모) |

## 예시 5줄
| review_id | visit_date | star | text (앞부분) | summary | tag_kid_family | tag_travel | tag_date_friend | tag_hard_boring | tag_building | tag_exhibition | exhibition_names |
|---|---|---|---|---|---|---|---|---|---|---|---|
| N6 | 2026-10-28 | 5 | 국립아시아문화전당을 가보고싶어서 김해에서 갔는데..광주비엔날레를 하는 축복이… | 확인 필요 | 0 | 1 | 0 | 0 | 0 | 1 | 광주비엔날레; 식객 |
| N7 | 2026-10-24 | 5 | 광주에 여행왔다 방문한 국립아시아 문화전당 마침 식객 전시회와… | 확인 필요 | 0 | 1 | 0 | 1 | 0 | 1 | 식객 전시회; 빛의 마술 인상파 |
| N11 | 2026-10-09 | 5 | 친구들하고 색다른경험하게되서 넘 좋았어요… | 확인 필요 | 0 | 0 | 1 | 0 | 0 | 0 | |
| N14 | 2026-10-05 | 5 | 음식을 만드는 일을 하고있는 내게는 나름 의미있는 전시였던 것 같다… | 확인 필요 | 0 | 0 | 0 | 0 | 0 | 1 | 식객 : (맛의 뒤편) |
| N15 | 2026-10-04 | 5 | ACC뮤직페스티발축제~~~너무좋았네요… | 확인 필요 | 0 | 0 | 0 | 0 | 0 | 1 | ACC뮤직페스티발 |

## 메모
- 태그 열 7개는 `reviews_naver.csv`에 정선아가 붙인 값 그대로. 열 이름만 영어로 바꿨다
- summary: 아직 요약을 만든 적이 없다 → 확인 필요
- exhibition_names: "식객 전시회" · "식객 : (맛의 뒤편)" · "식객"처럼 같은 전시가 다르게 적혀 있다. `exhibition` 표와 이으려면 전시 이름을 하나로 맞춰야 한다
- N15 "ACC뮤직페스티발"은 공연(축제)이다. 전시 추천에서 거를지 정해야 한다
- 카카오맵 리뷰(`정선아/자료/reviews_kakao.csv` (2026-11-24 삭제), 15건)도 같은 열 구조다. 합칠 때는 source 열(네이버 / 카카오맵)을 더한다
