"""궁금증 훅 12편(codex/campaign_hook10.py, 2026-12-04 소유자 결정) 회귀 테스트.

  · 12편 모두 표지 → 본문 4 → 결론 → 플랫폼별 마지막 장, 나레이션 6줄
  · 새 디자인(B안): 표지 사진은 글자 없는 사진이고 제목은 렌더러가 얹는다. 모든 본문·결론 위에 제목 띠
  · 유튜브 마지막 장 = 표지 + '좋아요 + 구독'(2026-10-06 A안 유지)
  · 발행 순서: 12/4 부터 맨 앞, 번호 순서대로
  · 계산값 검산(화면 숫자와 근거가 어긋나지 않게)
  · 확정 전 제도는 '정부안'을 밝힌다
"""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

from codex import campaign_hook10 as C   # noqa: E402
from src import campaign                 # noqa: E402


def design():
    spec = importlib.util.spec_from_file_location('d27', ROOT / 'tools/campaign27_design.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Hook10PackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = C.package()['items']

    def test_twelve_complete_episodes(self):
        self.assertEqual(len(self.items), 42)   # 12/4 12편 + 12/10 30편(h13~h42)
        self.assertEqual([e['order'] for e in self.items], list(range(1, 43)))
        self.assertEqual(len({e['id'] for e in self.items}), 42)
        for e in self.items:
            with self.subTest(e=e['id']):
                self.assertEqual(e['design'], 'hook-v1')
                self.assertEqual(len(e['cards']), 4)
                self.assertEqual(len(e['narration']), 6)
                self.assertTrue(e['hook'].strip())
                self.assertEqual(e['yt_title'], e['hook'].replace('\n', ' '))
                self.assertLessEqual(len(e['ig_tags']), 5)
                self.assertLessEqual(len(e['threads_text']), 500)
                self.assertIn('#Shorts', e['youtube_description'])
                lines = e['hook'].split('\n')
                self.assertTrue(0 <= e['highlight'] < len(lines))

    def test_narration_does_not_read_the_title(self):
        # 첫 문장은 화면 제목을 그대로 읽지 않는다(훅 규칙)
        for e in self.items:
            with self.subTest(e=e['id']):
                self.assertNotEqual(e['narration'][0].replace(' ', ''), e['hook'].replace('\n', '').replace(' ', ''))

    def test_unconfirmed_policies_say_government_plan(self):
        for e in self.items:
            if e['id'] == 'h08-jobless-2027':
                with self.subTest(e=e['id']):
                    self.assertIn('정부', e['note'] + e['assumptions'])
                    self.assertTrue(any('정부안' in s or '확정 전' in s for s in e['screen'] + [e['note']]))
            # 2026-12-09 혼인지원금 예산이 국회를 통과해 '정부안' 대신 '국회 통과 · 시행 공고 확인'으로 바뀌었다.
            if e['id'] == 'h09-marriage-2027':
                with self.subTest(e=e['id']):
                    self.assertIn('정부', e['note'] + e['assumptions'] + ' '.join(e['narration']))
                    self.assertTrue(any('국회' in s and ('통과' in s or '의결' in s) for s in e['screen'] + [e['note']]))
                    self.assertIn('시행 공고', e['note'])

    def test_calculations(self):
        # 고향사랑 20만원: 10만 전액 + 10만×44% + 답례품 30%
        self.assertEqual(100_000 + 100_000 * 44 // 100 + 200_000 * 30 // 100, 204_000)
        # 스벅 17잔 × 4,700
        self.assertEqual(4_700 * 17, 79_900)
        # 로또 20억
        tax = 300_000_000 * 22 // 100 + 1_700_000_000 * 33 // 100
        self.assertEqual(tax, 627_000_000)
        self.assertEqual(2_000_000_000 - tax, 1_373_000_000)
        # 적금 월 100만 × 12, 연 5% 단리
        interest = 1_000_000 * 5 * sum(range(1, 13)) // (100 * 12)
        self.assertEqual(interest, 325_000)
        self.assertEqual(round(interest * (1 - 0.154)), 274_950)
        # 리볼빙 90만원 연 17.4%
        self.assertEqual(round(900_000 * 0.174 / 12), 13_050)
        # 실업급여 하한(2027 정부안)
        self.assertEqual(round(10_700 * 0.8 * 8), 68_480)
        self.assertEqual(round(68_480 * 30 * 6 / 7 / 10_000), 176)
        self.assertEqual(round(round(10_320 * 0.8 * 8) * 30 / 10_000), 198)
        # 최저임금
        self.assertEqual(10_700 * 209, 2_236_300)
        self.assertEqual(10_320 * 209, 2_156_880)
        self.assertEqual(2_236_300 - 2_156_880, 79_420)
        self.assertEqual(380 * 8, 3_040)
        # 전기장판 2인용 180W × 8h × 30일, 누진 2구간 228.6원 + 부가세
        kwh = 180 * 8 * 30 / 1000
        self.assertEqual(kwh, 43.2)
        self.assertEqual(round(kwh * 228.6 * 1.1), 10_863)
        self.assertEqual(round(kwh * 134 * 1.1), 6_368)
        self.assertLess(5_150 * 2, round(kwh * 228.6 * 1.1))       # 2도로는 2구간 본전 미달
        self.assertGreater(5_150 * 3, round(kwh * 228.6 * 1.1))    # 3도면 남는다
        self.assertGreater(5_150 * 2, round(kwh * 134 * 1.1))      # 1구간은 2도면 남는다
        # 계량기 15mm 관리 소홀
        self.assertEqual(27_000 + 14_000, 41_000)

    def test_calculations_1210(self):
        # 스키 시즌권 56만 ÷ 주말 9만9천
        self.assertAlmostEqual(560_000 / 99_000, 5.66, places=2)
        # 연금저축·IRP 900만 × 16.5% / 13.2%
        self.assertEqual(round(9_000_000 * 0.165), 1_485_000)
        self.assertEqual(round(9_000_000 * 0.132), 1_188_000)
        # 전기히터: 250kWh vs 490kWh (기타계절 누진, 기후환경 9 + 연료비 5, 부가세)
        def bill(k):
            base = 910 if k <= 200 else 1_600 if k <= 400 else 7_300
            e = min(k, 200) * 120 + max(0, min(k, 400) - 200) * 214.6 + max(0, k - 400) * 307.3
            return round((base + e + k * 14) * 1.1)
        self.assertEqual(bill(250), 43_813)
        self.assertEqual(bill(490), 119_611)
        # 콘서트 143,000 ÷ 120분, 140분
        self.assertEqual(round(143_000 / 120), 1_192)
        self.assertEqual(round(143_000 / 140), 1_021)
        # 카드 문턱: 4천만 × 25%, 500만 × 15%
        self.assertEqual(40_000_000 // 4, 10_000_000)
        self.assertEqual(5_000_000 * 15 // 100, 750_000)
        # 넷플릭스 3,500 × 12
        self.assertEqual((17_000 - 13_500) * 12, 42_000)
        # 연차 300만 ÷ 209 × 8 × 5일
        self.assertEqual(round(3_000_000 / 209 * 8 * 5), 574_163)
        # 폰 할부 150만 24개월 연 5.9% 원리금 균등
        r = 0.059 / 12
        m = 1_500_000 * r / (1 - (1 + r) ** -24)
        self.assertEqual(round(m), 66_413)
        self.assertEqual(round(m * 24 - 1_500_000), 93_920)
        # 케이크 60만 ÷ 1만8천, 뷔페 23만5천 × 4
        self.assertEqual(600_000 // 18_000, 33)
        self.assertEqual(235_000 * 4, 940_000)
        # 연금복권 700만 × 78%, × 240
        self.assertEqual(7_000_000 * 78 // 100, 5_460_000)
        self.assertEqual(5_460_000 * 240, 1_310_400_000)
        self.assertEqual(round(5_460_000 / 1.02 ** 20 / 10_000), 367)
        # 송년회 N빵
        self.assertEqual(200_000 // 4 - 120_000 // 4, 20_000)
        self.assertEqual(round(120_000 / 4 + 80_000 / 3), 56_667)
        # 택시 10km 거리요금
        fare = 4_800 + (10_000 - 1_600) // 131 * 100
        self.assertEqual(fare, 11_200)
        self.assertEqual(round(fare * 1.4) - round(fare * 1.2), 2_240)
        # 국민연금 300만 × 5% vs 4.75%
        self.assertEqual(round(3_000_000 * 0.05) - round(3_000_000 * 0.0475), 7_500)
        # 52주 적금
        self.assertEqual(sum(range(1, 53)) * 1_000, 1_378_000)
        # 커피 2,700 × 250
        self.assertEqual(2_700 * 250, 675_000)
        # 환전 100만원
        self.assertEqual(round((1_000_000 / 1383.10 - 1_000_000 / 1407.30) * 1383.10), 17_196)
        # 코스트코 4만3천 ÷ 2%
        self.assertEqual(round(43_000 / 0.02), 2_150_000)
        # 셋톱박스 12.3W 1년, 밥솥 40W 한 달
        self.assertEqual(round(12.3 * 24 * 365 / 1000 * 228.6 * 1.1), 27_094)
        self.assertEqual(round(40 * 24 * 30 / 1000 * 228.6 * 1.1), 7_242)
        # 셀프 주유 서울 127.49원 × 200L × 12
        self.assertEqual(round((1993.77 - 1866.28) * 200 * 12), 305_976)
        # 자동차세 2000cc 1월 연납
        self.assertEqual(round(520_000 * 0.05 * 334 / 365), 23_792)
        # AI 구독, 삼겹살
        self.assertEqual(35_932 * 12, 431_184)
        self.assertEqual(17_745 - 10_191, 7_554)

    def test_screen_numbers_match_cards(self):
        figures = {e['id']: [c['figure'] for c in e['cards']] for e in self.items}
        self.assertIn('20만4천원', figures['h01-hometown-20'])
        self.assertIn('79,900원', figures['h02-planner-17cups'])
        self.assertIn('13억7,300만원', figures['h03-lotto-net'])
        self.assertIn('2.7%', figures['h06-savings-5pct'])
        self.assertIn('+79,420원', figures['h10-minwage-2027'])
        self.assertIn('약 1만1천원', figures['h11-boiler-blanket'])
        self.assertIn('2,754건', figures['h12-meter-freeze'])   # 2026-12-13 서울 동파 사실 정정(61a88fd)


class Hook10RoutingTests(unittest.TestCase):
    def test_goes_first_from_start_in_order(self):
        self.assertEqual(campaign.CAMPAIGNS[0], 'campaign_hook10')
        ready = [e for e in C.package()['items'] if e['cover_ready']]
        if not ready:
            self.skipTest('표지 사진 없음')
        first, _ = campaign.next_ready(set(), today=C.START)
        self.assertEqual(first['id'], ready[0]['id'])
        # START 전 날짜에는 끼어들지 않는다
        before, _ = campaign.next_ready(set(), today='2026-12-03')
        self.assertNotEqual(before and before.get('campaign'), 'campaign_hook10')


class Hook10RenderTests(unittest.TestCase):
    def test_every_scene_renders_with_title_band(self):
        D = design()
        for e in C.package()['items']:
            if not e['cover_ready']:
                continue
            with self.subTest(e=e['id']):
                D.BOUNDS.clear()
                frames = dict((n, im) for n, im, _ in D.render_frames(e, ROOT))
                self.assertEqual(list(frames), ['01-cover', '02-body', '03-body', '04-body', '05-body',
                                                '06-conclusion', '07-instagram-cta', '07-youtube-cta'])
                for im in frames.values():
                    self.assertEqual(im.size, (1080, 1920))
                # 본문·결론 위쪽 띠는 밝은 크림색(제목 띠)
                for name in ('02-body', '05-body', '06-conclusion'):
                    px = frames[name].getpixel((20, 20))
                    self.assertGreater(sum(px), 600, name)
                # 표지 위 글자에 제목 첫 줄이 있다
                texts = [b['text'] for b in D.BOUNDS]
                self.assertIn(e['hook'].split('\n')[0], texts)


if __name__ == '__main__':
    unittest.main()
