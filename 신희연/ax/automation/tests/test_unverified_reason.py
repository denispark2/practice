"""지점 확인 부족 세분화 (2026-12-11): 지도 카드 좌표·이름으로 실제 원인을 나눈다. 네트워크 없음."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import collect_daily as c

PLIST = [dict(name='정희 동명점', base='정희', kind='식사', road='동명로20번길', no='20'),
         dict(name='쿠로시로', base='쿠로시로', kind='식사', road='제봉로', no='1')]


def card(name, lat, lon, pid='1'):
    return dict(placeId=pid, name=name, address='광주 동구', lat=lat, lon=lon)


class UnverifiedReasonTests(unittest.TestCase):
    def setUp(self):
        c.MAP_PLACES.clear(); c.CANDIDATES.clear()

    def test_no_map_no_name(self):
        self.assertEqual(c.unverified_reason('오늘 날씨 이야기', 'u', PLIST), 'no_place_info')

    def test_name_without_address_or_map(self):
        self.assertEqual(c.unverified_reason('동명동 쿠로시로 다녀옴', 'u', PLIST), 'name_only')

    def test_far_store_is_outside_area(self):
        c.MAP_PLACES['u'] = [card('부엌간 수완점', 35.19, 126.82)]
        self.assertEqual(c.unverified_reason('수완지구 맛집', 'u', PLIST), 'outside_area')

    def test_same_name_far_branch_is_other_branch(self):
        c.MAP_PLACES['u'] = [card('정희 나주혁신도시점', 35.02, 126.79)]
        self.assertEqual(c.unverified_reason('정희 다녀옴', 'u', PLIST), 'other_branch')

    def test_near_store_outside_pool_becomes_candidate(self):
        c.MAP_PLACES['u'] = [card('도토리술방', 35.1483, 126.9238, '42')]
        self.assertEqual(c.unverified_reason('동명동 술집', 'u', PLIST), 'outside_pool')
        self.assertEqual(c.CANDIDATES['42']['posts'], 1)
        self.assertLess(c.CANDIDATES['42']['m'], c.NEAR_M)

    def test_landmark_card_is_not_a_candidate(self):
        c.MAP_PLACES['u'] = [card('국립아시아문화전당', 35.1468, 126.9210)]
        self.assertEqual(c.unverified_reason('전시 보고 왔어요', 'u', PLIST), 'no_place_info')
        self.assertEqual(c.CANDIDATES, {})


if __name__ == '__main__':
    unittest.main()
