-- 전시 표(exhibitions)에 전시 11개 넣기
-- 근거: 박대식/ACC전시추천설문_Index.html 의 D·FIN (12/10 기준) = 정선아/data/list.csv 와 같은 원본
-- 사용법: setup.sql을 먼저 실행한 뒤, SQL Editor에 이 파일 전체를 붙여넣고 Run
-- 같은 전시명이 이미 있으면 새 값으로 덮어쓴다 (여러 번 실행해도 됨)

insert into public.exhibitions (name, tags, place, is_paid, fee, view_minutes, closing_type, closing_time_weekday, closing_time_wed_sat, tips, start_date, end_date, closed_start_date, closed_end_date, acc_url) values
  ('인상파, 찬란한 순간들', array['명화·원화', '사진·포토존', '굿즈·쇼핑']::text[], '문화창조원 복합전시 6·7관', true, '성인 13,000원', 60, '입장 마감', '17:00', '19:00', array['통합관람권(인상파+식객) 15,000원, 식객 매표소 구매', '주말 매표 대기, 사전 예매 권장', 'QR 오디오 해설, 개인 이어폰 필요']::text[], '2026-09-23', '2027-02-21', null, null, 'https://www.acc.go.kr/main/exhibition.do?PID=0202&action=Read&bnkey=EM_0000009913'),
  ('길 위의 노마드', array['체험형', '전통공예·문양', '몰입·미디어아트']::text[], '아시아문화박물관 상설전시실 1', false, null, 60, '관람 마감', '18:00', '20:00', array['넓은 규모, 구역 순서대로 관람', '의복 체험 대기 있음']::text[], '2025-11-25', '2027-11-24', null, null, 'https://www.acc.go.kr/main/exhibition.do?PID=0202&action=Read&bnkey=EM_0000009132'),
  ('몬순으로 열린 세계', array['역사·문명교류', '체험형', '자연·환경']::text[], '아시아문화박물관 상설전시실 2', false, null, 45, '관람 마감', '18:00', '20:00', array['새 주제전시 《생활에 깃든 솜씨》도 같은 전시실', '대나무 상자·부채 등 한국 공예품 66점', '예상보다 긴 관람 시간', 'VR 대기 있음']::text[], '2024-01-30', '2026-12-31', '2026-11-30', '2026-12-09', 'https://www.acc.go.kr/main/exhibition.do?PID=0202&action=Read&bnkey=EM_0000007015'),
  ('식객: 맛의 뒤편', array['만화·음식', '데이트·커플', '굿즈·쇼핑']::text[], '어린이문화원 다목적홀', true, '일반 10,000원', 45, '입장 마감', '17:30', '17:30', array['통합관람권(인상파+식객) 15,000원, 식객 매표소 구매', '한 방향 동선', '할인 다수 (문화패스 5,000원)']::text[], '2026-09-17', '2026-12-13', null, null, 'https://www.acc.go.kr/main/exhibition.do?PID=0202&action=Read&bnkey=EM_0000009927'),
  ('김영은 《이동하는 소리》', array['소리·청각', '현대미술·기술', '데이트·커플']::text[], '문화창조원 복합전시 1관', false, null, 60, '관람 마감', '18:00', '20:00', array['매시 정각 시작', '리플렛 사전 확인 권장']::text[], '2026-09-03', '2027-02-14', null, null, 'https://www.acc.go.kr/main/exhibition.do?PID=0202&action=Read&bnkey=EM_0000009929'),
  ('미틸라 회화', array['여성·삶의이야기', '체험형', '전통공예·문양']::text[], '아시아문화박물관 기획전시실 2', false, null, 20, '관람 마감', '18:00', '20:00', array['안내 영상 먼저 관람 권장', '그리기 체험 대기 있음']::text[], '2026-08-20', '2027-02-28', null, null, 'https://www.acc.go.kr/main/exhibition.do?PID=0202&action=Read&bnkey=EM_0000009948'),
  ('사변적 공동체', array['현대미술·기술', '무료', '재미·신기']::text[], '문화창조원 창제작 스튜디오', false, null, 40, '관람 마감', '18:00', '20:00', array[]::text[], '2026-11-19', '2026-11-29', null, null, 'https://www.acc.go.kr/main/exhibition.do?PID=0202&action=Read&bnkey=EM_0000010284'),
  ('샤나메의 길', array['역사·문명교류', '전통공예·문양', '무료']::text[], '아시아문화박물관 아시아이야기지도(B3)', false, null, 30, '관람 마감', '18:00', '20:00', array['색칠하는 자리와 인터랙티브 영상이 있어요', '페르시아 대서사시 〈샤나메〉 필사본과 그림', '노마드·미틸라와 같은 건물']::text[], '2026-12-01', '2027-12-31', null, null, 'https://www.acc.go.kr/main/exhibition.do?PID=0202&action=Read&bnkey=EM_0000010355'),
  ('동행: 마음으로 보는 풍경', array['사진전', '공존·희망', '무료']::text[], '문화정보원 대나무정원', false, null, 20, '관람 마감', '18:00', '20:00', array['예약 없이 자유 관람', '시각장애인과 자원봉사자가 짝을 이뤄 찍은 사진', '영광 불갑사·나주 영산강 정원 등에서 찍은 사진']::text[], '2026-12-04', '2026-12-13', null, null, 'https://www.acc.go.kr/main/exhibition.do?PID=0202&action=Read&bnkey=EM_0000010352'),
  ('돌보았던 이를 돌보는 춤', array['돌봄·관계', '춤·움직임', '무료']::text[], '문화창조원 복합전시 5관 로비', false, null, 30, '관람 마감', '18:00', '20:00', array['예약 없이 자유 관람', '돌봄을 주고받은 사람들의 이야기와 춤을 담은 영상', '인상파·김영은과 같은 건물']::text[], '2026-12-08', '2026-12-20', null, null, 'https://www.acc.go.kr/main/exhibition.do?PID=0202&action=Read&bnkey=EM_0000010344'),
  ('들어보지 못한 소리: 강석희', array['현대음악', '소리·청각', '무료']::text[], '문화창조원 복합전시 2관', false, null, 60, '관람 마감', '18:00', '20:00', array['한국 첫 전자음악 작곡가의 26곡을 여러 방식으로 들어요', '편지·사진·수첩 등 기증 자료 약 600점', '인상파·김영은과 같은 건물']::text[], '2026-12-10', '2027-05-23', null, null, 'https://www.acc.go.kr/main/exhibition.do?PID=0202&action=Read&bnkey=EM_0000010334')
on conflict (name) do update set
  tags = excluded.tags,
  place = excluded.place,
  is_paid = excluded.is_paid,
  fee = excluded.fee,
  view_minutes = excluded.view_minutes,
  closing_type = excluded.closing_type,
  closing_time_weekday = excluded.closing_time_weekday,
  closing_time_wed_sat = excluded.closing_time_wed_sat,
  tips = excluded.tips,
  start_date = excluded.start_date,
  end_date = excluded.end_date,
  closed_start_date = excluded.closed_start_date,
  closed_end_date = excluded.closed_end_date,
  acc_url = excluded.acc_url;
