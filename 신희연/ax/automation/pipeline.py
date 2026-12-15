"""One-shot, zero-paid-service ACC review workflow. No credentials are persisted."""
import argparse, csv, hashlib, html, json, os, random, re, sys, time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from zoneinfo import ZoneInfo

BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[2]
KST=ZoneInfo('Asia/Seoul')
POLICY='https://guide.ncloud-docs.com/docs/apihub-overview'
QUERIES=['광주 동명동 맛집','광주 동명동 카페']
MAX_CALLS=20

def write_json(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(path)

def canonical_url(url):
    p=urlsplit(html.unescape(url));host=p.hostname or ''
    if host in ('blog.naver.com','m.blog.naver.com'):
        q=parse_qs(p.query)
        if q.get('blogId') and q.get('logNo'):
            return f'https://blog.naver.com/{q["blogId"][0]}/{q["logNo"][0]}'
        parts=p.path.strip('/').split('/')
        if len(parts)==2 and parts[1]:return f'https://blog.naver.com/{parts[0]}/{parts[1]}'
    return f'https://{host}{p.path}'.rstrip('/')

def check_budget(evidence,now):
    if not isinstance(evidence,dict):raise ValueError('중단: 비용·계정 한도 확인 기록 없음. 검색 호출하지 않음.')
    if evidence.get('free_confirmed') is not True or evidence.get('additional_payment') is not False:
        raise ValueError('중단: 무료 확정 안 됨 또는 추가 결제 가능성. 검색 호출하지 않음.')
    if evidence.get('policy_url')!=POLICY:raise ValueError('중단: 공식 무료 정책 확인 출처 불일치.')
    try:
        checked=datetime.fromisoformat(evidence['checked_at'].replace('Z','+00:00'))
        if checked.tzinfo is None or not 0<=(now-checked).total_seconds()<=1800:raise ValueError()
        for key in ['daily_remaining','monthly_remaining']:
            value=evidence[key]
            if type(value) is not int or value<MAX_CALLS:raise ValueError()
    except (KeyError,TypeError,ValueError):
        raise ValueError('중단: 계정 한도 정보 누락·부족 또는 비용 기록 만료(30분).') from None
    return dict(max_calls=MAX_CALLS,estimated_krw=0,estimated_ncp_credits=0,paid_llm_calls=0,source='ncpsearch.md + 공식 정책 + 계정 확인 기록')

def verify_free_policy(receipt=None,now=None):
    if receipt is not None:
        now=now or datetime.now(KST)
        try:
            checked=datetime.fromisoformat(receipt['checked_at'].replace('Z','+00:00'))
            if receipt['url']!=POLICY or checked.tzinfo is None or not 0<=(now-checked).total_seconds()<=1800:raise ValueError()
            if not re.search(r'한시적으로\s*무료로\s*제공',receipt['statement']):raise ValueError()
        except (KeyError,TypeError,ValueError):
            raise ValueError('중단: 공식 무료 정책 브라우저 확인 기록 누락·만료·불일치.') from None
        return receipt

    # Only this public documentation GET is allowed before search billing checks pass.
    try:
        req=Request(POLICY,headers={'User-Agent':'ACC-review-cost-check/1.0'})
        with urlopen(req,timeout=20) as r:
            if r.geturl()!=POLICY:raise ValueError('요금 안내 리다이렉트')
            content=r.read(3_000_000).decode('utf-8')
        plain=html.unescape(re.sub('<[^>]+>',' ',content))
        if not re.search(r'한시적으로\s*무료로\s*제공',plain):raise ValueError('무료 안내 없음')
        return dict(url=POLICY,sha256=hashlib.sha256(content.encode()).hexdigest(),checked_at=datetime.now(KST).isoformat(),statement='NAVER API HUB 서비스는 한시적으로 무료로 제공')
    except Exception:
        raise ValueError('중단: 최신 공식 무료 정책을 확인 못 함. 검색 호출하지 않음.') from None

def collect(evidence,now,fetch,on_response=None):
    budget=check_budget(evidence,now);rows=[];calls=0;coverage={};started=time.monotonic()
    cutoff=now.astimezone(KST).date()-timedelta(days=7)
    for q in QUERIES:
        complete=False;reason='API 접근 범위 제한';dates=[]
        for start in range(1,1000,100):
            if calls>=budget['max_calls']:break
            check_budget(evidence,now+timedelta(seconds=time.monotonic()-started))
            calls+=1
            if on_response:on_response(dict(calls=calls,rows=rows,query=q,start=start,request_state='attempting'))
            # No automatic retries: each attempt counts against the ceiling.
            data=fetch(q,start)
            if not isinstance(data,dict) or not isinstance(data.get('items'),list):raise ValueError('중단: 검색 응답 형식 오류')
            items=data['items']
            for item in items:
                rows.append({k:item.get(k,'') for k in ['title','link','description','postdate','bloggername'] }|{'query':q})
            valid=[]
            for item in items:
                try:valid.append(datetime.strptime(item.get('postdate',''),'%Y%m%d').date())
                except ValueError:pass
            dates.extend(valid)
            if on_response:on_response(dict(calls=calls,rows=rows,query=q,start=start,request_state='complete'))
            if len(items)<100:
                complete=True;reason='검색 결과 끝';break
            if len(valid)==len(items) and valid and min(valid)<cutoff:
                complete=True;reason='최신순 결과에서 기간 시작 이전 도달';break
        coverage[q]=dict(api_window_covered=complete,reason=reason,oldest=min(dates).isoformat() if dates else None,note='네이버 전체 글의 전수 확보를 뜻하지 않음')
    return dict(calls=calls,rows=rows,coverage=coverage,budget=budget)

def weekly_sample(rows,run_date,seed=42):
    lo=run_date-timedelta(days=7);hi=run_date-timedelta(days=1)
    pool={};invalid=outside=0
    for row in rows:
        try:d=datetime.strptime(row.get('postdate',''),'%Y%m%d').date()
        except ValueError:invalid+=1;continue
        if not lo<=d<=hi:outside+=1;continue
        url=canonical_url(row.get('link',''))
        if not re.match(r'https://blog\.naver\.com/[^/]+/[^/]+$',url):invalid+=1;continue
        clean=dict(row,url=url,title=html.unescape(re.sub('<[^>]+>','',row.get('title',''))),summary=html.unescape(re.sub('<[^>]+>','',row.get('description',''))))
        clean.pop('description',None)
        x=pool.setdefault(url,clean|{'search_groups':[]})
        group='카페' if row.get('query','').endswith('카페') else '맛집'
        if group not in x['search_groups']:x['search_groups'].append(group)
    # Overlapping search results receive one reproducible search stratum. This is not a verified business category.
    rng=random.Random(seed);values=sorted(pool.values(),key=lambda x:x['url']);rng.shuffle(values)
    groups={'맛집':[],'카페':[]}
    # Reserve exclusive results first; overlapping URLs fill the remaining strata.
    # Otherwise early overlap assignment can consume the only feasible URLs of a sparse stratum.
    for x in values:
        if len(x['search_groups'])==1:
            g=x['search_groups'][0];groups[g].append(x|{'sample_group':g})
    for x in values:
        if len(x['search_groups'])>1:
            g=min(x['search_groups'],key=lambda g:(len(groups[g]),g))
            groups[g].append(x|{'sample_group':g})
    selected=[]
    for g in groups:
        rng.shuffle(groups[g]);selected.extend(groups[g][:50])
    for n,x in enumerate(selected,1):x['sample_id']=f'N{n:03d}';x['review_status']='본문·지점 검토 대기'
    return dict(period=[lo.isoformat(),hi.isoformat()],seed=seed,allocation='검색어 층별 50건씩 (상상), 실제 업종 검토 전',pool_counts={g:len(v) for g,v in groups.items()},selected_counts={g:sum(x['sample_group']==g for x in selected) for g in groups},shortfall={g:max(0,50-len(v)) for g,v in groups.items()},invalid_rows=invalid,outside_period_rows=outside,selected=selected,note='확보한 API 검색 결과 안에서 추출. 전체 네이버 블로그의 무작위 표본 아님. 광고·부정 사전 제외 없음. 기존 글도 표본에서 빼지 않고 연결 후 재사용.')

def fetcher(client_id,secret):
    def fetch(q,start):
        url='https://naverapihub.apigw.ntruss.com/search/v1/blog?'+urlencode(dict(query=q,display=100,start=start,sort='date',format='json'))
        req=Request(url,headers={'X-NCP-APIGW-API-KEY-ID':client_id,'X-NCP-APIGW-API-KEY':secret})
        try:
            with urlopen(req,timeout=25) as r:return json.load(r)
        except HTTPError as e:raise ValueError(f'중단: NCP HTTP {e.code}. 자동 재시도·유료 전환 없음.') from None
        except (URLError,TimeoutError,json.JSONDecodeError):raise ValueError('중단: NCP 연결 또는 응답 오류. 자동 재시도 없음.') from None
    return fetch

def build_report(run_dir,sample=None,status=None):
    from sources import build_dataset,link_sample
    from recommend import scenarios,evaluate
    data=build_dataset(ROOT)
    sample=sample or dict(selected=[],period=[],note='이번 실행의 신규 수집 없음')
    queue=link_sample(sample.get('selected',[]),data)
    data.update(dict(sample=sample,queue=queue,run_status=status or {},scenarios=scenarios(),rules=json.loads((BASE/'rules.json').read_text()),evaluation=evaluate(data['places'])))
    for src in [ROOT/'신희연/research/taste-question-tags.md',ROOT/'README.md']:
        data['sources'].append(dict(file=str(src.relative_to(ROOT)),sha256=hashlib.sha256(src.read_bytes()).hexdigest()))
    write_json(run_dir/'review-data.json',data)
    template=(BASE/'review.html').read_text().replace('/*__ENGINE__*/',(BASE/'recommend-browser.js').read_text())
    payload=json.dumps(data,ensure_ascii=False).replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
    (run_dir/'review.html').write_text(template.replace('/*__DATA__*/',payload),encoding='utf-8')
    return dict(places=len(data['places']),review_items=len(queue),report=str(run_dir/'review.html'),evaluation={k:v for k,v in data['evaluation'].items() if k!='cases'})

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['collect','offline','propose']);p.add_argument('--billing');p.add_argument('--policy-evidence');p.add_argument('--feedback');p.add_argument('--sample');p.add_argument('--seed',type=int,default=42);p.add_argument('--run-dir');p.add_argument('--credentials-stdin',action='store_true');a=p.parse_args()
    now=datetime.now(KST);run_dir=Path(a.run_dir) if a.run_dir else BASE/'runs'/now.strftime('%Y%m%d-%H%M%S-%f');run_dir.mkdir(parents=True,exist_ok=True)
    try:
        if a.command=='propose':
            feedback=json.loads(Path(a.feedback).read_text());out=[]
            for row in feedback.get('reviews',[]):
                out.append({'persona':row.get('persona'),'answer':row.get('answer'),'judgment':row.get('judgment'),'comment':row.get('comment'),'status':'사람 검토 필요; 자동 적용 안 함'})
            result=dict(status='변경 검토 제안 (상상)',reviews=out,note='부적합 사유를 원문과 대조한 뒤 문항·태그·규칙 변경을 승인해야 함. 원본 문서는 수정하지 않음.')
            write_json(run_dir/'change-proposal.json',result);print(json.dumps({'proposal':str(run_dir/'change-proposal.json')},ensure_ascii=False));return
        if a.command=='offline':
            sample=json.loads(Path(a.sample).read_text()) if a.sample else None
            print(json.dumps(build_report(run_dir,sample,{'stage':'기존 자료 검증','new_search':False}),ensure_ascii=False));return
        evidence=json.loads(Path(a.billing).read_text()) if a.billing else None
        estimate=check_budget(evidence,now)
        policy=verify_free_policy(json.loads(Path(a.policy_evidence).read_text()) if a.policy_evidence else None,now)
        # A billing record is consumed once to prevent a repeat run silently reusing the allowance.
        stamp=hashlib.sha256(json.dumps(evidence,sort_keys=True).encode()).hexdigest()
        lock=BASE/'runs'/('budget-'+stamp+'.used');lock.parent.mkdir(exist_ok=True)
        if lock.exists():raise ValueError('중단: 이미 사용한 비용 확인 기록. 계정 이용량을 다시 확인해야 함.')
        creds=json.load(sys.stdin) if a.credentials_stdin else {'client_id':os.environ.get('NCP_CLIENT_ID'),'client_secret':os.environ.get('NCP_CLIENT_SECRET')}
        if not creds.get('client_id') or not creds.get('client_secret'):raise ValueError('중단: NCP 인증정보 없음. 채팅·파일에 키를 저장하지 말 것.')
        lock.touch(exist_ok=False)
        status=dict(stage='검색 전 비용 확인 완료',estimate=estimate,account_check=evidence,policy=policy,search_attempts=0)
        write_json(run_dir/'status.json',status)
        print(json.dumps({'preflight':estimate,'run_dir':str(run_dir)},ensure_ascii=False),flush=True)
        def checkpoint(info):
            status['search_attempts']=info['calls'];write_json(run_dir/'search-cache.json',info);write_json(run_dir/'status.json',status)
        result=collect(evidence,now,fetcher(creds['client_id'],creds['client_secret']),checkpoint)
        creds.clear()
        sample=weekly_sample(result['rows'],now.date(),a.seed);sample['coverage']=result['coverage']
        write_json(run_dir/'sample.json',sample)
        with (run_dir/'sample.csv').open('w',encoding='utf-8-sig',newline='') as f:
            fields=['sample_id','sample_group','postdate','title','url','review_status'];w=csv.DictWriter(f,fields);w.writeheader();w.writerows({k:x[k] for k in fields} for x in sample['selected'])
        status.update(stage='검색 완료·신규 본문 검토 대기',search_attempts=result['calls'],estimated_ncp_credits=0,estimated_krw=0,cost_note='최신 공식 한시적 무료 정책 기준. 실청구 확정액 아님; 유료 서비스 호출 없음.')
        write_json(run_dir/'status.json',status)
        print(json.dumps(build_report(run_dir,sample,status),ensure_ascii=False))
    except (ValueError,OSError,KeyError) as e:
        message=str(e) if isinstance(e,ValueError) else '중단: 입력 파일 또는 실행 환경 오류. 검색 상태 기록을 확인하세요.'
        write_json(run_dir/'stopped.json',dict(status='중단',reason=message,checked_at=now.isoformat()))
        print(message,file=sys.stderr);sys.exit(2)
if __name__=='__main__':main()
