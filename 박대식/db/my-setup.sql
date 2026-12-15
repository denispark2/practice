-- my-setup.sql — 박대식 MVP (OUR ACC JOURNEY) 표 만들기
-- 작성: 박대식 (Claude 보조) / 2026-12-14
-- 설계서: 박대식/db/my-schema.md (열 이름 그대로)
-- 쓰는 법: Supabase → SQL Editor → 이 파일 전체를 붙여 넣고 Run.
--          값은 넣지 않는다. 전시 11줄은 Table Editor → exhibitions → Import data from CSV 로
--          박대식/data/list.csv 를 올린다 (CSV 머리글 = 표 1 열 이름).
-- 여러 번 실행해도 표·정책이 두 번 생기지 않는다. 비밀 키는 이 파일에 없다.


-- ───────── 표 1. 전시 (= 강의의 items) ─────────
create table if not exists public.exhibitions (
  "전시 키"           text primary key,             -- 기본 키. 추천 계산이 쓰는 이름
  "화면 제목"         text not null,
  "태그"              text,                         -- 띄어쓰기로 구분, 3개
  "장소"              text not null,
  "관람 시간(분)"     integer not null check ("관람 시간(분)" > 0),
  "관람료"            text not null,                -- '무료' 또는 '성인 13,000원' 같은 글
  "통합관람권"        text,                         -- 인상파·식객만. 나머지 비움
  "시작일"            date not null,
  "종료일"            date,
  "휴실 시작일"       date,
  "휴실 종료일"       date,
  "마감 종류"         text not null check ("마감 종류" in ('입장 마감', '관람 마감')),
  "마감(화·목·금·일)" time not null,
  "마감(수·토)"       time not null,
  "관람 팁"           text,                         -- ' / '로 구분
  "좋았던 점(후기)"   text,
  "아쉬운 점(후기)"   text,
  "포스터 이미지"     text,
  "ACC 안내"          text
);


-- ───────── 표 2. 방문자 기록 (= 강의의 likes) ─────────
-- 추천 1번 = 1줄. 이름·연락처 칸 없음.
create table if not exists public.visitor_records (
  -- ① 추천 받기
  "응답 번호"               text primary key,
  "익명 ID"                 text,                    -- team 으로 시작하면 팀원 → 집계 제외
  "결과 본 시각"            timestamptz not null default now(),
  "유입 경로"               text not null default '직접',
  "결과까지 걸린 시간(초)"  integer,
  "동행"                    text not null check ("동행" in ('혼자', '커플·친구', '가족')),
  "관람 시간"               integer not null check ("관람 시간" in (60, 120)),   -- 분
  "관심 주제"               text,                    -- 0~2개, 쉼표로 이음
  "유료 전시"               text not null check ("유료 전시" in ('괜찮음', '무료만')),
  "기준일"                  date not null,
  "추천 전시 1"             text references public.exhibitions ("전시 키"),
  "추천 전시 2"             text references public.exhibitions ("전시 키"),
  "추천 전시 3"             text references public.exhibitions ("전시 키"),
  "총 시간(분)"             integer,
  -- ② 사후 설문
  "사후 설문"               text not null default '안 함' check ("사후 설문" in ('완료', '안 함')),
  "설문 낸 시각"            timestamptz,
  "기대 부합(1~5)"          integer check ("기대 부합(1~5)" between 1 and 5),
  "좋았던 점"               text,
  "아쉬웠던 점"             text,
  "기타 이유(직접 입력)"    text check (char_length("기타 이유(직접 입력)") <= 2000),
  "설문까지 걸린 시간(초)"  integer,
  -- ③ 다시 고를래요
  "다시 고름"               text check ("다시 고름" = '예'),
  "다시 고른 이유"          text,
  "다시 고른 이유 기타(직접 입력)" text check (char_length("다시 고른 이유 기타(직접 입력)") <= 2000)
);


-- ───────── 경비원(RLS)과 출입 규칙 ─────────
-- RLS를 켜면 규칙이 없는 동작은 전부 막힌다.
alter table public.exhibitions     enable row level security;
alter table public.visitor_records enable row level security;

-- 전시: 누구나 읽기 (이 규칙이 빠지면 화면이 비어 보임)
drop policy if exists "누구나 전시 읽기" on public.exhibitions;
create policy "누구나 전시 읽기" on public.exhibitions
  for select to anon, authenticated using (true);

-- 방문자 기록: 누구나 추가만 (읽기·고치기·지우기 안 됨)
drop policy if exists "누구나 기록 추가" on public.visitor_records;
create policy "누구나 기록 추가" on public.visitor_records
  for insert to anon, authenticated with check (true);

-- 출입 권한 (2026-12-14 추가): 새 Supabase 프로젝트는 표를 만들어도 공개용 키(anon)에
-- 권한을 주지 않는다. 규칙(policy)만 있으면 "permission denied"가 나서 화면이 비어 보임.
grant select on public.exhibitions     to anon, authenticated;
grant insert on public.visitor_records to anon, authenticated;

-- 미정: ②사후 설문·③다시 고름은 지금 시트처럼 "같은 줄 고치기"라 update 규칙이 필요하다.
--       남의 줄을 못 고치게 하는 방법(응답 번호 확인 등)을 정하기 전까지는 열지 않는다.


-- ───────── 확인 ─────────
-- CSV 올리기 전에는 0, 올린 뒤에는 11이어야 함
select count(*) as "전시 수" from public.exhibitions;
