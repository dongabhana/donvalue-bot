"""홍보 영상을 돈값하나 유튜브에 한 번만 올린다 (2026-12-23 소유자 요청: 딸깍마켓 B안).

content/promo_video.json 에 적힌 완성 mp4 를 쇼츠로 올린다. 인스타에는 올리지 않는다.
  · content/youtube_hold.json 이 보류면 아무것도 올리지 않는다.
  · 외부 게시는 deliver_once 원장(content/delivery.json, 키 'promo-<id>' / 'youtube')을 거친다.
    올린 기록이 있으면 건너뛰고, 결과를 모르는 시도(in_flight)가 있으면 다시 올리지 않고 멈춘다.
  · 올린 뒤 실제로 공개됐는지 다시 읽어 텔레그램으로 알린다.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "content" / "promo_video.json"


def load_config() -> dict:
    d = json.loads(CONFIG.read_text(encoding="utf-8"))
    for v in d["videos"]:
        assert v["id"] and v["title"] and v["description"], v
        assert len(v["title"]) <= 100, v["id"]
        assert (ROOT / v["file"]).exists(), v["file"]
    return d


def _tell(text: str) -> None:
    from src import notify
    print(text)
    try:
        notify.send_message(text)
    except Exception as e:                          # noqa: BLE001
        print(f"[telegram] 전송 실패: {e}")


def run(dry_run: bool = False) -> int:
    from src import run as main_run, youtube

    conf = load_config()
    if not conf.get("enabled"):
        print("[promo-video] 꺼져 있음")
        return 0
    held = youtube.hold_reason()
    if held:
        print(f"[promo-video] 유튜브 보류 중 → 올리지 않음: {held}")
        return 0
    rc = 0
    for v in conf["videos"]:
        key_id = f"promo-{v['id']}"
        ledger = json.loads(main_run.DELIVERY.read_text(encoding="utf-8")) if main_run.DELIVERY.exists() else {}
        old = ledger.get(key_id, {}).get("youtube")
        if old and old.get("status") == "done":
            print(f"[promo-video] {v['id']} 이미 올림: {youtube.watch_url(old['id'])}")
            continue
        if dry_run:
            print(f"[promo-video] (dry) {v['id']} {v['title']}\n{v['description']}")
            continue
        try:
            vid = main_run.deliver_once(key_id, "youtube", lambda v=v: youtube.upload_short(
                ROOT / v["file"], v["title"], v["description"], v.get("tags"), privacy="public"))
        except Exception as e:                      # noqa: BLE001
            print(f"::error title=홍보 영상 게시 실패::{v['id']} " + " ".join(str(e).split())[:500])
            _tell(f"🔴 딸깍마켓 홍보 영상 {v['id']} ❌ 게시 실패: {str(e)[:300]}")
            rc = 1
            continue
        try:
            status = youtube.video_status(vid).get("privacyStatus")
        except Exception as e:                      # noqa: BLE001
            status = f"확인 실패({e})"
        ok = status == "public"
        print(f"::notice title=홍보 영상::{youtube.watch_url(vid)} 공개상태 {status}")
        _tell(f"{'✅' if ok else '⚠️'} 딸깍마켓 홍보 영상 게시\n{youtube.watch_url(vid)}\n공개상태: {status}")
        rc = rc if ok else 1
    return rc


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", default=os.getenv("DRY_RUN") == "true")
    sys.exit(run(ap.parse_args().dry_run))
