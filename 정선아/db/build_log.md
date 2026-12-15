# build_log — Supabase로 DB 구축 시도 (정선아)

- 기간: 2026-12-14 ~ 2026-12-15
- 결과: **전시 표를 Supabase에 만들고 페이지에서 읽는 것까지 확인. 실제 서비스(OAJ) 적용은 하지 않기로 함 (12/15)**
- 저장은 지금처럼 Google Apps Script + 시트를 유지
- 키 값은 이 문서에 적지 않음

---

## 1. 무엇을 했나 (순서대로)

| # | 날짜 | 한 일 | 결과물 | 상태 |
|---|---|---|---|---|
| 1 | 12/14 | MVP 전시 목록을 CSV로 뽑음 (화면에 보이는 항목 이름 그대로, id 열 없음) | `정선아/data/list.csv` (11개) | 커밋 `15d06c3` |
| 2 | 12/14 | 목록 열을 보고 표 설계 초안 작성: 전시 / 방문자 기록 2개 | `정선아/db/my-schema.md` | 커밋 `5775bfd` |
| 3 | 12/14 | 설계서로 Supabase 표 만드는 SQL 작성 (값 없이 표만) | `정선아/db/setup.sql` | 커밋 `b5c131a` |
| 4 | 12/14 | list.csv를 Supabase에 넣으려다 실패 → 표 모양에 맞춘 가져오기용 CSV와 SQL을 따로 만듦 | `정선아/data/exhibitions-import.csv`, `정선아/db/seed-exhibitions.sql` | 커밋 `b5c131a` |
| 5 | 12/14 | Supabase 프로젝트에 표 만들고 전시 11개 넣음 (정선아가 대시보드에서 실행) | Supabase `exhibitions` 11줄 | 완료 |
| 6 | 12/14 | 실서비스 페이지(OAJ)가 결과 카드 정보를 Supabase에서 읽게 고침 → 실서비스라 되돌리고 개인 MVP에 적용 | `정선아/mvp/index.html` | **커밋 안 함** |
| 7 | 12/14 | 다시 OAJ로 진행하기로 하고 `supabase-cards` 브랜치에 적용 (푸시 안 함) | OAJ 커밋 `c202070`, `a6c7c9c` | **12/15 브랜치 삭제** |
| 8 | 12/14 | 공개 키로 표 읽기 실패 → 읽기 권한 SQL 실행 | `setup.sql`에 grant 줄 추가 | **커밋 안 함** |
| 9 | 12/14 | 화면 확인: 노마드 관람 시간을 65분으로 고치니 카드에 "약 65분" → 다시 60분으로 되돌림 | — | 확인 완료 |
| 10 | 12/14 | Apps Script를 Supabase로 바꿀 때 문제점 검토, 서브에이전트로 두 방식 비교 | 아래 4번 | 완료 |
| 11 | 12/15 | OAJ에는 적용하지 않기로 결정, `supabase-cards` 브랜치 삭제 | — | 완료 |

---

## 2. 부딪힌 문제와 해결

| 문제 | 원인 | 해결 |
|---|---|---|
| list.csv를 Supabase에 가져오기 하니 "incompatible headers" | list.csv는 화면용(한글 열 이름, 한 칸에 정보 여러 개). 표는 영어 열 이름에 칸을 나눠 둠 | 표 모양에 맞춘 `exhibitions-import.csv`를 따로 만듦 |
| 설계서·SQL·CSV 값이 서로 달라 보임 | 값은 같음. 설계 때 칸을 나누고(관람료 → 유료 여부 + 관람료), SQL에서 열 이름을 영어로 바꿈 | 설명만 함. 화면용(list.csv)과 DB용을 따로 두기로 |
| anon 키 위치를 못 찾음 | Supabase가 키 이름을 바꿈. 지금은 **Publishable key**(`sb_publishable_…`)가 기본 | Project Settings → API Keys에서 Publishable key 사용. 코드도 새 키 형식에 맞춤 |
| 공개 키로 읽기 실패 `permission denied for table exhibitions` | 새 Supabase 프로젝트는 SQL로 만든 표에 공개 키 권한을 자동으로 안 줌 | `grant select on public.exhibitions to anon, authenticated;` 실행 |
| 전시 이름이 서로 다름 (`2026 ACC 미래상: 김영은` / `김영은 《이동하는 소리》`) | Apps Script 이름과 화면 제목이 다름 | ACC 안내 주소의 `EM_` 번호로 먼저 찾고, 없으면 이름으로 |
| Apps Script 원본이 중간에 바뀜 | 박대식 Index.html이 12/11에 갱신 (몬순 관람 팁 2줄 → 4줄) | import CSV는 12/11 기준. list.csv(12/10 기준)와 팁 개수가 다름 |

---

## 3. 확인한 것

- 공개 키로 `exhibitions` 11줄 읽기 성공, `visitor_records`는 막혀 있음 (막혀 있어야 맞음)
- Supabase에서 값을 고치면 페이지를 새로고침만 해도 카드에 반영됨 (노마드 60 → 65 → 60)
- 개인 MVP: 전시 목록을 Supabase에서 받아도 추천 결과가 예전 파일 목록 버전과 똑같음 (432가지 조건 비교)
- 확인 못 함: 진짜 Apps Script 추천 결과와 이어 붙인 화면 (팀 시트에 기록이 남아서 가짜 응답으로만 확인)

---

## 4. Apps Script + 시트 vs Supabase 비교 결론 (서브에이전트 조사, 12/14)

**운영 기간(몇 주)에는 지금 방식 유지가 맞음.** Supabase는 운영이 끝난 뒤나 실습용으로.

| 기준 | Apps Script + 시트 | Supabase |
|---|---|---|
| 비용 | 무료 | 무료 (저장 500MB) |
| 일시정지 | 없음 | 7일 안 쓰면 일시정지 |
| 백업 | 시트 버전 기록 | 무료 요금제는 자동 백업 없음 |
| 중복·봇 막기 | 이미 만들어져 있음 | 다시 만들어야 함 |
| 어드민 대시보드 | 시트를 읽어서 그대로 동작 | 3개 화면을 새로 만들어야 함 |
| 팀원이 직접 고치기 | 시트에서 바로 | 팀원마다 초대 필요 |
| 집계 | 어드민 코드로 계산 | SQL로 쉬움 |

Supabase로 갈 때 방법 3가지

| 방법 | Apps Script 수정 | 설문 화면 기록 | 작업량 | 한 줄 평 |
|---|---|---|---|---|
| ① 페이지가 Supabase에도 추가 | 없음 | 안 들어감 | 작음 | 공개 키로 쓰기를 열어야 해서 가짜 줄 위험 |
| ② Apps Script가 Supabase에도 저장 | 필요 (박대식 Code.gs) | 들어감 | 중간 | 가장 안전. 시트가 계속 기준 |
| ③ 완전 전환 | 계산 로직 651줄 이식 | 따로 안 옮기면 끊김 | 큼 | 깔끔하지만 다시 만들 게 많음 |

출처: Apps Script 한도 https://developers.google.com/apps-script/guides/services/quotas , Supabase 요금 https://supabase.com/pricing (서브에이전트 확인, 2026-12-14)

---

## 5. 남은 것 (12/15 기준)

| 항목 | 상태 | 할 일 |
|---|---|---|
| `정선아/db/setup.sql` grant 줄 | 고쳤지만 커밋 안 함 | 커밋할지 정하기 |
| `정선아/mvp/index.html` Supabase 버전 | 고쳤지만 커밋 안 함, 주소·키 칸은 비어 있음 | 남길지 되돌릴지 정하기 |
| Supabase 프로젝트 | 표 2개 + 전시 11줄 있음 | 실습용으로 둘지 정하기 (7일 안 쓰면 일시정지) |
| OAJ `supabase-cards` 브랜치 | 12/15 삭제 (푸시한 적 없음) | 다시 필요하면 같은 방식으로 새로 만들기 |
