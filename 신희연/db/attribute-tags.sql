-- 사용자 요청 속성 태그 27개 추가 (attribute-tags.md 초안, 2026-12-15, 신희연 · Claude 보조)
-- 1차: 공간 · 편의 14개 / 2차: 공간 밖 13개 (음식 · 동행 · 가격 · 편의 · 공간)
-- store-schema.sql을 먼저 실행한 Supabase(Haven-28's Project)에서 실행해요. 여러 번 실행해도 돼요.
-- 이 SQL은 태그 칸만 만들어요. 글(post_tags)에는 아직 붙지 않아서 근거 글 수는 모두 0이에요.

-- 1. 태그 종류에 '편의' · '가격' 추가 (지금: 음식 · 카페 · 공간 · 동행 · 후기)
alter table public.tags drop constraint if exists tags_kind_check;
alter table public.tags add constraint tags_kind_check
  check (kind in ('음식','카페','공간','동행','후기','편의','가격'));

-- 2. 사용자 요청 말 칸 (AI가 "넓은 카페" 같은 요청을 태그 키로 바꿀 때 씀)
alter table public.tags add column if not exists ask_words text;
comment on column public.tags.ask_words is '요청 말: 사용자가 이렇게 물으면 이 태그로 봐요 (· 로 구분)';
comment on column public.tags.words     is '찾을 단어: 글 본문 · 제목에서 이 태그의 근거로 볼 말 (· 로 구분)';

-- 3. 1차 공간 · 편의 속성 14개. question = 맞는 가게 구분(식사 · 카페 · 둘 다)
insert into public.tags (key, label, kind, calc_key, question, words, ask_words) values
  ('spacious',    '넓은 공간',        '편의', null, '둘 다', '넓다 · 넓은 · 좌석이 많 · 테이블 간격 · 대형 카페',        '넓은 · 큰 · 자리 많은 · 여유 있는'),
  ('floors',      '여러 층',          '편의', null, '카페',  '2층 · 3층 · 복층 · 층마다',                              '층 많은 · 복층'),
  ('terrace',     '테라스 · 루프탑',  '편의', null, '둘 다', '테라스 · 루프탑 · 야외 좌석 · 마당',                      '테라스 · 루프탑 · 야외'),
  ('window_view', '창가 · 뷰',        '편의', null, '카페',  '통창 · 창가 자리 · 뷰가 · 전망',                          '뷰 좋은 · 창가 · 통창'),
  ('quiet',       '조용한',           '편의', null, '둘 다', '조용 · 한적 · 차분 · 대화하기 좋',                        '조용한 · 한적한 · 대화하기 좋은'),
  ('work',        '작업 · 공부',      '편의', null, '카페',  '콘센트 · 노트북 · 작업하기 · 공부하기 · 카공',            '노트북 · 작업 · 공부 · 카공 · 콘센트'),
  ('parking',     '주차',             '편의', null, '둘 다', '주차 가능 · 주차장 · 발렛 · 주차 지원',                   '주차 · 차 가지고 · 차를 가지고 · 자차 · 운전'),
  ('kids',        '아이 편의',        '편의', null, '둘 다', '아기 의자 · 유아 의자 · 키즈 메뉴 · 수유 · 유모차',       '아이랑 · 아기 의자 · 유모차'),
  ('pet',         '반려동물 동반',    '편의', null, '둘 다', '애견 동반 · 반려견 동반 · 펫 프렌들리',                   '강아지 · 반려견 · 애견'),
  ('group',       '단체 · 모임',      '편의', null, '식사',  '단체석 · 룸 · 모임 · 회식 · 대관',                        '단체 · 모임 · 회식 · 룸'),
  ('solo',        '혼자 가기 좋은',   '편의', null, '둘 다', '혼밥 · 혼카페 · 바 좌석 · 1인석 · 1인 메뉴',              '혼자 · 혼밥 · 1인'),
  ('reservation', '예약 가능',        '편의', null, '식사',  '예약 · 캐치테이블 · 테이블링 · 네이버 예약',              '예약'),
  ('no_break',    '브레이크타임 없음','편의', null, '식사',  '브레이크타임 없 · 노브레이크',                            '브레이크타임 · 노브레이크 · 오후 3시 · 오후 4시 · 애매한 시간'),
  ('takeout',     '포장 · 테이크아웃','편의', null, '둘 다', '포장 · 테이크아웃 · 투고',                                '포장 · 테이크아웃')
on conflict (key) do nothing;

-- 3-2. 2차 공간 밖 속성 13개 (attribute-tags.md 3절)
insert into public.tags (key, label, kind, calc_key, question, words, ask_words) values
  ('local_food',  '광주 향토 음식',   '음식', null, '식사',  '떡갈비 · 오리탕 · 상추튀김 · 육전 · 주먹밥 · 보리밥 · 광주 대표 · 향토', '광주 음식 · 꼭 먹어야 · 꼭 먹 · 현지 · 향토 · 광주 대표'),
  ('brunch',      '브런치 · 아침',    '음식', null, '둘 다', '브런치 · 아침 식사 · 모닝 · 일찍 문',                      '브런치 · 아침 · 일찍'),
  ('not_spicy',   '안 매운 메뉴',     '음식', null, '식사',  '안 맵 · 순한 맛 · 맵기 조절 · 아이도 먹기 좋',             '안 매운 · 순한 · 아이가 먹을'),
  ('drinks',      '술 한잔',          '음식', null, '식사',  '맥주 · 낮맥 · 하이볼 · 와인 · 술 한잔 · 안주',             '술 · 한잔 · 맥주 · 와인'),
  ('vegan',       '채식 메뉴',        '음식', null, '둘 다', '비건 · 채식 · 베지테리언 · 고기 없는 메뉴',                '채식 · 비건 · 고기 안 먹'),
  ('hearty',      '양 많은',          '음식', null, '식사',  '양이 많 · 푸짐 · 든든 · 배부르',                           '양 많은 · 양이 많 · 배고픈 · 배 고픈 · 든든한'),
  ('couple',      '데이트 동행',      '동행', null, '둘 다', '데이트 · 커플 · 연인 · 남자친구 · 여자친구',               '데이트 · 연인 · 커플'),
  ('budget',      '가성비',           '가격', null, '둘 다', '가성비 · 저렴 · 착한 가격 · 가격 대비',                    '가성비 · 싼 · 저렴한 · 만 원'),
  ('special_day', '특별한 날',        '가격', null, '식사',  '기념일 · 코스 요리 · 오마카세 · 특별한 날',                '기념일 · 특별한 · 분위기 있는'),
  ('fast_serve',  '빨리 나오는',      '편의', null, '식사',  '금방 나와 · 빨리 나와 · 회전이 빠르',                      '빨리 먹 · 빨리 나오 · 금방 먹 · 시간 없 · 기차 타기 전 · 기차 시간'),
  ('souvenir',    '선물 · 포장용',    '편의', null, '카페',  '선물 · 기념품 · 선물 세트 · 박스 포장 · 사 가기 좋',       '선물 · 사 갈 · 사 가 · 기념품'),
  ('photo',       '사진 잘 나오는',   '공간', null, '둘 다', '사진 맛집 · 포토존 · 인생샷 · 사진이 잘 나와 · 인스타 감성', '사진 · 인스타 · 포토존'),
  ('comfy',       '오래 쉬기 좋은',   '공간', null, '카페',  '편안 · 아늑 · 오래 머물 · 의자가 편 · 쾌적',               '오래 앉 · 오래 머물 · 쉬기 · 쉴 곳 · 쉬어 · 아늑한')
on conflict (key) do nothing;

-- 4. 가게별 태그 근거 글 수 (AI가 "넓은 카페"를 찾을 때 이 뷰를 봐요)
--    yes = 분류 근거 · 긍정 글 수, no = 부정 글 수. 광고 "표식 있음" 글은 빼요
create or replace view public.store_tag_counts
with (security_invoker = true) as
select
  s.id    as store_id,
  s.name,
  s.kind  as store_kind,
  t.key   as tag_key,
  t.label,
  t.kind  as tag_kind,
  count(distinct pt.post_id) filter (where pt.verdict in ('긍정','분류 근거')) as yes,
  count(distinct pt.post_id) filter (where pt.verdict = '부정')               as no
from public.post_tags pt
join public.posts  p on p.id  = pt.post_id and p.ad <> '표식 있음'
join public.stores s on s.id  = p.store_id
join public.tags   t on t.key = pt.tag_key
group by s.id, s.name, s.kind, t.key, t.label, t.kind;
comment on view public.store_tag_counts is '가게 × 태그별 근거 글 수 (yes = 있음 근거, no = 부정)';

-- 5. 예: "넓은 카페" → spacious, 카페, 근거 2건 이상이고 부정보다 많은 곳 (기준 2건은 미정)
-- select name, yes, no from public.store_tag_counts
--  where tag_key = 'spacious' and store_kind = '카페' and yes >= 2 and yes > no
--  order by yes desc;

-- 확인
select kind, count(*) as n from public.tags group by kind order by kind;
