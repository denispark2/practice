# my-sample-place_output — 플레이스 출력용 (전시 요약)

- 표 이름: `place_output`
- 한 줄: 전시 1개에 대해 방문자 리뷰에서 뽑은 요약 1줄
- 상태: **데이터 필요** (아직 만든 값이 없다. 열만 정하고 값은 비운다)
- 만들 원본: `place_review`
- 용도: (출력용) 전시 추천 페이지의 기대치 카드

## 열
| 열 이름 | 뜻 | 예시 값 |
|---|---|---|
| exhibition_name | 전시 제목 | |
| good_summary | 좋은 점 한 문장 요약 | |
| bad_summary | 아쉬운 점 한 문장 요약 | |
| difficulty | 체감 난이도 | |
| review_ids | 요약의 근거가 된 리뷰 번호들 (N으로 시작, 여러 개) | |

## 이어 주는 열
| 이 표의 열 | 이어지는 표 | 설명 |
|---|---|---|
| exhibition_name | `exhibition.exhibition_name` | 어느 전시의 요약인지 |
| review_ids | `place_review.review_id` | 근거 리뷰 |

## 예시 5줄
| exhibition_name | good_summary | bad_summary | difficulty | review_ids |
|---|---|---|---|---|
| | | | | |
| | | | | |
| | | | | |
| | | | | |
| | | | | |

## 확인 필요
- `blog_output`과 열이 같다. 두 표를 하나로 합치고 출처 열(블로그 / 플레이스)만 둘지 정해야 한다
- difficulty 단계는 정하지 않았다
