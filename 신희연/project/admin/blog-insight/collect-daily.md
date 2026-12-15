# 매일 자동 수집 (ego-browser)

ego-browser(ego lite, 네이버 로그인 상태)에서 두 블로그 통계를 읽어 `inputs/<날짜>.md`를 채우고 정리 파일을 다시 만듭니다.

## 실행 (한 줄)
```bash
"신희연/project/admin/blog-insight/run_daily.sh"
```
안에서 하는 일:
1. `collect_naver_stats.mjs` (ego-browser): 블로그마다
   - 주인 확인: `admin.blog.naver.com/<ID>/stat/uv`가 로그인 화면으로 넘어가면 `login_required`로 두고 건너뜀
   - 순방문자수 `blog.stat.naver.com/blog/visit/uv?blogId=<ID>`: 최근 15일
   - 방문 횟수 `blog.stat.naver.com/blog/visit/visit?blogId=<ID>`: 최근 15일
   - 조회수 순위 `blog.stat.naver.com/blog/rank/cv/content?blogId=<ID>`: 어제 하루치
   - 결과 → `stats-latest.json`
2. `update_blog_insight.py --ingest`: 최근 7일 입력 파일을 만들거나 채움(빠진 날 자동 보충) → `blog-insight.md`, `sheet-일별노출.tsv` 갱신

## 확인된 것 (2026-12-10 첫 실행)
- seminiyeon: ego-browser에 로그인돼 있어 수집됨 (12/3~12/9 순방문자 0, 방문 0, 조회수 순위 없음)
- 0228heeyeon: 다른 네이버 계정이라 `login_required`. ego-browser에서 이 계정으로도 로그인해야 수집됨
  - 주의: `blog.stat.naver.com`은 주인이 아니어도 에러 없이 0을 보여 줌 → 그래서 관리 화면으로 주인 확인을 먼저 함
- 한 브라우저에서 네이버는 한 계정만 로그인됨. 두 블로그를 같이 받으려면 0228heeyeon을 seminiyeon 계정에 공동운영자로 넣는 등 방법이 필요 → 미정

## 손으로 남는 것
- admin 대시보드의 링크 방문 · 시작하기 · 추천 결과 · 설문 제출 (Google 로그인 뒤) → 입력 파일에 직접
- `sheet-일별노출.tsv` 줄을 시트 `일별 노출` 탭에 붙여 넣기 (구글 시트 연결 없음, blog 칸 이름 미정)
- 조회수 순위는 그날 하루치만 받음. 실행을 빠뜨린 날의 글별 조회수는 다시 받지 않음

## 하지 않는 것
- 로그인, 비밀번호 입력, 블로그 설정 · 글 수정
