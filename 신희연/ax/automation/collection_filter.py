"""Conservative business-only eligibility, before an article counts as collected."""
import re
VERSION='business-screen-2026-11-30-v3'
VOCAB={
 'soup':['샤브샤브','샤브','국밥','순대국','순댓국','찌개','감자탕','오리탕','훠궈'],
 'noodle':['라멘','소바','쌀국수','칼국수','수제비','짬뽕'],
 'rice':['덮밥','카이센동','가츠동','부타동','솥밥','비빔밥','돈까스','돈카츠'],
 'western':['오믈렛','오므라이스','파스타','함박','피자','뇨끼','브런치','에그베네딕트','수제버거'],
 'taco':['멕시칸','퀘사디아','치미창가','나초','화이타'],
 'grill':['삼겹살','냉삼','고기구이'],
 'coffee':['핸드드립','스페셜티','필터커피','아메리카노','에스프레소','카페라떼','바닐라라떼','바닐라빈 라떼'],
 'dessert':['디저트','케이크','케익','빙수','푸딩','파블로바','프레지에','모찌'],
 'bakery':['베이글','쿠키','휘낭시에','구움과자','소금빵','굴뚝빵','꽈배기','베이커리'],
 'concept':['한옥','빈티지','콘셉트','컨셉']}
REASONS={'sponsored':'협찬·대가 제공 표현','branch_unverified':'현재 장소목록에서 상호·도로명 번호 동시 확인 못 함','multiple_places':'본문 내 여러 가게·주소가 함께 연결됨','landmark_not_target':'글의 주된 대상 확인 부족·위치 안내/하단 링크 가능','menu_context_missing':'해당 가게 메뉴·공간 문맥 근거 부족','body_unavailable':'공개 본문 확인 실패','passed':'지점·지역·메뉴 문맥 기준 통과'}
def normalized(s):return re.sub('[^가-힣a-z0-9]','',s.lower())
def road_number(s):
 m=re.search(r'([가-힣0-9·]+(?:로|길)\s*\d+(?:-\d+)?)',s)
 return normalized(m.group(1))if m else None

def screen_article(text,places,article_title=None):
 def result(code,**extra):return {'accepted':code=='passed','code':code,'reason':REASONS[code],'tags':{},'version':VERSION,**extra}
 if not text.strip():return result('body_unavailable')
 if re.search(r'제공\s*받|제공받|협찬|체험단|원고료|소정의\s*(?:수수료|대가)|서비스를\s*제공|#광고(?:\s|$)|유료\s*광고',text):return result('sponsored',ad_status='협찬·제공 표현 확인')
 nt=normalized(text);matches=[]
 for p in places:
  aliases={p['name'],re.sub(r'\s*(본점|동명점|충장점)$','',p['name'])};found=[n for n in aliases if len(normalized(n))>=2 and normalized(n)in nt];address=road_number(p['address'])
  if found and address and address in nt:matches.append((p,found))
 if len(matches)!=1:return result('multiple_places'if len(matches)>1 else'branch_unverified')
 p,aliases=matches[0]
 title_confirms=any(normalized(n)in normalized(article_title or '')for n in aliases)
 if not title_confirms and not any(normalized(n)in normalized(text[:1000])for n in aliases):return result('landmark_not_target',candidate_place_id=p['id'])
 if any(re.search(re.escape(n)+r'.{0,10}(?:2층|위층|옆|맞은편|건너편).{0,14}(?:위치|있)',text)for n in aliases):return result('landmark_not_target',candidate_place_id=p['id'])
 tags={};allowed={'coffee','dessert','bakery','concept'}if p['category']=='카페'else{'soup','noodle','rice','western','taco','grill','concept'}
 for line in re.split(r'[\n.!?。]+',text):
  if not re.search(r'메뉴|주문|판매|가격|준비|구성|\d[,\d]*\s*원|대표|전문|맛집|베이커리|로스터',line):continue
  if re.search(r'다음에는|다른\s*가게|가고\s*싶|먹고\s*싶|먹으러',line):continue
  for tag,words in VOCAB.items():
   if tag not in allowed:continue
   if tag=='dessert'and re.search('한국인의|야채죽|마무리.*죽',line):continue
   if tag=='grill'and re.search('갈비솥밥|고기덮밥|삼겹솥밥',line):continue
   if tag=='soup'and '솥밥'in p['name']:continue
   if tag=='noodle'and ('샤브'in p['name']or p.get('place_type')=='샤브샤브'):continue
   hits=[w for w in words if w in line]
   if hits:tags[tag]=sorted(set(tags.get(tag,[])+hits))
 if not tags:return result('menu_context_missing',candidate_place_id=p['id'])
 return result('passed',place_id=p['id'],place_name=p['name'],address=p['address'],tags=tags,ad_status='협찬 표현 미탐지·비광고 확정 아님',evidence_kind='venue_menu_fact',satisfaction_signal=False,subject_basis='원문 제목+본문 지점 주소'if title_confirms else'본문 도입+지점 주소')

def source_blocked(url,exclusions):
 from pipeline import canonical_url
 key=canonical_url(url)
 return any(r.get('active',True)and canonical_url(r['source_url'])==key for r in exclusions)
