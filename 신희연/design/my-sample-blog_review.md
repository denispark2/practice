# my-sample-blog_review — 블로그 리뷰 (공통 형식)

- 표 이름: `blog_review`
- 한 줄: 네이버 블로그 글 1개
- 상태: 예시 있음
- 출처 파일: `practice/신희연/brand/naver_blog.json` (96건, 수집 신희연)
- 수집: 반자동 (링크 등록)
- 용도: 기대치 카드, 대시보드. `blog_output` · `blog_input`을 만드는 원본

## 열
| 열 이름 | 뜻 | 예시 값 |
|---|---|---|
| review_id | 리뷰 번호. B로 시작 (`naver_blog.json`의 id) | B4 |
| written_date | 작성일 (YYYY-MM-DD) | 2026-11-12 |
| title | 글 제목 | [공연] 〈2026 오월 어머니의 연극〉 세월은 흘러가도 산천은 안다 |
| is_official | ACC 공식 블로그 글인지 (예 / 아니오) | 예 |
| link | 글 주소 | https://m.blog.naver.com/asiaculturecenter/224474247042 |

## 이어 주는 열
| 이 표의 열 | 이어지는 표 | 설명 |
|---|---|---|
| review_id | `blog_input.review_id` | 리뷰 1개에서 뽑은 방문객 정보와 1:1 |
| review_id | `blog_output.review_ids` | 전시 요약을 만들 때 근거가 된 리뷰들 |

## 예시 5줄
| review_id | written_date | title | is_official | link |
|---|---|---|---|---|
| B2 | 확인 필요 | 광주 국립아시아문화전당 전시 후기 ‘아이, 휴먼: 테크네세에 응답하기’ | 아니오 | https://m.blog.naver.com/peachhike_studio/224470486679 |
| B3 | 확인 필요 | 아이랑 실내데이트 국립아시아문화전당 인상파 찬란한 순간들 모네, 르누아르, 고흐, 세잔 | 아니오 | https://m.blog.naver.com/foryou0708/224482694151 |
| B4 | 2026-11-12 | [공연] 〈2026 오월 어머니의 연극〉 세월은 흘러가도 산천은 안다 | 예 | https://m.blog.naver.com/asiaculturecenter/224474247042 |
| B5 | 확인 필요 | 국립아시아문화전당 ACT 페스티벌 2026 아이휴먼 아이와 함께한 XR 체험 두 가지 | 아니오 | https://m.blog.naver.com/mori2010/224482557788 |
| B6 | 2026-11-18 | [공연] 2026 ACC 〈송년음악회〉 | 예 | https://m.blog.naver.com/asiaculturecenter/224481656323 |

## 메모
- written_date: `naver_blog.json`의 date 칸이 비어 있다. B4 · B6은 글 목록에 보인 날짜("26.11.12.목", "26.11.18.수")를 옮겼다. 나머지는 확인 필요
- is_official: 주소가 `blog.naver.com/asiaculturecenter`(ACC 공식 블로그, `practice/박대식/brand/my-brand-skill.md`에 적힌 주소)이면 "예"
- title: `naver_blog.json` snippet 안의 제목 줄을 그대로 옮겼다
- B4 · B6은 공연 글이다. 전시 추천에 쓸지 거를지 정해야 한다 (확인 필요)
