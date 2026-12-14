"""2026-12-14 쓰레드 딸깍마켓 홍보 글(고정글 + 매일 글) — 소유자가 승인한 글자·일정 그대로인지."""
import json
import unittest
from datetime import datetime
from pathlib import Path

from src import promo_threads as P
from src.run import KST

ROOT = Path(__file__).resolve().parents[2]


def at(*a):
    return datetime(*a, tzinfo=KST)


class PromoHoldTests(unittest.TestCase):
    def test_disabled_posts_nothing(self):
        d = {**P.load_schedule(), "enabled": False}
        self.assertEqual(P.due_posts(at(2026, 12, 20, 22, 0), d, []), [])


class PromoScheduleTests(unittest.TestCase):
    def setUp(self):
        self.d = P.load_schedule()
        self.posts = {p["id"]: p for p in self.d["posts"]}

    def test_posts_on_owner_dates(self):
        self.assertEqual([(p["id"], p["date"], p["time"], p["topic_tag"], len(p["images"])) for p in self.d["posts"]],
                         [("ttalkkak-pin", "2026-12-14", "19:30", "바이브코딩", 5),
                          ("ttalkkak-1", "2026-12-15", "19:30", "1인개발", 0),
                          ("ttalkkak-2", "2026-12-16", "19:30", "사이드프로젝트", 0),
                          ("ttalkkak-3", "2026-12-17", "19:30", "인디게임", 0)])

    def test_images_in_order(self):
        self.assertEqual(self.posts["ttalkkak-pin"]["images"],
                         [f"assets/promo/ttalkkak/0{i}.png" for i in range(1, 6)])

    def test_owner_approved_text(self):
        pin = self.posts["ttalkkak-pin"]["text"]
        self.assertTrue(pin.startswith("📌 처음 오셨다면 이것만 읽어 주세요\n\n"))
        self.assertTrue(pin.endswith("\n\nttalkkakmarket.com"))
        self.assertIn("'제작 요청'", pin)            # 사이트 메뉴 이름과 같게
        self.assertIn("'필요해요'", self.posts["ttalkkak-2"]["text"])
        for p in self.d["posts"]:
            self.assertNotRegex(p["text"], r"https?://|www\.|#")
            self.assertLessEqual(len(p["text"]), 500)
            if p["id"] != "ttalkkak-pin":           # 매일 글은 고정글로 모은다
                self.assertNotIn(".com", p["text"])
                self.assertIn("고정글", p["text"])

    def test_due_only_on_date_after_time_once(self):
        self.d = {**self.d, "enabled": True}   # 스위치와 무관하게 날짜 규칙만 본다
        self.assertEqual(P.due_posts(at(2026, 12, 14, 19, 29), self.d, []), [])
        self.assertEqual([p["id"] for p in P.due_posts(at(2026, 12, 14, 19, 30), self.d, [])], ["ttalkkak-pin"])
        self.assertEqual(P.due_posts(at(2026, 12, 14, 21, 0), self.d, [{"id": "ttalkkak-pin"}]), [])
        self.assertEqual(P.due_posts(at(2026, 12, 15, 19, 0), self.d, []), [])
        self.assertEqual([p["id"] for p in P.due_posts(at(2026, 12, 17, 22, 0), self.d, [])], ["ttalkkak-3"])

    def test_verify_flags_mismatch(self):
        p = self.posts["ttalkkak-2"]
        ok = {"text": p["text"], "topic_tag": p["topic_tag"], "media_type": "TEXT_POST", "permalink": None}
        self.assertEqual(P.verify(p, ok), ["글 주소 없음"])
        bad = {**ok, "text": p["text"] + "?", "topic_tag": "x"}
        probs = P.verify(p, bad)
        self.assertTrue(any("본문" in x for x in probs) and any("태그" in x for x in probs))


if __name__ == "__main__":
    unittest.main()
