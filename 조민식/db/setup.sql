-- setup.sql — 조민식 MVP (OUR ACC JOURNEY) 표 만들기
-- 작성: 조민식 (Claude 보조) / 2026-12-14
-- 설계서: 조민식/db/myschema.md  ·  전시 데이터: 조민식/data/list.csv (5줄, 2026-12-14 열린 전시)
-- 쓰는 법: Supabase → SQL Editor → 이 파일 전체를 붙여 넣고 Run.
--          여러 번 실행해도 표가 두 번 생기지 않게 만들었다. 표는 비어 있는 채로 만들어진다.
-- 열 종류는 설계서대로 대부분 글자(text)로 둔다. 숫자·날짜로 나눌지는 미정 (myschema.md S1).


-- ───────── ① 전시 목록 ─────────
create table if not exists public.exhibitions (
  id           bigint generated always as identity primary key,  -- 표가 알아서 채우는 번호
  "전시 이름"   text not null unique,
  "건물"        text not null,
  "관람 시간"   text not null,
  "관람료"      text not null,
  "전시 기간"   text not null,   -- 팀 규칙: 전시 데이터에는 전시 기간 칸 필수
  "관람 마감"   text not null,
  "체감 난이도" text check ("체감 난이도" in ('상', '중', '하'))   -- 후기 없으면 비움 = 확인 못 함
);

-- 전시 5줄은 SQL로 넣지 않는다. 표를 만든 뒤 Table Editor → exhibitions →
-- Import data from CSV 로 조민식/data/list.csv 를 올린다 (id 열 없음 → id는 표가 채움).


-- ───────── ② 방문자 기록 ─────────
-- "전시 추천 받기" 한 번 = 한 줄. 저장에 동의한 사람만. 이름·연락처 칸은 두지 않는다.
create table if not exists public.responses (
  id                  bigint generated always as identity primary key,  -- "응답 번호"를 대신할지 미정 (S3)
  "결과 본 시각"       timestamptz not null default now(),
  "날짜"              date not null,                                     -- 관람하려는 날
  "누구와"            text not null check ("누구와" in ('혼자', '친구·커플', '가족')),
  "머물 시간"         text not null check ("머물 시간" in ('1시간', '2시간')),
  "관심사"            text,                                              -- 최대 2개, 쉼표로 이음. 안 골라도 됨
  "유료 여부"         text not null check ("유료 여부" in ('괜찮음', '무료만')),
  "광주시민 / 타지인"  text not null check ("광주시민 / 타지인" in ('광주시민', '타지인')),  -- README에 없음 (S5)
  "추천된 전시"        text not null,                                     -- ① 전시 이름(짧은 이름), 쉼표로 이음. 없으면 '추천 전시 없음' (S4)
  "평가"              text check ("평가" in ('기대돼요', '보통이에요', '별로예요')),  -- README에 없음 (S5)
  "평가 시각"          timestamptz,
  "유입 경로"          text not null default '직접'                        -- 링크 끝 ?src= 값
);


-- ───────── 경비원(RLS)과 출입 규칙 ─────────
-- RLS를 켜면 규칙(policy)이 없는 동작은 전부 막힌다.
-- 아래 규칙은 MVP 앱이 쓰는 만큼만 연다 (상상 — 팀이 정하지 않음).
alter table public.exhibitions enable row level security;
alter table public.responses   enable row level security;

-- 표 권한: 이 프로젝트는 새 표에 anon(브라우저 공개 키) 권한을 자동으로 주지 않음 → 직접 줌.
-- 권한(grant)은 "문을 열 수 있나", 아래 규칙(policy)은 "어떤 줄까지 되나". 둘 다 있어야 앱에서 됨.
grant select on public.exhibitions to anon, authenticated;
grant insert on public.responses   to anon, authenticated;
-- 표 통째로 비우기(truncate)는 RLS 규칙이 막지 못함 → 브라우저 역할에서는 뺌
revoke truncate on public.exhibitions, public.responses from anon, authenticated;

-- 전시 목록: 누구나 읽기만
drop policy if exists "누구나 전시 목록 읽기" on public.exhibitions;
create policy "누구나 전시 목록 읽기" on public.exhibitions
  for select to anon, authenticated using (true);

-- 방문자 기록: 누구나 새 줄 넣기만 (다른 사람 기록은 못 봄)
drop policy if exists "누구나 기록 남기기" on public.responses;
create policy "누구나 기록 남기기" on public.responses
  for insert to anon, authenticated with check (true);

-- 평가 넣기(나중에 같은 줄 고치기)는 아직 규칙 없음 → 미정.
-- 지금 앱처럼 "추천 줄 → 평가로 고치기"를 하려면 update 규칙이 필요하고,
-- 아무나 남의 줄을 고치지 못하게 하는 방법(응답 번호 확인 등)을 먼저 정해야 한다.


-- ───────── 확인 ─────────
select count(*) as "전시 수 (CSV 넣기 전 0, 넣은 뒤 5)" from public.exhibitions;
