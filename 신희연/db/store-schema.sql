-- 동명동 맛집 · 카페 표 (store-schema.md 초안을 Supabase(Postgres)로 옮긴 것)
-- 작성: 신희연 (Claude 보조) / 2026-12-14
-- 열 이름은 API에서 쓰기 쉽게 영문으로 두고, 화면 · 문서 이름(한글)은 COMMENT에 적었어요.
-- 표만 만들어요. 데이터는 넣지 않아요. 여러 번 실행해도 되도록 IF NOT EXISTS를 썼어요.

-- ④ 태그
create table if not exists public.tags (
  key          text primary key,
  label        text not null,
  kind         text not null check (kind in ('음식','카페','공간','동행','후기')),
  calc_key     text,
  question     text,
  words        text
);
comment on table  public.tags is '④ 태그: 태그 하나 = 한 줄';
comment on column public.tags.key      is '태그 키 (예: soup)';
comment on column public.tags.label    is '화면 글자 (예: 국물)';
comment on column public.tags.kind     is '종류';
comment on column public.tags.calc_key is '계산 키 (Data.gs themes 키, 예: noodle → quick)';
comment on column public.tags.question is '연결 문항';
comment on column public.tags.words    is '찾은 단어 (제목 태그용)';

-- ① 가게
create table if not exists public.stores (
  id           text primary key,
  name         text not null,
  aliases      text[] not null default '{}',
  kind         text not null check (kind in ('식사','카페')),
  address      text not null,
  lat          double precision,
  lng          double precision,
  walk_min     integer check (walk_min >= 0),
  waiting      boolean,
  late         text not null default '확인 못 함' check (late in ('예','아니요','확인 못 함')),
  status       text not null default '확인 못 함' check (status in ('영업','폐업','확인 못 함')),
  checked_on   date
);
comment on table  public.stores is '① 가게: 가게 하나 = 한 줄';
comment on column public.stores.id         is '가게 ID (Data.gs id 그대로: venue-… 8곳, S201~S300 100곳)';
comment on column public.stores.name       is '가게';
comment on column public.stores.aliases    is '다른 이름';
comment on column public.stores.kind       is '구분';
comment on column public.stores.address    is '도로명 주소';
comment on column public.stores.lat        is '위도';
comment on column public.stores.lng        is '경도';
comment on column public.stores.walk_min   is '도보 분 (ACC 5·18민주광장 기준)';
comment on column public.stores.waiting    is '웨이팅 있음';
comment on column public.stores.late       is '늦게까지';
comment on column public.stores.status     is '상태';
comment on column public.stores.checked_on is '확인일';

-- ② 글
create table if not exists public.posts (
  id            text primary key,
  store_id      text not null references public.stores(id) on update cascade,
  posted_on     date not null,
  collected_on  date not null,
  url           text not null unique,
  evidence      text not null check (evidence in ('후기 판정','분류 근거','가게 사실')),
  ad            text not null default '확인 못 함' check (ad in ('미탐지','표식 있음','자비 결제 표기','확인 못 함')),
  ad_note       text,
  ccl           text not null default '확인 못 함' check (ccl in ('있음','없음','확인 못 함')),
  search_query  text
);
comment on table  public.posts is '② 글: 수집한 블로그 글 하나 = 한 줄. 작성자 이름 · 연락처 · 성별 · 관계는 저장하지 않음';
comment on column public.posts.id           is '수집 ID (예: N1210-053, S001)';
comment on column public.posts.store_id     is '가게 ID';
comment on column public.posts.posted_on    is '게시일';
comment on column public.posts.collected_on is '수집일';
comment on column public.posts.url          is '원문 주소 (m. 없이)';
comment on column public.posts.evidence     is '근거 종류 (지금 storelist의 추천 반영)';
comment on column public.posts.ad           is '광고';
comment on column public.posts.ad_note      is '광고 메모';
comment on column public.posts.ccl          is 'CCL';
comment on column public.posts.search_query is '검색어';
create index if not exists posts_store_id_idx on public.posts(store_id);

-- ③ 글 태그
create table if not exists public.post_tags (
  post_id   text not null references public.posts(id) on delete cascade,
  tag_key   text not null references public.tags(key) on update cascade,
  verdict   text not null check (verdict in ('긍정','분류 근거','부정','혼합','중립')),
  source    text not null check (source in ('본문','제목')),
  primary key (post_id, tag_key, source)
);
comment on table  public.post_tags is '③ 글 태그: 글 하나 × 태그 하나 = 한 줄';
comment on column public.post_tags.post_id is '수집 ID';
comment on column public.post_tags.tag_key is '태그 키';
comment on column public.post_tags.verdict is '판정';
comment on column public.post_tags.source  is '어디서';
create index if not exists post_tags_tag_key_idx on public.post_tags(tag_key);

-- (뷰) 누적 장소: 손으로 고치지 않고 계산
create or replace view public.store_summary
with (security_invoker = true) as
select
  s.id,
  s.name,
  s.kind,
  count(distinct p.id) filter (where p.ad <> '표식 있음')                             as post_count,
  count(distinct p.id) filter (where t.tag_key = 'friend')                           as friend_count,
  count(distinct p.id) filter (where t.tag_key = 'family')                           as family_count,
  min(p.posted_on)                                                                   as first_posted,
  max(p.posted_on)                                                                   as last_posted
from public.stores s
left join public.posts p     on p.store_id = s.id
left join public.post_tags t on t.post_id = p.id and t.verdict in ('긍정','분류 근거')
group by s.id, s.name, s.kind;
comment on view public.store_summary is '(뷰) 누적 장소: 가게별 글 수 · 동행 수 · 첫/마지막 게시일';

-- 보안: 공개 API로 아무나 읽고 쓰지 못하게 RLS를 켜요 (정책은 아직 없음 = 대시보드 · 서비스 키만 접근)
alter table public.tags      enable row level security;
alter table public.stores    enable row level security;
alter table public.posts     enable row level security;
alter table public.post_tags enable row level security;

-- ④ 태그 12개 (storelist.md 분류 태그 기준, build_data.py COLLECTION_TAGS)
insert into public.tags (key, label, kind, calc_key, question) values
  ('concept','공간 콘셉트','공간','concept','Q3 카페 취향'),
  ('soup','국물','음식','soup','Q2 따뜻한 국물'),
  ('dessert','디저트','카페','dessert','Q3 카페 취향'),
  ('noodle','면','음식','quick','Q2 가볍고 빠르게'),
  ('family','가족 동행','동행',null,'누구와 왔어요?'),
  ('coffee','커피','카페','coffee','Q3 카페 취향'),
  ('friend','친구 동행','동행',null,'누구와 왔어요?'),
  ('rice','한 그릇','음식','quick','Q2 가볍고 빠르게'),
  ('grill','고기 구이','음식','grill','Q2 고기·술 한잔'),
  ('western','양식','음식','western','Q2 양식·멕시칸'),
  ('bakery','베이커리','카페','bakery','Q3 카페 취향'),
  ('taco','멕시칸','음식','taco','Q2 양식·멕시칸')
on conflict (key) do nothing;

-- 정책 (2026-12-14 추가): ① 가게(이름 · 위치)는 누구나 읽고 새로 추가할 수 있어요.
-- 고치기 · 지우기 정책은 만들지 않아서, 로그인하지 않은 사람은 고치거나 지울 수 없어요.
do $$
begin
  if not exists (select 1 from pg_policies where schemaname = 'public' and tablename = 'stores' and policyname = 'stores_select_anyone') then
    create policy stores_select_anyone on public.stores for select to anon, authenticated using (true);
  end if;
  if not exists (select 1 from pg_policies where schemaname = 'public' and tablename = 'stores' and policyname = 'stores_insert_anyone') then
    create policy stores_insert_anyone on public.stores for insert to anon, authenticated with check (true);
  end if;
end $$;
-- 정책만으로는 안 돼요: 이 프로젝트는 anon · authenticated에 표 권한이 기본으로 없어서, 읽기 · 추가 권한만 줘요.
grant select, insert on public.stores to anon, authenticated;

-- ④ 태그에 근거 블로그 수 (2026-12-14 추가). 글을 더 넣은 뒤에는 아래 update를 다시 실행하면 숫자가 맞춰져요.
alter table public.tags add column if not exists post_count integer not null default 0;
comment on column public.tags.post_count is '근거 블로그 수 (이 태그가 붙은 글 수, 광고 표식 있음 제외, 판정 긍정·분류 근거만)';
update public.tags t set post_count = coalesce(x.n, 0)
from (select t2.key, count(distinct pt.post_id) as n
      from public.tags t2
      left join public.post_tags pt on pt.tag_key = t2.key and pt.verdict in ('긍정','분류 근거')
      left join public.posts p on p.id = pt.post_id and p.ad <> '표식 있음'
      where p.id is not null or pt.post_id is null
      group by t2.key) x
where x.key = t.key;
