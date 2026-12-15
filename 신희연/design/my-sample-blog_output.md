# my-sample-blog_output — 블로그 출력용 (전시 요약)

- 표 이름: `blog_output`
- 한 줄: 전시 1개에 대해 블로그 리뷰에서 뽑은 요약 1줄
- 상태: **데이터 필요** (아직 만든 값이 없다. 열만 정하고 값은 비운다)
- 만들 원본: `blog_review`
- 용도: (출력용) 전시 추천 페이지의 기대치 카드

## 열
| 열 이름 | 뜻 | 예시 값 |
|---|---|---|
| exhibition_name | 전시 제목 | |
| good_summary | 좋은 점 한 문장 요약 | |
| bad_summary | 아쉬운 점 한 문장 요약 | |
| difficulty | 체감 난이도 | |
| review_ids | 요약의 근거가 된 리뷰 번호들 (B로 시작, 여러 개) | |

## 이어 주는 열
| 이 표의 열 | 이어지는 표 | 설명 |
|---|---|---|
| exhibition_name | `exhibition.exhibition_name` | 어느 전시의 요약인지 |
| review_ids | `blog_review.review_id` | 근거 리뷰 (원문 링크로 이어짐) |

## 예시 5줄
| exhibition_name | good_summary | bad_summary | difficulty | review_ids |
|---|---|---|---|---|
| | | | | |
| | | | | |
| | | | | |
| | | | | |
| | | | | |

## 확인 필요
- difficulty를 어떤 단계로 쓸지 (예: 쉬움 / 보통 / 어려움) 정하지 않았다
- readme 출력 규칙: 좋은 점 2 + 아쉬운 점 1은 고정, 내용은 랜덤 출력 → 한 전시에 요약을 여러 줄 둘지, good_summary를 2칸으로 나눌지 정해야 한다
