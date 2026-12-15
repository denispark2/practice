import sys, unittest
from pathlib import Path
from datetime import datetime, date, timezone, timedelta
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
try:
    from pipeline import check_budget, collect, weekly_sample, canonical_url
    from recommend import recommend, title_tags
except ImportError:
    check_budget=collect=weekly_sample=canonical_url=recommend=title_tags=None

NOW=datetime(2026,11,26,16,tzinfo=timezone(timedelta(hours=9)))
def billing(**kw):
    x=dict(checked_at=NOW.isoformat(),free_confirmed=True,policy_url='https://guide.ncloud-docs.com/docs/apihub-overview',daily_remaining=24991,monthly_remaining=774944,additional_payment=False)
    x.update(kw);return x
class WorkflowTests(unittest.TestCase):
    def test_missing_billing_stops_before_network(self):
        self.assertIsNotNone(collect,'비용 게이트 미구현')
        def forbidden(*args): self.fail('비용 확인 전에 네트워크 호출')
        with self.assertRaises(ValueError): collect(None,NOW,forbidden)
    def test_paid_unknown_expired_and_insufficient_block(self):
        self.assertIsNotNone(check_budget,'비용 게이트 미구현')
        for b in [None,billing(free_confirmed=False),billing(additional_payment=True),billing(daily_remaining=19),billing(checked_at='2026-11-25T16:00:00+09:00'),billing(monthly_remaining=None),billing(daily_remaining=True)]:
            with self.subTest(b=b), self.assertRaises(ValueError): check_budget(b,NOW)
        self.assertEqual(check_budget(billing(),NOW)['max_calls'],20)
    def test_upper_bound_and_early_date_stop(self):
        self.assertIsNotNone(collect,'수집 미구현')
        def fetch(q,start): return {'items':[{'postdate':'20261125','link':f'https://blog.naver.com/u/{start}','title':'광주 동명동','description':''}]*100,'total':99999}
        self.assertEqual(collect(billing(),NOW,fetch)['calls'],20)
        def older(q,start): return {'items':[{'postdate':'20261118','link':'https://blog.naver.com/u/1','title':'광주 동명동','description':''}],'total':1}
        self.assertEqual(collect(billing(),NOW,older)['calls'],2)
    def test_weekly_bounds_unique_balanced_and_reproducible(self):
        self.assertIsNotNone(weekly_sample,'표집 미구현')
        rows=[]
        for cat in ['맛집','카페']:
            for n in range(60): rows.append(dict(query=f'광주 동명동 {cat}',link=f'https://blog.naver.com/{cat}/{n}',postdate='20261125',title='광주 동명동',description=''))
        rows += [dict(query='광주 동명동 카페',link='https://m.blog.naver.com/맛집/0',postdate='20261125',title='광주 동명동',description=''),dict(query='광주 동명동 맛집',link='https://blog.naver.com/today/0',postdate='20261126',title='광주 동명동',description=''),dict(query='광주 동명동 맛집',link='https://blog.naver.com/old/0',postdate='20261118',title='광주 동명동',description='')]
        a=weekly_sample(rows,NOW.date(),42);b=weekly_sample(rows,NOW.date(),42)
        self.assertEqual(a,b);self.assertEqual(len(a['selected']),100)
        self.assertEqual(len({x['url'] for x in a['selected']}),100)
        self.assertEqual(a['period'],['2026-11-19','2026-11-25'])
        self.assertEqual(a['selected_counts'],{'맛집':50,'카페':50})
    def test_urls_normalize_only_same_post(self):
        self.assertIsNotNone(canonical_url,'URL 정규화 미구현')
        self.assertEqual(canonical_url('https://m.blog.naver.com/a/123?tracking=x'),canonical_url('https://blog.naver.com/PostView.naver?blogId=a&logNo=123'))
        self.assertNotEqual(canonical_url('https://blog.naver.com/a/123'),canonical_url('https://blog.naver.com/b/123'))
    def test_distance_unknown_outside_and_wrong_category_excluded(self):
        self.assertIsNotNone(recommend,'추천 미구현')
        rows=[dict(id=str(i),name=str(i),category=cat,walk_minutes=walk,tags={'coffee':['S1']},evidence_count=1) for i,(cat,walk) in enumerate([('카페',20),('카페',21),('카페',None),('주점',3)])]
        a=recommend(rows,dict(category='카페',primary='coffee',max_walk=20))
        self.assertEqual([x['id'] for x in a['results']],['0'])
    def test_title_false_positives_and_taste_beats_distance(self):
        self.assertIsNotNone(title_tags,'태그 미구현')
        self.assertNotIn('taco',title_tags('아카이타코 타코야끼'))
        self.assertNotIn('western',title_tags('스테이크솥밥 돈카츠 가츠동'))
        rows=[dict(id='near',name='near',category='카페',walk_minutes=3,tags={'dessert':['S1']},evidence_count=1),dict(id='coffee',name='coffee',category='카페',walk_minutes=12,tags={'coffee':['S2']},evidence_count=1)]
        a=recommend(rows,dict(category='카페',primary='coffee',max_walk=20))
        b=recommend(rows,dict(category='카페',primary='dessert',max_walk=20))
        self.assertEqual(a['results'][0]['id'],'coffee');self.assertEqual(b['results'][0]['id'],'near')
        self.assertEqual(a,recommend(rows,dict(category='카페',primary='coffee',max_walk=20)))
if __name__=='__main__':unittest.main()

class SourceTests(unittest.TestCase):
    def test_sources_keep_review_ids_and_location_identity(self):
        try:
            from sources import parse_sources,parse_places
        except ImportError:
            self.fail('기존 자료 파서 미구현')
        refs=parse_sources('''### S201 · 같은가게\n- 자료 이름: 광주 동명동 핸드드립\n- URL: [원문](https://blog.naver.com/u/1)\n- 업체 연결: 장소 ID `111` · 카페 / 카페,디저트\n- 분석 태그 / 긍정(+1): 혼자 이용\n### S202 · 같은가게\n- 자료 이름: 광주 동명동 디저트\n- URL: https://blog.naver.com/u/2\n- 업체 연결: 장소 ID `222` · 카페 / 카페,디저트\n''')
        places=parse_places('''#### 카페\n| 근거 ID | 가게 | 플레이스 업종 | 주소 | 도보 | 긍정 태그 | 제외 | 광고 |\n|---|---|---|---|---|---|---|---|\n| [S201](x#s201) | 같은가게 | 카페 | A주소 | 20분 / 500m | 혼자 이용 | 없음 | ? |\n| [S202](x#s202) | 같은가게 | 카페 | B주소 | 21분 / 600m | 없음 | 없음 | ? |\n''',refs)
        self.assertEqual(len(places),2)
        self.assertEqual(places[0]['id'],'111')
        self.assertIn('coffee',places[0]['tags'])
        self.assertEqual(places[0]['tags']['solo'],['S201'])
    def test_new_sample_does_not_become_verified_tag(self):
        try:from sources import link_sample
        except ImportError:self.fail('신규 검토 대기열 미구현')
        queue=link_sample([dict(url='https://blog.naver.com/new/1',title='커피가 맛있다',sample_id='N001')],{'reviews':{},'places':[]})
        self.assertEqual(queue[0]['status'],'본문·지점·도보 검토 대기')
        self.assertEqual(queue[0]['eligible_for_recommendation'],False)

class PolicyTests(unittest.TestCase):
    def test_browser_policy_requires_recent_official_free_statement(self):
        from pipeline import verify_free_policy
        receipt=dict(url='https://guide.ncloud-docs.com/docs/apihub-overview',checked_at=NOW.isoformat(),statement='NAVER API HUB 서비스는 한시적으로 무료로 제공되며 유료 전환 시 사전 공지')
        self.assertEqual(verify_free_policy(receipt,NOW)['url'],receipt['url'])
        for change in [dict(statement='종량제 유료'),dict(url='https://example.com'),dict(checked_at='2026-11-25T10:00:00+09:00')]:
            with self.subTest(change=change),self.assertRaises(ValueError):verify_free_policy(receipt|change,NOW)

class TimestampTests(unittest.TestCase):
    def test_browser_utc_z_timestamp_accepted(self):
        self.assertEqual(check_budget(billing(checked_at='2026-11-26T07:00:00.000Z'),NOW)['max_calls'],20)

class FailureAccountingTests(unittest.TestCase):
    def test_failed_request_is_journaled_before_attempt(self):
        journal=[]
        def broken(q,start):raise ValueError('네트워크 실패')
        with self.assertRaises(ValueError):collect(billing(),NOW,broken,journal.append)
        self.assertEqual(journal[-1]['calls'],1)
        self.assertEqual(journal[-1]['request_state'],'attempting')

class OverlapQuotaTests(unittest.TestCase):
    def test_exclusive_cafe_and_shared_posts_fill_both_quotas(self):
        rows=[]
        for i in range(50):
            rows.append(dict(query='광주 동명동 카페',link=f'https://blog.naver.com/cafe/{i}',postdate='20261125',title='광주 동명동 카페',description=''))
            for query in ['광주 동명동 맛집','광주 동명동 카페']:
                rows.append(dict(query=query,link=f'https://blog.naver.com/both/{i}',postdate='20261125',title='광주 동명동',description=''))
        result=weekly_sample(rows,NOW.date(),42)
        self.assertEqual(result['selected_counts'],{'맛집':50,'카페':50})
        self.assertEqual(len({x['url'] for x in result['selected']}),100)

class ClassificationFixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sources import build_dataset
        cls.data=build_dataset(Path(__file__).resolve().parents[4])
        cls.places={p['id']:p for p in cls.data['places']}
    def test_shabuhyang_soup_from_existing_place_type(self):
        p=self.places['37510805']
        self.assertIn('soup',p['tags'])
        self.assertTrue(any(e['kind']=='place_type' and e['text']=='샤브샤브' for e in p['tag_evidence']['soup']))
        self.assertEqual(p['evidence_count'],1)
    def test_bakeries_use_existing_type_without_fabricating_reviews(self):
        for pid in ['13297601','37303229']:
            p=self.places[pid]
            self.assertIn('bakery',p['tags'])
            self.assertTrue(any(e['kind']=='place_type' and e['text']=='베이커리' for e in p['tag_evidence']['bakery']))
            self.assertEqual(p['evidence_count'],1)
    def test_galbi_rice_does_not_imply_grilling(self):
        self.assertNotIn('grill',title_tags('치즈닭갈비솥밥 들기름굴솥밥'))
        self.assertIn('rice',title_tags('치즈닭갈비솥밥 들기름굴솥밥'))
        self.assertIn('grill',title_tags('치즈닭갈비솥밥과 별도로 갈비구이도 먹었어요'))
        self.assertNotIn('grill',self.places['1871419445']['tags'])
        self.assertIn('rice',self.places['1871419445']['tags'])
    def test_menu_name_alone_and_generic_cafe_do_not_get_quality_tags(self):
        from sources import parse_sources,parse_places
        refs=parse_sources('''### S901 · 로스터리카페\n- 자료 이름: 로스터리카페 방문\n- URL: https://blog.naver.com/demo/1\n- 업체 연결: 장소 ID `901` · 카페 / 카페,디저트\n''')
        places=parse_places('''#### 카페\n| 근거 ID | 가게 | 플레이스 업종 | 주소 | 도보 | 긍정 태그 | 제외 | 광고 |\n|---|---|---|---|---|---|---|---|\n| [S901](x#s901) | 로스터리카페 | 카페,디저트 | A주소 | 5분 | 없음 | 없음 | ? |\n''',refs)
        self.assertNotIn('coffee',places[0]['tags'])
        self.assertNotIn('dessert',places[0]['tags'])
    def test_recommend_new_candidates_without_promoting_old_false_positive(self):
        ps=self.data['places']
        soup=recommend(ps,dict(category='맛집',primary='soup',max_walk=5))
        self.assertIn('37510805',[p['id'] for p in soup['results']])
        bread=recommend(ps,dict(category='카페',primary='bakery',max_walk=5))
        self.assertIn('13297601',[p['id'] for p in bread['results']])
        grill=recommend(ps,dict(category='맛집',primary='grill',secondary='solo',max_walk=20))
        self.assertNotIn('1871419445',[p['id'] for p in grill['results']])

class ExistingSupportCountTests(unittest.TestCase):
    def test_place_type_does_not_add_an_unrelated_review_to_existing_tag(self):
        from sources import parse_sources,parse_places
        # Synthetic inputs keep the regression independent of deleted API records.
        refs=parse_sources("""### S901 · 테스트빵집
- 자료 이름: 테스트빵집 휘낭시에 후기
- URL: https://blog.naver.com/fixture_one/1
### S902 · 테스트빵집
- 자료 이름: 테스트빵집 소금빵 후기
- URL: https://blog.naver.com/fixture_two/2
### S903 · 테스트빵집
- 자료 이름: 테스트빵집 방문 후기
- URL: https://blog.naver.com/fixture_three/3
""")
        places=parse_places("""#### 카페
| 근거 ID | 가게 | 플레이스 업종 | 주소 | 도보 |
|---|---|---|---|---|
| S901 S902 S903 | 테스트빵집 | 베이커리 | 테스트 주소 | 5분 |
""",refs)
        p=places[0]
        self.assertEqual(p['tags']['bakery'],['S901','S902'])
        self.assertEqual(p['evidence_count'],3)
        self.assertEqual(p['signal_counts']['bakery'],2)
        metadata=[e for e in p['tag_evidence']['bakery'] if e['kind']=='place_type']
        self.assertEqual(len(metadata),1)
        self.assertIn(metadata[0]['review_id'],['S901','S902'])
