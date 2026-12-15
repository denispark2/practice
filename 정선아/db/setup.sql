-- ============================================================
-- 내 MVP 표 만들기 (Supabase / PostgreSQL)
-- 근거: 정선아/db/my-schema.md (2026-12-14 초안)
-- 작성: 2026-12-14. 값은 넣지 않고 표만 만든다.
-- 사용법: Supabase 대시보드 → SQL Editor → 이 파일 전체 붙여넣기 → Run
--   여러 번 실행해도 이미 있는 표는 건드리지 않는다 (if not exists)
--
-- 열 이름: Supabase에서 다루기 쉽게 영어로 쓰고,
--   설계서의 한글 열 이름은 각 열의 설명(comment)에 적었다 → 대시보드 Table Editor에서 보임
-- 보기 목록(동행, 관심 주제, 좋았던 점 등)은 박대식/ACC전시추천설문_AppsScript.gs 값 그대로
-- ============================================================


-- ------------------------------------------------------------
-- 표 1. 전시 (exhibitions) — 전시 1개 = 1줄
-- ------------------------------------------------------------
create table if not exists public.exhibitions (
  name                 text primary key,             -- 기본 키 (설계서 미정: ACC 안내 번호로 바꿀 수도 있음)
  tags                 text[] not null default '{}',
  place                text not null,
  is_paid              boolean not null default false,
  fee                  text,                          -- 무료면 비움
  view_minutes         integer,
  closing_type         text,
  closing_time_weekday time,                          -- 화·목·금·일
  closing_time_wed_sat time,                          -- 수·토
  tips                 text[] not null default '{}',
  start_date           date,
  end_date             date,                          -- 비어 있으면 "확인 못 함"
  closed_start_date    date,
  closed_end_date      date,
  acc_url              text,

  constraint exhibitions_tags_max3      check (cardinality(tags) <= 3),
  constraint exhibitions_view_minutes   check (view_minutes is null or view_minutes > 0),
  constraint exhibitions_closing_type   check (closing_type is null or closing_type in ('입장 마감', '관람 마감')),
  constraint exhibitions_fee_if_paid    check (is_paid or fee is null),
  constraint exhibitions_period_order   check (end_date is null or start_date is null or start_date <= end_date),
  constraint exhibitions_closed_pair    check ((closed_start_date is null) = (closed_end_date is null)),
  constraint exhibitions_closed_order   check (closed_start_date is null or closed_start_date <= closed_end_date)
);

comment on table  public.exhibitions is '전시: 화면에 나오는 전시 1개 = 1줄. 팀이 고쳐 넣는 표';
comment on column public.exhibitions.name                 is '전시명 (기본 키, 화면 띠의 제목)';
comment on column public.exhibitions.tags                 is '태그 (최대 3개, # 없이 저장)';
comment on column public.exhibitions.place                is '장소 (js/places.js 장소 이름과 똑같이)';
comment on column public.exhibitions.is_paid              is '유료 여부';
comment on column public.exhibitions.fee                  is '관람료 (예: 성인 13,000원). 무료면 비움';
comment on column public.exhibitions.view_minutes         is '관람 시간(분)';
comment on column public.exhibitions.closing_type         is '마감 종류: 입장 마감 / 관람 마감';
comment on column public.exhibitions.closing_time_weekday is '마감 시각(화·목·금·일)';
comment on column public.exhibitions.closing_time_wed_sat is '마감 시각(수·토)';
comment on column public.exhibitions.tips                 is '관람 팁 (통합관람권 문장은 첫 줄)';
comment on column public.exhibitions.start_date           is '시작일';
comment on column public.exhibitions.end_date             is '종료일 (비어 있으면 확인 못 함)';
comment on column public.exhibitions.closed_start_date    is '휴실 시작일';
comment on column public.exhibitions.closed_end_date      is '휴실 종료일';
comment on column public.exhibitions.acc_url              is 'ACC 안내 (공식 전시 안내 주소)';


-- ------------------------------------------------------------
-- 표 2. 방문자 기록 (visitor_records) — 추천 1번 = 1줄
--   ① 추천 받기 → ② 사후 설문 → ③ 다시 고를래요. ②·③은 같은 줄을 나중에 채움
-- ------------------------------------------------------------
create table if not exists public.visitor_records (
  -- ① 추천 받기
  response_id            text primary key,
  anon_id                text,
  result_at              timestamptz not null default now(),
  source                 text,
  seconds_to_result      integer,
  companion              text not null,
  visit_minutes          integer not null,
  topics                 text[] not null default '{}',
  paid_choice            text not null,
  visit_date             date not null,
  rec_exhibition_1       text references public.exhibitions (name) on update cascade on delete restrict,
  rec_exhibition_2       text references public.exhibitions (name) on update cascade on delete restrict,
  rec_exhibition_3       text references public.exhibitions (name) on update cascade on delete restrict,
  total_minutes          integer,

  -- ② 사후 설문
  survey_status          text not null default '안 함',
  survey_at              timestamptz,
  expect_score           smallint,
  good_points            text[] not null default '{}',
  bad_points             text[] not null default '{}',
  other_reason           text,
  seconds_to_survey      integer,

  -- ③ 다시 고를래요
  retried                boolean not null default false,
  retry_reasons          text[] not null default '{}',
  retry_other_reason     text,

  constraint visitor_companion      check (companion in ('혼자', '커플·친구', '가족')),
  constraint visitor_visit_minutes  check (visit_minutes in (60, 120)),
  constraint visitor_topics         check (cardinality(topics) <= 2
                                           and topics <@ array['명화·그림', '체험', '미디어·사운드', '역사·문화', '포토존·인증']::text[]),
  constraint visitor_paid_choice    check (paid_choice in ('괜찮음', '무료만')),
  constraint visitor_seconds        check ((seconds_to_result is null or seconds_to_result >= 0)
                                           and (seconds_to_survey is null or seconds_to_survey >= 0)),
  constraint visitor_total_minutes  check (total_minutes is null or total_minutes >= 0),
  constraint visitor_survey_status  check (survey_status in ('완료', '안 함')),
  constraint visitor_expect_score   check (expect_score is null or expect_score between 1 and 5),
  constraint visitor_good_points    check (good_points <@ array[
                                             '내 취향에 맞는 전시가 나왔어요',
                                             '추천 이유가 납득되고 전시가 쉽게 이해돼요',
                                             '위치와 관람 시간을 미리 알 수 있어 좋아요',
                                             '후기 요약 덕분에 분위기를 알겠어요',
                                             '고르는 시간이 줄었어요',
                                             '기타 (직접 입력)']::text[]),
  constraint visitor_bad_points     check (bad_points <@ array[
                                             '내 취향과 다른 전시가 나왔어요',
                                             '추천 이유나 전시 설명이 잘 이해되지 않아요',
                                             '전시 위치나 관람 시간 안내가 부족해요',
                                             '머물 시간에 맞지 않아요',
                                             '기타 (직접 입력)']::text[]),
  constraint visitor_retry_reasons  check (retry_reasons <@ array[
                                             '내 취향과 다른 전시가 나왔어요',
                                             '추천 이유나 전시 설명이 잘 이해되지 않아요',
                                             '전시 위치나 관람 시간 안내가 부족해요',
                                             '머물 시간에 맞지 않아요',
                                             '기타 (직접 입력)']::text[]),
  constraint visitor_other_len      check (other_reason is null or char_length(other_reason) <= 200),
  constraint visitor_retry_other_len check (retry_other_reason is null or char_length(retry_other_reason) <= 200)
);

comment on table  public.visitor_records is '방문자 기록: 추천 1번 = 1줄. 사후 설문·다시 고를래요는 같은 줄에 채움';
comment on column public.visitor_records.response_id        is '응답 번호 (기본 키, 브라우저가 만든 무작위 글자)';
comment on column public.visitor_records.anon_id            is '익명 ID (team으로 시작하면 팀원 → 집계 제외)';
comment on column public.visitor_records.result_at          is '결과 본 시각';
comment on column public.visitor_records.source             is '유입 경로: blog / insta / field / community / 직접 / 기타';
comment on column public.visitor_records.seconds_to_result  is '결과까지 걸린 시간(초)';
comment on column public.visitor_records.companion          is '동행: 혼자 / 커플·친구 / 가족';
comment on column public.visitor_records.visit_minutes      is '관람 시간: 60 / 120 (분)';
comment on column public.visitor_records.topics             is '관심 주제 (0~2개)';
comment on column public.visitor_records.paid_choice        is '유료 전시: 괜찮음 / 무료만';
comment on column public.visitor_records.visit_date         is '기준일 (방문자가 고른 방문 날짜)';
comment on column public.visitor_records.rec_exhibition_1   is '추천 전시 1 (1등 추천, 전시.전시명)';
comment on column public.visitor_records.rec_exhibition_2   is '추천 전시 2';
comment on column public.visitor_records.rec_exhibition_3   is '추천 전시 3';
comment on column public.visitor_records.total_minutes      is '총 시간(분): 관람 시간 합 + 건물 옮길 때마다 10분';
comment on column public.visitor_records.survey_status      is '사후 설문: 완료 / 안 함';
comment on column public.visitor_records.survey_at          is '설문 낸 시각';
comment on column public.visitor_records.expect_score       is '기대 부합(1~5)';
comment on column public.visitor_records.good_points        is '좋았던 점 (4~5점일 때)';
comment on column public.visitor_records.bad_points         is '아쉬웠던 점 (1~3점일 때)';
comment on column public.visitor_records.other_reason       is '기타 이유(직접 입력), 200자까지';
comment on column public.visitor_records.seconds_to_survey  is '설문까지 걸린 시간(초)';
comment on column public.visitor_records.retried            is '다시 고름';
comment on column public.visitor_records.retry_reasons      is '다시 고른 이유';
comment on column public.visitor_records.retry_other_reason is '다시 고른 이유 기타(직접 입력), 200자까지';

-- 대시보드에서 자주 거르는 칸
create index if not exists visitor_records_result_at_idx on public.visitor_records (result_at);
create index if not exists visitor_records_anon_id_idx   on public.visitor_records (anon_id);
create index if not exists visitor_records_rec1_idx      on public.visitor_records (rec_exhibition_1);


-- ------------------------------------------------------------
-- 읽기·쓰기 권한 (RLS = 줄 단위 잠금)
--   Supabase는 표를 만들면 공개 주소로 열리므로 잠금을 먼저 켠다
--   - 전시: 누구나 읽기만 가능 (페이지가 전시 목록을 읽음)
--   - 방문자 기록: 공개 키로는 읽기·쓰기 모두 막음.
--     저장은 서버(Vercel 함수 등)가 비밀 키(service_role)로 한다 → 미정, 요청 사항 참고
-- ------------------------------------------------------------
-- 새 Supabase 프로젝트는 SQL로 만든 표에 공개 키 권한을 자동으로 주지 않는다 (2026-12-14 확인: permission denied)
--   전시 표만 읽기 권한을 준다. 방문자 기록 표에는 주지 않는다
grant select on public.exhibitions to anon, authenticated;

alter table public.exhibitions     enable row level security;
alter table public.visitor_records enable row level security;

drop policy if exists "전시 누구나 읽기" on public.exhibitions;
create policy "전시 누구나 읽기" on public.exhibitions
  for select to anon, authenticated using (true);
