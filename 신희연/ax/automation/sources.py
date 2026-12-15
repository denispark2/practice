"""Read only the two approved storelist files; never traverse archived sources."""
import hashlib,re
from collections import defaultdict
from pipeline import canonical_url
from recommend import title_tags,RULES

def plain(s):return re.sub(r'\[([^\]]+)\]\([^)]*\)',r'\1',s).replace('**','').strip()

def field(block,label):
    m=re.search(r'^- '+re.escape(label)+r':\s*(.*)$',block,re.M)
    return m.group(1).strip() if m else ''

def parse_sources(text):
    reviews={}
    headings=list(re.finditer(r'^#{2,5}\s+([^\n]+)',text,re.M))
    for i,h in enumerate(headings):
        header=h.group(1);ids=re.findall(r'\b(?:S|W)\d{3}\b',header)
        if not ids:continue
        block=text[h.end():headings[i+1].start() if i+1<len(headings) else len(text)]
        if '중복 제거' in block[:250] and not field(block,'URL'):continue
        title=field(block,'자료 이름');rawurl=field(block,'URL')
        urls=re.findall(r'https?://[^\s)<>]+',rawurl)
        if not title or not urls:continue
        link=field(block,'업체 연결');pid=re.search(r'장소 ID\s*`?(\d+)',link)
        positive=field(block,'추천용 긍정 집계 태그') or field(block,'분석 태그 / 긍정(+1)')
        negative=' '.join(field(block,k) for k in ['긍정에서 제외한 부정 태그','긍정에서 제외한 혼합 태그','분석 태그 / 부정(0)','분석 태그 / 혼합(0)'])
        name=re.sub(r'^(?:S|W)\d{3}\s*[·.]?\s*','',header).strip()
        ad=field(block,'저작권·광고')
        for rid in ids:
            reviews[rid]=dict(id=rid,name=name,title=plain(title),url=canonical_url(urls[0]),date=field(block,'자료 기준일'),place_id=pid.group(1) if pid else None,positive=positive,negative=negative,advertising='예' if re.search(r'광고 여부\s*\(?예',ad) else '?',review_status='규칙 자동 판정·사람 검토 필요' if rid.startswith('W') else '기존 자료 판정·확인 범위 제한',source_file='신희연/research/storelist(출처).md',source_anchor=rid.lower())
    return reviews

def parse_places(text,reviews):
    rows=[];headers=[];category=None
    for line in text.splitlines():
        if line.startswith('#'):
            headers=[]
            if re.match(r'^#{3,5}\s*카페',line):category='카페'
            elif re.match(r'^#{3,5}\s*맛집',line):category='맛집'
            elif re.match(r'^#{3,5}\s*주점',line):category='주점'
        if not line.startswith('|'):continue
        cells=[c.strip() for c in re.split(r'(?<!\\)\|',line)[1:-1]]
        if any('도보' in c for c in cells) and any(c in ('장소','가게') for c in cells):headers=cells;continue
        if not headers or len(cells)!=len(headers) or all(re.fullmatch('[- :]+',c or '-') for c in cells):continue
        item=dict(zip(headers,cells))
        def val(fragment):return next((v for k,v in item.items() if fragment in k),'')
        rawname=item.get('장소') or item.get('가게','');name=plain(rawname)
        if not name:continue
        cat=item.get('업종',category)
        if cat not in ('맛집','카페','주점'):continue
        address=item.get('주소','');walk=re.search(r'(\d+)\s*분',val('도보'))
        rid_list=re.findall(r'\b(?:S|W)\d{3}\b',cells[0])
        pid=re.search(r'(?:restaurant|cafe)/(\d+)',rawname)
        if not rid_list:
            rid_list=[rid for rid,r in reviews.items() if r['name']==name]
        refs=[reviews[r] for r in rid_list if r in reviews]
        pids={r['place_id'] for r in refs if r['place_id']}
        identity=pid.group(1) if pid else next(iter(pids)) if len(pids)==1 else 'local-'+hashlib.sha256((name+'|'+address).encode()).hexdigest()[:12]
        rows.append(dict(id=identity,name=name,category=cat,address=address,walk_minutes=int(walk.group(1)) if walk else None,place_type=item.get('플레이스 업종',''),review_ids=[r['id'] for r in refs],warnings=[] if refs else ['출처 연결 확인 못 함'],source_file='신희연/research/storelist.md'))
    grouped={}
    for row in rows:
        if row['id'] not in grouped:grouped[row['id']]=row
        else:
            x=grouped[row['id']];x['review_ids']=sorted(set(x['review_ids']+row['review_ids']))
            if x['walk_minutes']!=row['walk_minutes'] and row['walk_minutes'] is not None:
                x['warnings'].append('자료별 도보 시간 차이·보수적으로 긴 값 사용');x['walk_minutes']=max(x['walk_minutes'] or 0,row['walk_minutes'])
            if x['category']!=row['category']:x['warnings'].append('업종 충돌·검토 필요');x['category']='확인 못 함'
    for p in grouped.values():
        tags=defaultdict(set);proof=defaultdict(list);wait=False;ad=[]
        for rid in p['review_ids']:
            r=reviews[rid]
            # Remove the exact venue name so a name alone does not masquerade as a review assertion.
            title=r['title'].replace(p['name'],'')
            for tag in title_tags(title):
                if tag=='wait':wait=True
                else:
                    tags[tag].add(rid)
                    proof[tag].append(dict(review_id=rid,kind='title_keyword',source_file=r['source_file'],text=title))
            for word,tag in [('혼자 이용','solo'),('양·든든함','portion'),('가성비','value'),('데이트·커플','couple')]:
                if word in r['positive'] and word not in r['negative']:
                    tags[tag].add(rid)
                    proof[tag].append(dict(review_id=rid,kind='existing_positive_tag',source_file=r['source_file'],text=word))
            if '대기' in r['negative'] or '웨이팅' in r['negative']:wait=True
            if r['advertising']=='예':ad.append(rid)
        # Structured venue type is a classification fact, not a positive review claim.
        # Link the already-associated source ID for traceability; never add review rows/counts.
        if p['review_ids']:
            for tag in RULES.get('place_type_tags',{}).get(p.get('place_type',''),[]):
                rid=sorted(tags[tag])[0] if tags[tag] else p['review_ids'][0]
                tags[tag].add(rid)
                proof[tag].append(dict(review_id=rid,kind='place_type',source_file='신희연/research/storelist.md',text=p['place_type']))
        # Count observed review signals separately from venue-type facts.
        signal_urls={tag:sorted({reviews[e['review_id']]['url'] for e in entries if e['kind']!='place_type'}) for tag,entries in proof.items()}
        p.update(signal_review_ids=signal_urls,signal_counts={tag:len(urls) for tag,urls in signal_urls.items()})
        p.update(tag_evidence=dict(proof),tags={t:sorted(v) for t,v in tags.items()},wait_warning=wait,evidence_count=len({reviews[r]['url'] for r in p['review_ids']}),advertising_ids=ad,walk_origin='국립아시아문화전당 5·18민주광장',walk_date='2026-11-24~26 (storelist.md)',evidence_status='기존 판정 + 제목 키워드 후보; 본문 의미·현재 영업 검토 필요')
    return list(grouped.values())

def build_dataset(root):
    paths=[root/'신희연/research/storeresearch-record.md',root/'신희연/research/storelist(출처).md']
    refs=parse_sources(paths[1].read_text());places=parse_places(paths[0].read_text(),refs)
    return dict(places=places,reviews=refs,sources=[dict(file=str(p.relative_to(root)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in paths],limitations=['문항·가중치·제목 태그는 제안 (상상).','기존 W 자료는 사람 검수 전 자동 판정이 포함됨.','전시 추천기는 구현하지 않음. 확정된 전시 코스와 관람 후 남은 시간을 입력받는 연결 화면.','전시·가게 간 이동 및 실제 체류·당일 영업시간은 확인 못 함.','최신 주간 표본은 검토 전 추천 점수에 반영하지 않음.'])

def link_sample(sample,data):
    byurl={}
    for r in data['reviews'].values():byurl.setdefault(r['url'],[]).append(r['id'])
    queue=[]
    for row in sample:
        known=byurl.get(row['url'],[])
        queue.append(row|dict(existing_review_ids=known,status='기존 자료 연결·최신성 검토 대기' if known else '본문·지점·도보 검토 대기',eligible_for_recommendation=False,title_candidate_tags=title_tags(row.get('title','')),note='검색어 분류는 실제 업종 아님. 제목 후보를 긍정·본문 판정으로 사용하지 않음.'))
    return queue
