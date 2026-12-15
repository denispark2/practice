import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from collection_filter import screen_article, source_blocked
P={'id':'one','name':'봄바주니오피자','address':'광주 동구 동명로 10','category':'맛집','place_type':'피자'}
class CollectionFilterTests(unittest.TestCase):
 def test_real_menu_with_exact_business_address_is_eligible(self):
  r=screen_article('봄바주니오피자 광주 동구 동명로 10. 대표메뉴 모르타델라 피자 25000원.',[P]);self.assertTrue(r['accepted']);self.assertEqual(r['tags'],{'western':['피자']})
 def test_address_without_business_identity_is_not_enough(self):
  self.assertEqual(screen_article('광주 동구 동명로 10. 새 가게 대표메뉴 피자 25000원.',[P])['code'],'branch_unverified')
 def test_same_venue_as_upstairs_landmark_does_not_match(self):
  self.assertEqual(screen_article('봄바주니오피자 2층에 위치한 새 가게입니다. 광주 동구 동명로 10. 메뉴 국밥 9000원.',[P])['code'],'landmark_not_target')
 def test_sponsored_claim_is_excluded_even_if_self_paid_claim_exists(self):
  self.assertEqual(screen_article('봄바주니오피자 광주 동구 동명로 10. 메뉴 피자 25000원. 내돈내산이라고 했지만 식사를 제공받았습니다.',[P])['code'],'sponsored')
 def test_two_business_addresses_need_separate_review(self):
  p2=dict(P,id='two',name='다른피자',address='광주 동구 제봉로 20')
  self.assertEqual(screen_article('봄바주니오피자 동명로 10, 다른피자 제봉로 20. 각각 메뉴 피자.',[P,p2])['code'],'multiple_places')
 def test_porridge_metaphor_does_not_become_cafe_dessert(self):
  cafe=dict(P,name='테스트카페',category='카페')
  self.assertEqual(screen_article('테스트카페 광주 동구 동명로 10. 한국인의 디저트 야채죽으로 마무리했습니다.',[cafe])['code'],'menu_context_missing')
 def test_sotbap_does_not_become_grilled_meat_shop(self):
  rice=dict(P,name='송경솥밥',place_type='한식')
  r=screen_article('송경솥밥 광주 동구 동명로 10. 대표메뉴 갈비솥밥 18000원.',[rice]);self.assertTrue(r['accepted']);self.assertNotIn('grill',r['tags'])
 def test_broad_keyword_without_menu_context_is_not_proof(self):
  self.assertEqual(screen_article('봄바주니오피자 동명로 10. 다음에는 짬뽕을 먹으러 다른 가게로 가고 싶어요.',[P])['code'],'menu_context_missing')

class ExclusionScopeTests(unittest.TestCase):
 def test_mobile_and_postview_aliases_do_not_reenter_after_exclusion(self):
  exclusions=[{'source_url':'https://blog.naver.com/example/123','active':True}]
  self.assertTrue(source_blocked('https://m.blog.naver.com/PostView.naver?blogId=example&logNo=123',exclusions))
 def test_exclusion_is_article_specific_not_author_wide(self):
  exclusions=[{'source_url':'https://blog.naver.com/example/123','active':True}]
  self.assertFalse(source_blocked('https://blog.naver.com/example/124',exclusions))

class AdditionalFalsePositiveTests(unittest.TestCase):
 def test_ad_hashtag_excludes_a_post(self):
  self.assertEqual(screen_article('봄바주니오피자 동명로 10. 메뉴 피자25000원. #광고 #동명동맛집',[P])['code'],'sponsored')
 def test_business_in_recommended_link_footer_is_not_article_target(self):
  text='새로 생긴 국밥집 방문 후기입니다. '*100+'봄바주니오피자 동명로 10. 대표메뉴 피자25000원.'
  self.assertEqual(screen_article(text,[P])['code'],'landmark_not_target')
 def test_chocolate_latte_alone_does_not_prove_coffee_preference(self):
  cafe=dict(P,name='테스트카페',category='카페')
  self.assertEqual(screen_article('테스트카페 동명로 10. 메뉴 쇼콜라라떼6000원.',[cafe])['code'],'menu_context_missing')

class SubjectConfirmationTests(unittest.TestCase):
 def test_original_title_and_exact_address_can_confirm_target_after_long_intro(self):
  body='광주에서 점심을 고르던 이야기입니다. '*100+'봄바주니오피자 동명로 10. 대표메뉴 피자25000원.'
  self.assertTrue(screen_article(body,[P],article_title='광주 봄바주니오피자 방문기')['accepted'])
 def test_title_alone_cannot_replace_branch_address(self):
  self.assertEqual(screen_article('봄바주니오피자 대표메뉴 피자25000원.',[P],article_title='봄바주니오피자')['code'],'branch_unverified')
