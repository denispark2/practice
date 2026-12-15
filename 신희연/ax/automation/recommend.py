"""Deterministic, evidence-linked candidate algorithm; weights are proposals."""
import json,random,re
from pathlib import Path
RULES=json.loads(Path(__file__).with_name('rules.json').read_text())

def title_tags(title):
    text=re.sub(r'MZ\s*라면|아카이타코|타코야[끼키]','',title,flags=re.I)
    tags=[]
    for tag,pattern in RULES['title_patterns'].items():
        candidate=re.sub(RULES.get('grill_ignore_pattern',r'(?!)'),'',text) if tag=='grill' else text
        if re.search(pattern,candidate,re.I):tags.append(tag)
    return tags

def selected_interests(value):
    values=value if isinstance(value,list) else [value]
    if any(v is not None and not isinstance(v,str) for v in values):raise ValueError('취향은 문자열 또는 문자열 목록이어야 합니다.')
    values=list(dict.fromkeys(v for v in values if v not in (None,'','any')))
    if len(values)>RULES['group_algorithm']['max_interests']:raise ValueError('주요 취향은 최대 2개까지 선택할 수 있습니다.')
    return values

def smoothed_rate(count,n,prior,strength=None):
    strength=RULES['group_algorithm']['prior_strength'] if strength is None else strength
    return (min(max(count,0),max(n,0))+strength*prior)/(max(n,0)+strength)

def signal_count(p,tags):
    if not tags:return 0
    urls=p.get('signal_review_ids')
    if urls is not None:
        return len({url for t in tags for url in urls.get(t,[])})
    # Compatibility for fixtures/older records; metadata-only proof never counts as a review signal.
    counts=[]
    for t in tags:
        if t in p.get('signal_counts',{}):counts.append(p['signal_counts'][t])
        else:
            proof=p.get('tag_evidence',{}).get(t,[])
            ids={e['review_id'] for e in proof if e['kind']!='place_type'} if proof else set(p.get('tags',{}).get(t,[]))
            counts.append(len(ids))
    return min(p.get('evidence_count',0),sum(counts))

def category_prior(places,category,tags):
    peers=[p for p in places if p['category']==category and p.get('evidence_count',0)>0]
    n=sum(p['evidence_count'] for p in peers)
    return sum(signal_count(p,tags) for p in peers)/n if n else 0

def recommend(places,answer,mode='candidate',result_limit=3):
    cfg=RULES['group_algorithm'];results=[];excluded=[]
    category=answer.get('category','카페');themes=selected_interests(answer.get('primary','any'));secondary=answer.get('secondary','none')
    group_tags=cfg['companion_tags'].get(answer.get('companion'),[])
    walk_limit=min(20,max(0,int(answer.get('max_walk',20))))
    group_prior=category_prior(places,category,group_tags)
    secondary_tags=[] if secondary in ('none','') or secondary in group_tags else [secondary]
    secondary_prior=category_prior(places,category,secondary_tags)
    for p in places:
        reason=None
        if p['category']!=category:reason='업종 불일치'
        elif p.get('walk_minutes') is None:reason='도보 시간 확인 못 함'
        elif p['walk_minutes']>walk_limit:reason=f'도보 {walk_limit}분 초과'
        elif answer.get('wait')=='exclude' and p.get('wait_warning'):reason='웨이팅 부담 관련 기존 근거 주의'
        tags=p.get('tags',{});matched_themes=[t for t in themes if tags.get(t)]
        if not reason and themes and not matched_themes:reason='선택한 주요 취향의 근거 없음'
        if reason:excluded.append(dict(id=p['id'],name=p['name'],reason=reason));continue
        theme_details=[]
        for t in matched_themes:
            representative=any(e['kind']=='place_type' for e in p.get('tag_evidence',{}).get(t,[]))
            strength=2 if representative else 1
            theme_details.append(dict(tag=t,strength=strength,label='대표 근거 ●' if representative else '보조 근거 ○',bonus=cfg['representative_bonus'] if representative else cfg['supporting_bonus']))
        n=p.get('evidence_count',0);gk=signal_count(p,group_tags);sk=signal_count(p,secondary_tags)
        group_rate=smoothed_rate(gk,n,group_prior) if gk else 0
        secondary_rate=smoothed_rate(sk,n,secondary_prior) if sk else 0
        breakdown=dict(theme=sum(t['bonus'] for t in theme_details),companion=round(cfg['companion_weight']*group_rate,6),secondary=round(cfg['secondary_weight']*secondary_rate,6))
        score=round(sum(breakdown.values()),6)
        if mode=='legacy':score=(RULES['primary_weight'] if matched_themes else 0)+(RULES['secondary_weight'] if secondary not in ('none','') and tags.get(secondary) else 0)
        match_count=sum(t['strength'] for t in theme_details)+(1 if gk else 0)
        if themes and match_count<cfg['minimum_match_count']:
            excluded.append(dict(id=p['id'],name=p['name'],reason='일치 수 기준 미달'));continue
        evidence_tags=list(dict.fromkeys(matched_themes+group_tags+secondary_tags))
        matched_ids=sorted({rid for t in evidence_tags for rid in tags.get(t,[])})
        details=[dict(e,tag=t) for t in evidence_tags for e in p.get('tag_evidence',{}).get(t,[])]
        results.append(p|dict(score=score,score_breakdown=breakdown,theme_details=theme_details,match_count=match_count,primary_match=bool(matched_themes),secondary_match=bool(sk),companion_match=bool(gk),matched_evidence=matched_ids,matched_tag_evidence=details,smoothing=dict(n=n,companion_count=gk,companion_prior=group_prior,companion_rate=group_rate,secondary_count=sk,secondary_prior=secondary_prior,secondary_rate=secondary_rate,strength=cfg['prior_strength']),reason='주요 취향 근거 + 명시적 동행·보조 근거' if themes else '취향 미선택 · 거리와 명시적 동행 근거',confidence='기존 자료의 분류·언급 근거; 실제 만족도는 확인 못 함',itinerary_feasible=None))
    if mode=='distance':results.sort(key=lambda p:(p['walk_minutes'],p['id']))
    elif mode=='legacy':results.sort(key=lambda p:(-p['score'],-min(p.get('evidence_count',0),3),p['walk_minutes'],p['id']))
    else:results.sort(key=lambda p:(-p['score'],p['walk_minutes'],p['id']))
    return dict(results=results if result_limit is None else results[:result_limit],excluded=excluded,matching_candidates=len(results),mode=mode,preference_mode='취향 선택' if themes else '취향 미선택',note='시뮬레이션 구조를 적용한 제안 (상상). 점수는 만족 확률이 아니며 시간·영업 가능은 별도 검증.')

def plan_course(places,answer,context):
    """Optimize only combinations whose stay/transfer values were explicitly supplied."""
    import math
    def minutes(v):
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0:return None
        return v
    remaining=minutes(context.get('remaining_minutes'))
    if remaining is None:return dict(status='확인 못 함',feasible=None,selected_ids=[],missing=['관람 후 남은 시간'])
    if remaining==0:return dict(status='남은 시간 없음',feasible=False,selected_ids=[],total_minutes=0)
    common={k:v for k,v in answer.items() if k not in ('food','cafe','category','primary')}
    foods=recommend(places,common|{'category':'맛집','primary':answer.get('food','any')},result_limit=None)['results']
    cafes=recommend(places,common|{'category':'카페','primary':answer.get('cafe','any')},result_limit=None)['results']
    if not foods or not cafes:return dict(status='조건에 맞는 식사·카페 후보 부족',feasible=False,selected_ids=[])
    stays=context.get('stay_minutes') or {};between=context.get('walk_between') or {};feasible=[];unknown=0;missing=set()
    for food in foods:
        for cafe in cafes:
            fs=minutes(stays.get(food['id']));cs=minutes(stays.get(cafe['id']));walk=minutes(between.get(food['id']+'|'+cafe['id']))
            if fs is None or cs is None:missing.add('가게별 체류시간')
            if walk is None:missing.add('식당→카페 도보시간')
            if None in (fs,cs,walk):unknown+=1;continue
            total=food['walk_minutes']+fs+walk+cs
            if total<=remaining:feasible.append(dict(selected_ids=[food['id'],cafe['id']],names=[food['name'],cafe['name']],total_minutes=total,score=round(food['score']+cafe['score'],6)))
    if feasible:
        feasible.sort(key=lambda x:(-x['score'],x['total_minutes'],x['selected_ids']))
        return feasible[0]|dict(status='입력한 시간 기준 가능',feasible=True,unverified_combinations=unknown,timing_basis=context.get('timing_basis','입력값 출처 확인 못 함'),note='시간 자료가 확보된 조합 중 선정. 현장 대기·마감 및 다음 목적지 이동은 별도 확인 필요.')
    if unknown:return dict(status='확인 못 함',feasible=None,selected_ids=[],missing=sorted(missing),unverified_combinations=unknown)
    return dict(status='입력한 남은 시간 내 조합 없음',feasible=False,selected_ids=[])

def scenarios(seed=42,count=16):
    result=[]
    for primary in ['coffee','dessert','bakery','concept','soup','noodle','rice','western','taco','grill']:
        result.append(dict(id=f'fixed-{primary}',label=f'고정·{primary} (상상)',category='카페' if primary in ['coffee','dessert','bakery','concept'] else '맛집',primary=primary,secondary='none',max_walk=20,wait='show',companion='혼자',remaining=60))
    result.append(dict(id='fixed-empty',label='고정·도보 여유 없음 (상상)',category='카페',primary='coffee',secondary='none',max_walk=0,wait='show',companion='혼자',remaining=5))
    rng=random.Random(seed)
    for i in range(count):
        category=rng.choice(['맛집','카페'])
        choices=['coffee','dessert','bakery','concept','any'] if category=='카페' else ['soup','noodle','rice','western','taco','grill','any']
        result.append(dict(id=f'random-{seed}-{i}',label=f'가상 방문객 {i+1} (상상)',category=category,primary=rng.choice(choices),secondary=rng.choice(['solo','value','portion','none']),max_walk=rng.choice([10,15,20]),wait=rng.choice(['show','exclude']),companion=rng.choice(['혼자','친구','연인','가족']),remaining=rng.choice([30,60,90])))
    return result

def evaluate(places):
    cases=[]
    for case in scenarios():
        a=recommend(places,case);b=recommend(places,case,'distance')
        cases.append(dict(persona=case,candidate=[p['id'] for p in a['results']],distance=[p['id'] for p in b['results']],no_candidates=not bool(a['results']),constraint_violations=sum(p['walk_minutes']>min(20,case['max_walk']) or p['category']!=case['category'] for p in a['results'])))
    return dict(cases=cases,case_count=len(cases),constraint_violations=sum(x['constraint_violations'] for x in cases),human_satisfaction='확인 못 함',note='고정/가상 테스트 통과는 실제 이용자 만족 입증 아님. 숫자 출처: review-data.json evaluation.')
