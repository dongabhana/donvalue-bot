"""딸깍마켓 홍보 영상(2026-12-23): 보류 스위치와 원장을 지키고 두 번 올리지 않는다."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src import notify, promo_video, run, youtube


class PromoVideo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ledger = Path(self.tmp.name) / "delivery.json"
        self.up = mock.Mock(return_value="VID")
        for p in (mock.patch.object(run, "DELIVERY", self.ledger), mock.patch.object(run, "sh"),
                  mock.patch.object(run, "push"), mock.patch.object(youtube, "upload_short", self.up),
                  mock.patch.object(youtube, "video_status", return_value={"privacyStatus": "public"}),
                  mock.patch.object(youtube, "hold_reason", return_value=""),
                  mock.patch.object(notify, "send_message")):
            p.start()
            self.addCleanup(p.stop)

    def test_uploads_public_once(self):
        self.assertEqual(promo_video.run(), 0)
        self.assertEqual(promo_video.run(), 0)
        self.assertEqual(self.up.call_count, len(promo_video.load_config()["videos"]))
        self.assertEqual(self.up.call_args.kwargs["privacy"], "public")

    def test_hold_blocks_upload(self):
        with mock.patch.object(youtube, "hold_reason", return_value="보류"):
            self.assertEqual(promo_video.run(), 0)
        self.up.assert_not_called()

    def test_unknown_attempt_is_not_repeated(self):
        vid = promo_video.load_config()["videos"][0]["id"]
        self.ledger.write_text(json.dumps({f"promo-{vid}": {"youtube": {"status": "in_flight"}}}))
        self.assertEqual(promo_video.run(), 1)
        self.up.assert_not_called()

    def test_discloses_own_service(self):
        for v in promo_video.load_config()["videos"]:
            self.assertIn("운영자가 직접 만든 서비스", v["description"])


if __name__ == "__main__":
    unittest.main()
