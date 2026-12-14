"""2026-12-14 쓰레드 딸깍마켓 홍보 글 3개 — 소유자가 승인한 글자·일정 그대로인지."""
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

    def test_three_posts_on_owner_dates(self):
        self.assertEqual([(p["id"], p["date"], p["time"], p["topic_tag"], len(p["images"])) for p in self.d["posts"]],
                         [("ttalkkak-1", "2026-12-14", "19:30", "바이브코딩", 5),
                          ("ttalkkak-2", "2026-12-17", "20:00", "1인개발", 0),
                          ("ttalkkak-3", "2026-12-20", "20:00", "사이드프로젝트", 0)])

    def test_images_in_order(self):
        self.assertEqual(self.posts["ttalkkak-1"]["images"],
                         [f"assets/promo/ttalkkak/0{i}.png" for i in range(1, 6)])

    def test_text_unchanged_and_no_links(self):
        p1 = self.posts["ttalkkak-1"]["text"]
        self.assertTrue(p1.startswith("요즘 사이드로 사이트 하나 만들고 있어요.\n\n"))
        self.assertTrue(p1.endswith("만든 거 있으면 댓글이나 DM 주세요 🙌"))
        self.assertIn("✔ \"이런 거 있었으면\" 하는 제작 요청도 받아요\n", p1)
        self.assertTrue(self.posts["ttalkkak-2"]["text"].endswith("먼저 소개할게요."))
        self.assertTrue(self.posts["ttalkkak-3"]["text"].endswith("(올리기 전에 먼저 여쭤볼게요)"))
        for p in self.d["posts"]:
            self.assertNotRegex(p["text"], r"https?://|www\.|\.com|\.kr|#")
            self.assertLessEqual(len(p["text"]), 500)

    def test_due_only_on_date_after_time_once(self):
        self.d = {**self.d, "enabled": True}   # 스위치와 무관하게 날짜 규칙만 본다
        self.assertEqual(P.due_posts(at(2026, 12, 14, 19, 29), self.d, []), [])
        self.assertEqual([p["id"] for p in P.due_posts(at(2026, 12, 14, 19, 30), self.d, [])], ["ttalkkak-1"])
        self.assertEqual(P.due_posts(at(2026, 12, 14, 21, 0), self.d, [{"id": "ttalkkak-1"}]), [])
        self.assertEqual(P.due_posts(at(2026, 12, 15, 20, 0), self.d, []), [])
        self.assertEqual([p["id"] for p in P.due_posts(at(2026, 12, 20, 22, 0), self.d, [])], ["ttalkkak-3"])

    def test_verify_flags_mismatch(self):
        p = self.posts["ttalkkak-2"]
        ok = {"text": p["text"], "topic_tag": "1인개발", "media_type": "TEXT_POST", "permalink": None}
        self.assertEqual(P.verify(p, ok), ["글 주소 없음"])
        bad = {**ok, "text": p["text"].replace("👀", "?"), "topic_tag": "x"}
        probs = P.verify(p, bad)
        self.assertTrue(any("본문" in x for x in probs) and any("태그" in x for x in probs))


if __name__ == "__main__":
    unittest.main()
