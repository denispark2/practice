import importlib.util,json,re,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('tour_build',HERE/'build_data.py');build=importlib.util.module_from_spec(spec);spec.loader.exec_module(build)

def table(rows):
 return '| 수집 ID | 게시일 | 가게 | 분류 태그 | 추천 반영 | 광고 검토 | 출처 |\n|---|---|---|---|---|---|---|\n'+''.join('| '+' | '.join(r)+' |\n'for r in rows)
def row(id='N1201-001',name='테스트카페',tags='coffee',status='가게 사실만 반영',url='https://blog.naver.com/test/123'):
 return [id,'2026-11-30',name,tags,status,'확인 못 함','[원문]('+url+')']
def venue():
 return dict(id='1',name='테스트카페',category='카페',address='광주 동구 동명로1',walk_minutes=5,place_type='',evidence_count=1,tags={'dessert':['S1'],'family':['S1']},tag_evidence={'dessert':[{'kind':'title_keyword','review_id':'S1'}]},signal_review_ids={'family':['https://blog.naver.com/test/1']},review_ids=['S1'],wait_warning=False,advertising_ids=[])
class CollectionPartsTests(unittest.TestCase):
 def test_fourth_and_fifth_parts_and_future_ids_are_loaded_but_audit_is_not(self):
  text='## 4부. 신규 수집\n'+table([row()])+'## 5부. 다음 수집\n'+table([row(id='OAJ-2027-01-01-001',url='https://blog.naver.com/test/124')])+'## 부록. 제외 기록\n'+table([row(id='AUDIT-1',url='https://blog.naver.com/test/125')])
  self.assertEqual([r['id']for r in build.part3_rows(text)],['N1201-001','OAJ-2027-01-01-001'])
 def test_duplicate_url_alias_and_excluded_rows_do_not_become_new_evidence(self):
  text='## 3부. 자료\n'+table([row(id='B1130-001')])+'## 4부. 자료\n'+table([row(url='https://m.blog.naver.com/PostView.naver?blogId=test&logNo=123'),row(id='N1201-002',status='재수집 제외',url='https://blog.naver.com/test/125')])
  self.assertEqual(len(build.part3_rows(text)),1)
 def test_cumulative_section_rows_appended_later_are_loaded(self):
  text='## 2부. 기존\n'+table([row(id='OLD')])+'## 누적 수집 (분류 근거, 2026-11-26~)\n### 누적 수집 전체\n'+table([row(id='B1130-001'),row(id='N1203-001',url='https://blog.naver.com/test/124')])+'## 부록. 제외 기록\n'+table([row(id='AUDIT-1',url='https://blog.naver.com/test/125')])
  self.assertEqual([r['id']for r in build.part3_rows(text)],['B1130-001','N1203-001'])
 def test_missing_collection_parts_are_valid(self):
  self.assertEqual(build.part3_rows('# 제목\n## 1부. 기존 자료\n'),[])
 def test_different_evidence_reusing_same_id_fails(self):
  text='## 4부. 자료\n'+table([row(),row(tags='dessert',url='https://blog.naver.com/test/124')])
  with self.assertRaises(ValueError):build.part3_rows(text)

class ExportContractTests(unittest.TestCase):
 def test_primary_tags_prioritize_type_then_legacy_then_classification_and_preserve_all_evidence(self):
  p=venue();p['tags']['bakery']=['S2'];p['tag_evidence']['bakery']=[{'kind':'place_type','review_id':'S2'}]
  data={'places':[p],'reviews':{}}
  out=build.build_places(data,[{'id':'NEW1','name':'테스트카페','tags':['coffee','concept']}])[0]
  self.assertEqual(out['primaryTags'],['bakery','dessert']);self.assertEqual(set(out['cls']),{'coffee','concept'});self.assertEqual(out['n'],1);self.assertEqual(out['sig']['family'],['https://blog.naver.com/test/1'])
 def test_classification_only_adds_a_primary_tag_without_review_count(self):
  p=venue();out=build.build_places({'places':[p],'reviews':{}},[{'id':'NEW1','name':'테스트카페','tags':['coffee']}])[0]
  self.assertEqual(set(out['primaryTags']),{'dessert','coffee'});self.assertEqual(out['n'],1);self.assertEqual(out['sig'],{'family':['https://blog.naver.com/test/1']})
 def test_collection_cannot_recount_a_legacy_article_under_a_new_id(self):
  data={"places":[venue()],"reviews":{"S1":{"id":"S1","url":"https://blog.naver.com/test/123"}}}
  for url in ["https://blog.naver.com/test/123","https://m.blog.naver.com/PostView.naver?blogId=test&logNo=123"]:
   with self.subTest(url=url),self.assertRaisesRegex(ValueError,"기존 후기와 중복"):
    build.build_places(data,[{"id":"NEW1","name":"테스트카페","tags":["dessert"],"url":url}])
 def test_unknown_venue_cannot_silently_drop_from_export(self):
  with self.assertRaises(ValueError):build.build_places({'places':[venue()],'reviews':{}},[{'id':'NEW1','name':'없는가게','tags':['coffee']}])

class BuildToProductionRankingTests(unittest.TestCase):
 def test_fourth_part_reaches_generated_data_and_real_apps_script_ranking(self):
  import sys
  original=(build.ROOT/'신희연/research/storelist.md').read_text()
  with tempfile.TemporaryDirectory()as d:
   ledger=Path(d)/'store.md';output=Path(d)/'Data.gs'
   ledger.write_text(original+'\n## 4부. 2026-12-01 수집\n'+table([row(id='T9999-001',name='테넌트커피',tags='coffee',url='https://blog.naver.com/test/999999')]))
   run=subprocess.run([sys.executable,str(HERE/'build_data.py'),'--storelist',str(ledger),'--output',str(output)],capture_output=True,text=True)
   self.assertEqual(run.returncode,0,run.stderr)
   summary=json.loads(run.stdout);existing=len(re.findall(r'^\| [A-Z]\d{4}-\d{3} \|',original.split('## 누적 장소')[0],re.M));self.assertEqual(summary['collection_rows'],existing+1)
   script="""const fs=require('node:fs'),vm=require('node:vm');let c=vm.createContext({});vm.runInContext(fs.readFileSync(process.argv[1],'utf8')+'\\n'+fs.readFileSync(process.argv[2],'utf8'),c);c.PLACES=c.PLACES.filter(p=>p.name==='테넌트커피');console.log(JSON.stringify({place:c.PLACES[0],rank:c.rankPlaces_({cat:'카페',primary:['coffee'],maxWalk:20,wait:'show',companion:'혼자',secondary:'none'})}));"""
   result=subprocess.run(['node','-e',script,str(HERE/'Code.gs'),str(output)],capture_output=True,text=True,check=True)
   value=json.loads(result.stdout);self.assertIn('T9999-001',value['place']['cls']['coffee']);self.assertEqual(value['rank']['results'][0]['name'],'테넌트커피');self.assertIn('T9999-001',value['rank']['results'][0]['why'][0]['sourceIds'])
 def test_failed_venue_link_keeps_previous_generated_file(self):
  import sys
  with tempfile.TemporaryDirectory()as d:
   ledger=Path(d)/'store.md';output=Path(d)/'Data.gs';output.write_text('previous validated data')
   ledger.write_text('## 4부. 자료\n'+table([row(name='연결 확인 못 한 가게')]))
   run=subprocess.run([sys.executable,str(HERE/'build_data.py'),'--storelist',str(ledger),'--output',str(output)],capture_output=True,text=True)
   self.assertNotEqual(run.returncode,0);self.assertEqual(output.read_text(),'previous validated data')
 def test_unknown_sponsorship_is_not_misread_as_confirmed_sponsorship(self):
  values=row();values[5]='협찬 여부 확인 못 함'
  self.assertEqual(len(build.part3_rows('## 4부. 자료\n'+table([values]))),1)
