# my-sample-exhibition — 전시 목록

- 표 이름: `exhibition`
- 한 줄: ACC 전시 1개
- 상태: 예시 있음 (빈 칸이 많음)
- 출처 파일: `박대식/아시아문화전당조사.md` · `practice/신희연/archive/` 글 요약 4개 · `정선아/자료/reviews_naver.csv` (2026-11-24 삭제) · `practice/신희연/brand/naver_blog.json`
- 수집: 수동 (ACC 공식 안내, 공공데이터포털 전시 목록)
- 용도: 코스, 카드

## 열
| 열 이름 | 뜻 | 예시 값 |
|---|---|---|
| exhibition_name | 전시명 | 인상파, 찬란한 순간들 |
| space_name | 장소(관) — 건물 이름 | 문화창조원 |
| hall | 장소(관) — 관 이름 | 복합전시 6·7관 |
| period | 기간 | 2026.9.23.~2027.2.21. |
| is_paid | 유료 / 무료 | 유료 |
| price | 가격 | 성인 13,000원 · 청소년 10,000원 |
| is_hands_on | 체험형인지 (예 / 아니오) | 확인 필요 |
| audience | 관람 대상 | 확인 필요 |
| est_minutes | 예상 소요(분, 추정) | 확인 필요 |
| interest_tags | 관심 태그 | 확인 필요 |

## 이어 주는 열
| 이 표의 열 | 이어지는 표 | 설명 |
|---|---|---|
| space_name | `space.space_name` | 전시가 열리는 건물 → 코스 동선 |
| exhibition_name | `blog_output.exhibition_name` · `place_output.exhibition_name` | 전시별 리뷰 요약 |
| exhibition_name | `place_review.exhibition_names` | 리뷰에 나온 전시 (이름 맞추기 필요) |

## 예시 5줄
| exhibition_name | space_name | hall | period | is_paid | price | is_hands_on | audience | est_minutes | interest_tags |
|---|---|---|---|---|---|---|---|---|---|
| 인상파, 찬란한 순간들 | 문화창조원 | 복합전시 6·7관 | 2026.9.23.~2027.2.21. | 유료 | 성인 13,000원 · 청소년 10,000원 | 확인 필요 | 확인 필요 | 확인 필요 | 확인 필요 |
| ACT 페스티벌 2026 〈아이, 휴먼: 테크네세에 응답하기〉 | 문화창조원 | 복합전시 3·4관 | ~2026.11.8. / 블로그 B2: 2026.12.31.까지 | 확인 필요 | 확인 필요 | 예 | 확인 필요 | 확인 필요 | 확인 필요 |
| 식객: 맛의 뒤편 | 확인 필요 | 확인 필요 | 확인 필요 | 확인 필요 | 확인 필요 | 확인 필요 | 확인 필요 | 확인 필요 | 확인 필요 |
| Useless but Beautiful 쓸모없는 그러나 아름다운 (ACC 뉴스트 세 번째 전시) | 문화창조원 | 전시 7관 | 2026.6.18.~7.19. | 확인 필요 | 확인 필요 | 확인 필요 | 확인 필요 | 확인 필요 | 확인 필요 |
| 잔상: Afterimage of Design (ACC 지역 예비예술가 발굴전) | 문화정보원 | 대나무정원 | 2026.11.5.~11.22. | 확인 필요 | 확인 필요 | 확인 필요 | 확인 필요 | 확인 필요 | 확인 필요 |

## 값의 출처
| 전시 | 쓴 값 | 출처 파일 |
|---|---|---|
| 인상파, 찬란한 순간들 | 관 · 기간 | `박대식/아시아문화전당조사.md` (ACC 현재전시 상세 확인) |
| 인상파, 찬란한 순간들 | 가격 | `practice/신희연/archive/post-acc-impressionism-review.md` (블로그 후기 요약) |
| ACT 페스티벌 2026 | 관 · "11월 8일까지" · 체험형 | `practice/신희연/archive/post-act-festival-review.md` (전남광주문화관광 공식블로그 요약). 체험형 근거: 관람객 숨결에 반응하는 작품 등 직접 참여하는 작품 |
| ACT 페스티벌 2026 | "2026년 12월 31일까지" | `practice/신희연/brand/naver_blog.json` B2 |
| 식객: 맛의 뒤편 | 전시명 | `정선아/자료/reviews_naver.csv` (2026-11-24 삭제) 14번 ("식객 : (맛의 뒤편)") |
| Useless but Beautiful | 관 · 기간 | `practice/신희연/archive/post-acc-newst-exhibition.md` (ACC 공식 블로그 요약) |
| 잔상 | 관 · 기간 | `practice/신희연/archive/post-acc-student-design-exhibition.md` (블로그 후기 요약) |

## 확인 필요
- ACT 페스티벌 2026 기간: 두 자료가 다르다 (11.8. / 12.31.). 둘 다 적어 두었다. 공식 누리집으로 확인 필요
- 잔상 장소: 블로그 요약은 "문화정보원 대나무정원", `박대식/아시아문화전당조사.md`는 "문화창조원 B3 대나무정원"(도슨트 장소)이라 적었다. 어느 건물인지 확인 필요
- est_minutes: ACC 공식 페이지에 소요 시간 항목이 없다 (`박대식/전시관람시간조사.md`). 추정 방법(관 면적 · 작품 수)을 정한 뒤 채운다
- 인상파 audience: 할인 기준으로 성인 · 청소년 구분은 있으나 관람 가능 연령은 팀 파일에 없다
