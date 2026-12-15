# my-sample-blog_input — 블로그 입력용 (방문객 정보)

- 표 이름: `blog_input`
- 한 줄: 블로그 리뷰 1개에서 뽑은 방문객 정보 1줄
- 상태: **데이터 필요** (아직 만든 값이 없다. 열만 정하고 값은 비운다)
- 만들 원본: `blog_review`
- 용도: (입력용) 전시 큐레이션 — 사용자 입력(머물 시간 · 누구와 · 하고 싶은 활동)과 맞춰 볼 근거

## 열
| 열 이름 | 뜻 | 예시 값 |
|---|---|---|
| review_id | 리뷰 번호 (B로 시작) | |
| visitor_type | 방문객 특성 (외지인 / 광주 시민 등) | |
| visit_experience | 방문 경험 (첫 방문 / 재방문) | |
| companion | 동행자 (혼자 / 연인 / 친구 / 아이 / 부모님) | |
| stay_time | 머문 시간 | |
| places_mentioned | 함께 언급된 장소 | |
| experience_elements | 경험 요소 (무료 전시 · 유료 전시 · 사진 · 체험 · 쉬기 등) | |
| exhibition_reaction | 전시 반응 (긍정 / 부정 / 혼합) | |
| visit_reason | 오게 된 계기 | |

## 이어 주는 열
| 이 표의 열 | 이어지는 표 | 설명 |
|---|---|---|
| review_id | `blog_review.review_id` | 원본 리뷰와 1:1 |

## 예시 5줄
| review_id | visitor_type | visit_experience | companion | stay_time | places_mentioned | experience_elements | exhibition_reaction | visit_reason |
|---|---|---|---|---|---|---|---|---|
| | | | | | | | | |
| | | | | | | | | |
| | | | | | | | | |
| | | | | | | | | |
| | | | | | | | | |

## 참고 (값을 채울 때)
- `practice/신희연/brand/tags.json`에 블로그 리뷰 번호별 분류가 이미 있다: 원정_교통 · 원정_타지역 · 원정_행사 · 가족_아이 · 가족_체험 · 여행_여행 · 여행_주변 · 불_주차 등 14개
- 이 분류로 visit_reason(원정_), companion(가족_아이), places_mentioned(여행_주변) 일부를 채울 수 있다. 나머지 열은 리뷰를 다시 읽어야 한다
