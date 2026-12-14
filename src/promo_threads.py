"""쓰레드 홍보 글 예약 게시 (2026-12-14 소유자 요청: 딸깍마켓 홍보 3개).

content/promo_threads.json 에 적힌 글을 정해진 날 정해진 시각(KST) 이후에 한 번만 올린다.
  · 글자는 바꾸지 않는다. 주제 태그는 topic_tag 로 붙인다.
  · 외부 게시는 src/run.py 의 deliver_once 원장(content/delivery.json, 키 'promo-<id>' / 'threads')을 거친다.
  · 결과를 모르는 시도(in_flight)가 남아 있으면 먼저 계정의 최근 글에서 같은 본문을 찾는다.
    있으면 그 글로 완료 처리하고, 없을 때만 다시 올린다(같은 글을 두 번 올리지 않음).
  · 올린 뒤 실제 계정에서 글을 다시 읽어 본문·주제 태그·사진 수를 대조하고, 공개 주소가 열리는지 본다.
    결과(글 주소 포함)는 content/promo_posted.json 과 텔레그램으로 남긴다.
  · 댓글 답장·팔로우·DM 은 하지 않는다.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
SCHEDULE = ROOT / "content" / "promo_threads.json"
POSTED = ROOT / "content" / "promo_posted.json"
TH_BASE = os.getenv("TH_API_BASE", "https://graph.threads.net/v1.0")
MAX_RETRY = 2          # 같은 날 '안 올라간 것이 확인된' 실패를 다시 시도하는 횟수


def load_schedule() -> dict:
    d = json.loads(SCHEDULE.read_text(encoding="utf-8"))
    for p in d["posts"]:
        assert p["id"] and p["date"] and p["time"] and p["text"], p
        assert len(p["text"]) <= 500, p["id"]
        for img in p["images"]:
            assert (ROOT / img).exists(), img
    return d


def load_posted() -> list[dict]:
    return json.loads(POSTED.read_text(encoding="utf-8")) if POSTED.exists() else []


def due_posts(now: datetime, sched: dict, posted: list[dict]) -> list[dict]:
    """오늘 날짜이고 시각이 지났고 아직 기록이 없는 글."""
    if not sched.get("enabled"):
        return []
    done = {r["id"] for r in posted}
    today = now.date().isoformat()
    hm = now.strftime("%H:%M")
    return [p for p in sched["posts"] if p["date"] == today and p["time"] <= hm and p["id"] not in done]


def pending_today(now: datetime, sched: dict, posted: list[dict]) -> bool:
    """발행 시계용: 오늘 올릴 글이 남아 있나(시각과 무관)."""
    if not sched.get("enabled"):
        return False
    done = {r["id"] for r in posted}
    today = now.date().isoformat()
    return any(p["date"] == today and p["id"] not in done for p in sched["posts"])


def _norm(s: str) -> str:
    return (s or "").replace("\r\n", "\n").strip()


def find_existing(user_id: str, token: str, text: str) -> dict | None:
    """계정 최근 글에서 본문이 똑같은 글을 찾는다."""
    r = requests.get(f"{TH_BASE}/{user_id}/threads",
                     params={"fields": "id,text,permalink,timestamp", "limit": 25, "access_token": token},
                     timeout=30)
    r.raise_for_status()
    for m in r.json().get("data", []):
        if _norm(m.get("text")) == _norm(text):
            return m
    return None


def read_back(media_id: str, token: str) -> dict:
    fields = "id,permalink,text,topic_tag,media_type,timestamp,username,children{id,media_type}"
    r = requests.get(f"{TH_BASE}/{media_id}", params={"fields": fields, "access_token": token}, timeout=30)
    if r.status_code >= 400:          # topic_tag 를 못 읽는 버전이면 빼고 다시
        fields = fields.replace("topic_tag,", "")
        r = requests.get(f"{TH_BASE}/{media_id}", params={"fields": fields, "access_token": token}, timeout=30)
    r.raise_for_status()
    return r.json()


def verify(post: dict, got: dict) -> list[str]:
    """실제 계정에서 읽은 글과 원고를 대조. 문제 목록(빈 목록이면 통과)."""
    problems = []
    if _norm(got.get("text")) != _norm(post["text"]):
        problems.append("본문이 원고와 다름(글자 깨짐 가능)")
    if "topic_tag" in got:
        if got.get("topic_tag") != post["topic_tag"]:
            problems.append(f"주제 태그 다름: {got.get('topic_tag')!r}")
    else:
        problems.append("주제 태그를 API로 읽을 수 없음(화면 확인 필요)")
    n = len(post["images"])
    kids = (got.get("children") or {}).get("data", [])
    if n >= 2 and (got.get("media_type") != "CAROUSEL_ALBUM" or len(kids) != n):
        problems.append(f"사진 수 다름: {got.get('media_type')} {len(kids)}장 (원고 {n}장)")
    if n == 0 and got.get("media_type") not in ("TEXT_POST", "TEXT"):
        problems.append(f"글 형식 다름: {got.get('media_type')}")
    url = got.get("permalink")
    if not url:
        problems.append("글 주소 없음")
    else:
        try:
            if requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"}).status_code != 200:
                problems.append("공개 주소가 열리지 않음")
        except requests.RequestException:
            problems.append("공개 주소 확인 실패")
    return problems


def run(dry_run: bool = False) -> int:
    from src import notify, publish
    from src.run import DELIVERY, KST, push, sh

    now = datetime.now(KST)
    sched = load_schedule()
    posted = load_posted()
    todo = due_posts(now, sched, posted)
    if not todo:
        print(f"[promo] {now:%m/%d %H:%M} 올릴 글 없음")
        return 0
    if dry_run:
        for p in todo:
            print(f"[promo] (dry) {p['id']} #{p['topic_tag']} 사진 {len(p['images'])}장\n{p['text']}")
        return 0

    uid, tok = os.getenv("TH_USER_ID"), os.getenv("TH_ACCESS_TOKEN")
    if not (uid and tok):
        print("[promo] 쓰레드 토큰 없음")
        return 1
    sha = sh("git", "rev-parse", "HEAD")
    repo = os.getenv("GITHUB_REPOSITORY", "dongabhana/donvalue-bot")
    rc = 0
    for p in todo:
        key_id, key = f"promo-{p['id']}", "threads"
        ledger = json.loads(DELIVERY.read_text(encoding="utf-8")) if DELIVERY.exists() else {}
        old = ledger.get(key_id, {}).get(key)
        media_id = None
        if old and old.get("status") == "done":
            media_id = old["id"]
        elif old:                                   # 결과를 모르는 시도 → 이미 올라갔는지 먼저 본다
            time.sleep(60)
            hit = find_existing(uid, tok, p["text"])
            tries = int(old.get("tries", 1))
            if hit:
                media_id = hit["id"]
                ledger[key_id][key] = {"status": "done", "id": media_id, "at": now.isoformat(timespec="seconds"),
                                       "note": "이전 시도에서 이미 올라간 글을 찾아 완료 처리"}
            elif tries > MAX_RETRY:
                notify.send_message(f"🟠 딸깍마켓 홍보 {p['id']} ❌ 실패가 반복돼 멈춤. 계정에 안 올라간 것은 확인함.")
                rc = 1
                continue
            else:
                print(f"[promo] {p['id']} 이전 시도는 안 올라감 → 다시 시도({tries + 1})")
                del ledger[key_id][key]
            DELIVERY.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
        if media_id is None:
            urls = [f"https://raw.githubusercontent.com/{repo}/{sha}/{img}" for img in p["images"]]
            try:
                from src.run import deliver_once
                media_id = deliver_once(key_id, key, lambda: publish.publish_threads(
                    uid, tok, urls, p["text"], topic_tag=p["topic_tag"]))
            except Exception as e:                  # noqa: BLE001
                # 다음 실행이 '이미 올라갔는지' 확인할 수 있게 시도 횟수를 남긴다
                led = json.loads(DELIVERY.read_text(encoding="utf-8"))
                cur = led.get(key_id, {}).get(key)
                if cur and cur.get("status") == "in_flight":
                    cur["tries"] = int((old or {}).get("tries", 0)) + 1
                    DELIVERY.write_text(json.dumps(led, ensure_ascii=False, indent=2), encoding="utf-8")
                    sh("git", "add", str(DELIVERY))
                    sh("git", "-c", "user.name=donvalue-bot", "-c", "user.email=bot@users.noreply.github.com",
                       "commit", "-m", f"delivery: {key_id} 시도 기록")
                    push()
                print(f"::error title=홍보 글 게시 실패::{p['id']} " + " ".join(str(e).split()))
                notify.send_message(f"🟠 딸깍마켓 홍보 {p['id']} ❌ 게시 실패: {str(e)[:300]}\n"
                                    "다음 실행에서 실제로 올라갔는지 먼저 확인하고, 안 올라갔으면 다시 시도해요.")
                rc = 1
                continue

        time.sleep(20)
        got = read_back(media_id, tok)
        problems = verify(p, got)
        row = {"id": p["id"], "media_id": media_id, "posted_at": datetime.now(KST).isoformat(timespec="seconds"),
               "permalink": got.get("permalink"), "username": got.get("username"),
               "topic_tag": got.get("topic_tag"), "media_type": got.get("media_type"),
               "images": len((got.get("children") or {}).get("data", [])), "problems": problems}
        posted.append(row)
        POSTED.write_text(json.dumps(posted, ensure_ascii=False, indent=2), encoding="utf-8")
        sh("git", "add", str(POSTED), str(DELIVERY))
        sh("git", "-c", "user.name=donvalue-bot", "-c", "user.email=bot@users.noreply.github.com",
           "commit", "-m", f"promo posted: {p['id']}")
        push()
        head = "✅" if not problems else "⚠️"
        msg = (f"{head} 딸깍마켓 홍보 {p['id']} 게시 (@{got.get('username')})\n{got.get('permalink')}\n"
               f"주제 태그 {got.get('topic_tag', '?')} · 사진 {row['images']}장\n"
               + ("본문·태그·사진·공개 주소 모두 확인" if not problems else "확인 필요: " + ", ".join(problems)))
        print(msg)
        try:
            notify.send_message(msg)
        except Exception as e:                      # noqa: BLE001
            print(f"[telegram] 전송 실패: {e}")
        if problems:
            rc = 1
    return rc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    return run(a.dry_run)


if __name__ == "__main__":
    sys.exit(main())
