/* Pure offline counterpart of recommend.py. Inputs contain evidence only; no network. */
function createRecommender(DATA){
 const cfg=DATA.rules.group_algorithm,places=DATA.places;
 const r6=n=>Math.round(n*1e6)/1e6,cmp=(a,b)=>a<b?-1:a>b?1:0;
 function interests(value){const v=Array.isArray(value)?value:[value??'any'];if(v.some(t=>t!==null&&typeof t!=='string'))throw Error('취향 형식 오류');const ts=[...new Set(v.filter(t=>t!==null&&t!==''&&t!=='any'))];if(ts.length>cfg.max_interests)throw Error('주요 취향은 최대 2개');return ts}
 function signal(p,ts){if(!ts.length)return 0;if(p.signal_review_ids!==undefined)return new Set(ts.flatMap(t=>p.signal_review_ids[t]||[])).size;return Math.min(p.evidence_count||0,ts.reduce((sum,t)=>{if(p.signal_counts?.[t]!==undefined)return sum+p.signal_counts[t];const proof=p.tag_evidence?.[t]||[];return sum+new Set(proof.length?proof.filter(e=>e.kind!=='place_type').map(e=>e.review_id):(p.tags[t]||[])).size},0))}
 function prior(category,ts){const peers=places.filter(p=>p.category===category&&p.evidence_count>0),n=peers.reduce((s,p)=>s+p.evidence_count,0);return n?peers.reduce((s,p)=>s+signal(p,ts),0)/n:0}
 function smooth(k,n,mu){return(Math.min(Math.max(k,0),Math.max(n,0))+cfg.prior_strength*mu)/(Math.max(n,0)+cfg.prior_strength)}
 function compute(a,mode='candidate',resultLimit=3){
  const results=[],excluded=[],category=a.category||'카페',themes=interests(a.primary),secondary=a.secondary||'none',groups=cfg.companion_tags[a.companion]||[],limit=Math.min(20,Math.max(0,Number(a.max_walk??20))),secondaryTags=secondary==='none'||secondary===''||groups.includes(secondary)?[]:[secondary],gp=prior(category,groups),sp=prior(category,secondaryTags);
  for(const p of places){let reason='';if(p.category!==category)reason='업종 불일치';else if(p.walk_minutes===null||p.walk_minutes===undefined)reason='도보 시간 확인 못 함';else if(p.walk_minutes>limit)reason=`도보 ${limit}분 초과`;else if(a.wait==='exclude'&&p.wait_warning)reason='웨이팅 부담 관련 기존 근거 주의';const ts=themes.filter(t=>p.tags[t]?.length);if(!reason&&themes.length&&!ts.length)reason='선택한 주요 취향의 근거 없음';if(reason){excluded.push({id:p.id,name:p.name,reason});continue}
   const td=ts.map(t=>{const strong=(p.tag_evidence?.[t]||[]).some(e=>e.kind==='place_type');return{tag:t,strength:strong?2:1,label:strong?'대표 근거 ●':'보조 근거 ○',bonus:strong?cfg.representative_bonus:cfg.supporting_bonus}}),n=p.evidence_count||0,gk=signal(p,groups),sk=signal(p,secondaryTags),gr=gk?smooth(gk,n,gp):0,sr=sk?smooth(sk,n,sp):0,bd={theme:td.reduce((s,x)=>s+x.bonus,0),companion:r6(cfg.companion_weight*gr),secondary:r6(cfg.secondary_weight*sr)},et=[...new Set([...ts,...groups,...secondaryTags])];
   let score=r6(bd.theme+bd.companion+bd.secondary);if(mode==='legacy')score=(ts.length?DATA.rules.primary_weight:0)+(secondary!=='none'&&p.tags[secondary]?.length?DATA.rules.secondary_weight:0);
   const matchCount=td.reduce((s,t)=>s+t.strength,0)+(gk?1:0);if(themes.length&&matchCount<cfg.minimum_match_count){excluded.push({id:p.id,name:p.name,reason:'일치 수 기준 미달'});continue}
   results.push({...p,score,score_breakdown:bd,theme_details:td,match_count:matchCount,primary_match:!!ts.length,secondary_match:!!sk,companion_match:!!gk,matched_evidence:[...new Set(et.flatMap(t=>p.tags[t]||[]))].sort(),matched_tag_evidence:et.flatMap(t=>(p.tag_evidence?.[t]||[]).map(e=>({...e,tag:t}))),smoothing:{n,companion_count:gk,companion_prior:gp,companion_rate:gr,secondary_count:sk,secondary_prior:sp,secondary_rate:sr,strength:cfg.prior_strength}});
  }
  results.sort((a,b)=>mode==='distance'?a.walk_minutes-b.walk_minutes||cmp(a.id,b.id):mode==='legacy'?b.score-a.score||Math.min(b.evidence_count,3)-Math.min(a.evidence_count,3)||a.walk_minutes-b.walk_minutes||cmp(a.id,b.id):b.score-a.score||a.walk_minutes-b.walk_minutes||cmp(a.id,b.id));
  return{results:resultLimit===null?results:results.slice(0,resultLimit),excluded,matching_candidates:results.length,mode,preference_mode:themes.length?'취향 선택':'취향 미선택'};
 }
 function minutes(v){return typeof v==='number'&&Number.isFinite(v)&&v>=0?v:null}
 function planCourse(answer,context){
  const remaining=minutes(context.remaining_minutes);if(remaining===null)return{status:'확인 못 함',feasible:null,selected_ids:[],missing:['관람 후 남은 시간']};if(remaining===0)return{status:'남은 시간 없음',feasible:false,selected_ids:[],total_minutes:0};
  const foods=compute({...answer,category:'맛집',primary:answer.food??'any'},'candidate',null).results,cafes=compute({...answer,category:'카페',primary:answer.cafe??'any'},'candidate',null).results;if(!foods.length||!cafes.length)return{status:'조건에 맞는 식사·카페 후보 부족',feasible:false,selected_ids:[]};
  const stays=context.stay_minutes||{},between=context.walk_between||{},valid=[],missing=new Set();let unknown=0;
  for(const f of foods)for(const c of cafes){const fs=minutes(stays[f.id]),cs=minutes(stays[c.id]),w=minutes(between[f.id+'|'+c.id]);if(fs===null||cs===null)missing.add('가게별 체류시간');if(w===null)missing.add('식당→카페 도보시간');if([fs,cs,w].includes(null)){unknown++;continue}const total=f.walk_minutes+fs+w+cs;if(total<=remaining)valid.push({selected_ids:[f.id,c.id],names:[f.name,c.name],total_minutes:total,score:r6(f.score+c.score)})}
  if(valid.length){valid.sort((a,b)=>b.score-a.score||a.total_minutes-b.total_minutes||cmp(a.selected_ids.join('|'),b.selected_ids.join('|')));return{...valid[0],status:'입력한 시간 기준 가능',feasible:true,unverified_combinations:unknown,timing_basis:context.timing_basis||'입력값 출처 확인 못 함'}}
  return unknown?{status:'확인 못 함',feasible:null,selected_ids:[],missing:[...missing].sort(),unverified_combinations:unknown}:{status:'입력한 남은 시간 내 조합 없음',feasible:false,selected_ids:[]};
 }
 return{compute,planCourse};
}
if(typeof module!=='undefined')module.exports={createRecommender};
