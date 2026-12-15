import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import recommend as engine

def place(id,category='카페',tags=None,n=1,walk=5,proof=None,counts=None):
 return dict(id=id,name=id,category=category,tags=tags or {},evidence_count=n,walk_minutes=walk,tag_evidence=proof or {},signal_counts=counts or {})

class GroupAlgorithmTests(unittest.TestCase):
 def test_smaller_samples_shrink_toward_prior(self):
  self.assertTrue(hasattr(engine,'smoothed_rate'),'소표본 보정 미구현')
  self.assertAlmostEqual(engine.smoothed_rate(1,1,0.2),(1+30*.2)/31)
  self.assertLess(engine.smoothed_rate(1,1,.2),engine.smoothed_rate(20,20,.2))
 def test_explicit_companion_changes_ranking_without_gender_inference(self):
  ps=[place('solo',tags={'coffee':['R1'],'solo':['R1']},counts={'solo':1}),place('couple',tags={'coffee':['R2'],'couple':['R2']},counts={'couple':1})]
  common=dict(category='카페',primary='coffee',max_walk=20,secondary='none')
  a=engine.recommend(ps,common|{'companion':'혼자','gender':'여'})
  b=engine.recommend(ps,common|{'companion':'연인','gender':'남'})
  self.assertEqual(a['results'][0]['id'],'solo');self.assertEqual(b['results'][0]['id'],'couple')
  self.assertEqual(a,engine.recommend(ps,common|{'companion':'혼자','gender':'남'}))
 def test_family_not_inferred_from_venue_genre_or_couple(self):
  ps=[place('grill',category='맛집',tags={'grill':['R1'],'couple':['R1']},counts={'couple':1})]
  out=engine.recommend(ps,dict(category='맛집',primary='grill',companion='가족'))['results'][0]
  self.assertIn('score_breakdown',out,'점수 근거 미구현')
  self.assertEqual(out['score_breakdown']['companion'],0)
 def test_metadata_is_representative_and_title_only_is_supporting(self):
  ps=[place('title',tags={'bakery':['R1']},proof={'bakery':[{'review_id':'R1','kind':'title_keyword'}]}),place('type',tags={'bakery':['R2']},proof={'bakery':[{'review_id':'R2','kind':'place_type'}]})]
  r=engine.recommend(ps,dict(category='카페',primary='bakery'))
  self.assertEqual(r['results'][0]['id'],'type')
  self.assertEqual(r['results'][0]['score_breakdown']['theme'],50)
  self.assertEqual(r['results'][1]['score_breakdown']['theme'],20)
 def test_multiple_interests_deduplicate_and_limit(self):
  p=place('both',tags={'coffee':['R1'],'dessert':['R1']})
  out=engine.recommend([p],dict(category='카페',primary=['coffee','dessert']))
  self.assertEqual(out['results'][0]['match_count'],2)
  duplicate=engine.recommend([p],dict(category='카페',primary=['coffee','coffee']))
  self.assertLess(duplicate['results'][0]['score'],out['results'][0]['score'])
  with self.assertRaises(ValueError):engine.recommend([p],dict(category='카페',primary=['coffee','dessert','bakery']))
 def test_no_preference_is_explicit_mode_not_inferred_taste(self):
  r=engine.recommend([place('x')],dict(category='카페',primary=[],companion='혼자'))
  self.assertEqual(r['preference_mode'],'취향 미선택')
  self.assertEqual(r['results'][0]['score_breakdown']['theme'],0)
 def test_solo_evidence_is_not_double_counted(self):
  p=place('x',tags={'coffee':['R1'],'solo':['R1']},counts={'solo':1})
  a=engine.recommend([p],dict(category='카페',primary='coffee',companion='혼자',secondary='solo'))['results'][0]
  self.assertEqual(a['score_breakdown']['secondary'],0)
 def test_small_single_review_does_not_win_by_raw_rate(self):
  ps=[place('single',tags={'coffee':['R1'],'solo':['R1']},counts={'solo':1}),place('many',tags={'coffee':['R2'],'solo':['R2']},n=20,counts={'solo':10}),place('background',n=100)]
  r=engine.recommend(ps,dict(category='카페',primary='coffee',companion='혼자'))
  self.assertEqual(r['results'][0]['id'],'many')
 def test_unknown_transfer_never_replaced_by_acc_radial_times(self):
  self.assertTrue(hasattr(engine,'plan_course'),'코스 조합 검증 미구현')
  ps=[place('f',category='맛집',tags={'noodle':['R1']}),place('c',tags={'coffee':['R2']})]
  a=dict(food='noodle',cafe='coffee',max_walk=20)
  r=engine.plan_course(ps,a,{'remaining_minutes':60,'stay_minutes':{'f':20,'c':15}})
  self.assertEqual(r['status'],'확인 못 함');self.assertIsNone(r['feasible'])
 def test_joint_course_selects_only_within_supplied_budget(self):
  self.assertTrue(hasattr(engine,'plan_course'),'코스 조합 검증 미구현')
  ps=[place('slow',category='맛집',tags={'noodle':['R1'],'solo':['R1']},counts={'solo':1}),place('quick',category='맛집',tags={'noodle':['R2']}),place('c',tags={'coffee':['R3']})]
  answer=dict(food='noodle',cafe='coffee',companion='혼자',max_walk=20)
  context={'remaining_minutes':45,'stay_minutes':{'slow':60,'quick':20,'c':15},'walk_between':{'slow|c':5,'quick|c':5},'timing_basis':'검증용 가정 (상상)'}
  r=engine.plan_course(ps,answer,context)
  self.assertTrue(r['feasible']);self.assertEqual(r['selected_ids'],['quick','c']);self.assertEqual(r['total_minutes'],45)
  self.assertFalse(engine.plan_course(ps,answer,context|{'remaining_minutes':0})['feasible'])

class BrowserEngineParityTests(unittest.TestCase):
 def test_browser_engine_matches_python_groups_and_scores(self):
  import subprocess,json
  from sources import build_dataset
  base=Path(__file__).resolve().parents[1]
  self.assertTrue((base/'recommend-browser.js').is_file(),'공유 브라우저 엔진 미구현')
  data=build_dataset(Path(__file__).resolve().parents[4]);data['rules']=engine.RULES
  cases=[]
  for cat,ts in [('카페',['coffee','dessert','bakery','concept','any',['coffee','dessert']]),('맛집',['soup','noodle','rice','western','taco','grill','any',['noodle','rice']])]:
   for theme in ts:
    for group in ['혼자','연인','친구','가족','아이 동반','커플·친구']:
     for wait in ['show','exclude']:
      cases.append(dict(category=cat,primary=theme,companion=group,wait=wait,max_walk=20,secondary='solo'))
  payload=json.dumps({'data':data,'cases':cases},ensure_ascii=False)
  script="const {createRecommender}=require(process.argv[1]);let s='';process.stdin.setEncoding('utf8');process.stdin.on('data',b=>s+=b);process.stdin.on('end',()=>{const x=JSON.parse(s),e=createRecommender(x.data);process.stdout.write(JSON.stringify(x.cases.map(a=>e.compute(a).results.map(p=>({id:p.id,score:p.score})))))});"
  output=json.loads(subprocess.check_output(['node','-e',script,str(base/'recommend-browser.js')],input=payload,text=True))
  for case,js in zip(cases,output):
   py=engine.recommend(data['places'],case)['results']
   with self.subTest(case=case):
    self.assertEqual([x['id'] for x in js],[p['id'] for p in py])
    for j,p in zip(js,py):self.assertAlmostEqual(j['score'],p['score'],places=5)
