# my-sample-place_input — 플레이스 입력용 (방문객 정보)

- 표 이름: `place_input`
- 한 줄: 방문자 리뷰 1개에서 뽑은 방문객 정보 1줄
- 상태: **데이터 필요** (아직 만든 값이 없다. 열만 정하고 값은 비운다)
- 만들 원본: `place_review`
- 용도: (입력용) 전시 큐레이션

## 열
| 열 이름 | 뜻 | 예시 값 |
|---|---|---|
| review_id | 리뷰 번호 (N으로 시작) | |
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
| review_id | `place_review.review_id` | 원본 리뷰와 1:1 |

## 예시 5줄
| review_id | visitor_type | visit_experience | companion | stay_time | places_mentioned | experience_elements | exhibition_reaction | visit_reason |
|---|---|---|---|---|---|---|---|---|
| | | | | | | | | |
| | | | | | | | | |
| | | | | | | | | |
| | | | | | | | | |
| | | | | | | | | |

## 참고 (값을 채울 때)
- visit_experience: `practice/신희연/brand/naver_visitor.json`의 visit 칸(몇 번째 방문인지)에서 바로 채울 수 있다
- `practice/신희연/brand/tags.json`의 N 번호별 분류(원정_행사 · 가족_아이 · 여행_주변 등 14개)로 visit_reason · companion · places_mentioned 일부를 채울 수 있다
- `blog_input`과 열이 같다. 합칠지 정해야 한다
