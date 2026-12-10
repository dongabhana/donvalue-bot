# donvalue-bot 작업 규칙

이 저장소를 고치는 모든 에이전트(Codex/GPT·Claude)가 지킬 것. 사람이 매번 중재하지 않아도
되도록, 아래는 테스트로도 막혀 있다.
지금 운영 상태·진행 상황·소유자 결정은 `HANDOFF.md` 에 있다.

## 0. 푸시 전에 반드시

```
python -m unittest discover -s codex/tests -q
```

**OK 가 아니면 푸시하지 않는다.** 이 테스트는 `codex-approval` 워크플로가 약 5분 간격으로 돌리는
것과 같다. 실패한 채로 푸시하면 워크플로가 계속 실패하면서 **미리보기와 발행이 통째로 멈춘다.**
실제로 두 번 멈췄다.

| 날짜 | 원인 | 결과 |
|---|---|---|
| 2026-09-14 22:26 | 회귀 테스트를 추가하면서 정규식 오타 + 기존 금액 규칙과 충돌 | 약 20시간 정지 |
| 2026-09-15 19:02 | 이미 찬 슬롯(9/16 20:00)에 편을 하나 더 넣음 | 즉시 정지 |

## 0-0. 2026-11-09 인스타를 「0년」 컷툰 계정으로 전환 (소유자 결정 — 아래 모든 절보다 우선)

| 항목 | 지금 규칙 | 스위치 |
|---|---|---|
| 인스타(@dongabhana) | **「0년」 컷툰 전용.** 돈값하나 본편·캠페인은 인스타에 안 올린다 | `post.yml` 의 `SKIP_INSTAGRAM: "1"` (`src/run.py` `skip_instagram()`, `src/campaign.py`) |
| 쓰레드 | 돈값하나 본편 글·스하리 글 **멈춤**(쓰레드 아이디가 인스타와 묶여 있음) | `post.yml` 의 `SKIP_THREADS: "1"`, `content/microposts.yaml` 의 `enabled: false` |
| 유튜브(돈값하나) | **그대로 계속.** 본편 mp4 를 쇼츠로 올리고 `youtube-shorts.yml` 따라올리기도 그대로 | 6절 |
| 컷툰 게시 | `src/toon.py` + `toon.yml`. `toon/epNN/` 의 그림(최대 몇 장이든)을 세로 릴스로 이어 붙여 **월~금 17:00 KST**(2026-11-11 21:20 → 17:00, 2026-12-03 월·수·금 → 월~금) 에 한 화씩 | `src/toon.py` 의 `SLOTS` = `tools/publish_clock.py` 의 `TOON_SLOTS` |
| 왜 릴스 | 공식 API 캐러셀이 10장까지라 15장 컷툰을 한 게시물로 못 올린다 | — |
| 발행 시계 | `JOBS` = 본편(post.yml) + 컷툰(toon.yml). 스하리는 주석으로 빼 둠 | `tools/publish_clock.py` |

- 컷툰 원장은 `toon/posted.json`, 외부 게시 원장은 `content/delivery.json` 의 `toon-epNN` / `instagram_reel`.
- 그림이 없으면 게시하지 않고 텔레그램으로 사유를 보낸다. 오늘 이미 올렸으면 건너뛴다.
- 회귀 테스트: `codex/tests/test_toon_1109.py`, `codex/tests/test_publish_clock_1015.py`.
- 되돌리기: 위 스위치 세 개를 되돌리고 시계 `JOBS` 의 스하리 줄을 살린다. 코드는 지우지 않았다.

## 0-1. 2026-09-29 운영 전환 (소유자 결정 — 아래 1~3절보다 우선)

| 항목 | 지금 규칙 | 스위치 |
|---|---|---|
| 발행 파이프라인 | **Claude 트랙(`src/run.py`) 하나가 매일 1편** (월~목 21:20 / 금~일 15:30 KST) | `post.yml` 크론 |
| GPT 트랙 | 자동 발행 **꺼짐**. 코드·`codex/content.json`·기록은 그대로 | `CODEX_AUTO_PUBLISH=1` 이면 다시 켜짐 |
| 인스타 포맷 | **릴스만**. 카드뉴스·캐러셀 대체 발행 없음 | `REELS_ONLY=0`, `IG_CAROUSEL_FALLBACK=1` |
| 표지 | `assets/covers/<id>.editorial-v3.jpg` 가 **있는 편만** 발행. 없으면 건너뛰고 텔레그램 알림 | `REQUIRE_COVER=0` |
| 큐 순서 | 새 일상 주제(`d0xx-`)가 맨 앞 → 27편 캠페인과 겹쳐 보관. 예전 미발행 편은 `hold: true`(삭제 아님) | `hold` 를 지우면 복귀 |
| 해시태그 | `src/tags.py` 한 곳. 인스타 5개까지, 검색되지 않는 태그(`#분기점` `#돈값하나` `#비교분석` `#몰라서내는돈`)는 자동 제거 | `tags.BLOCKED`, `tags.CORE` |
| 행동 유도 | 인스타 캡션·유튜브 설명·영상 마지막 화면·나레이션 끝에 좋아요·팔로우(유튜브는 구독) | `src/hooks.py` 의 `IG_CTA` `YT_CTA` `END_BIG` `VOICE_CTA` |
| 27편 캠페인 | `codex/campaign27.py` 원고를 번호 순서로 **큐보다 먼저** 발행(`src/campaign.py`). 표지 대기 12편은 새 표지 파일이 들어와야 풀림 | `docs/campaign27.md` |
| 첫 10편 (10/15 추가) | GPT 패키지 `codex/campaign_first10.py`(f01~f10)를 **새 30편보다 먼저**, 10/15부터 번호 순서로 발행. 원본은 `assets/cover-packs/2026-10-15_first10/`, 운영 표지 `assets/covers/f*.editorial-v3.jpg`. 나레이션 첫 줄은 한글 수사(`EDIT[..]['hook']`), 캡션·제목 훅은 숫자(`HOOK_TEXT`) — 둘의 숫자를 같이 고친다 | `src/campaign.py` 의 `CAMPAIGNS` |
| 새 30편 (10/13 추가) | `codex/campaign30.py`(n01~n30)를 **27편보다 먼저**, `START`(2026-10-15)부터 번호 순서로 발행. 날짜 고정 아님(밀리면 다음 편이 잇는다) | `src/campaign.py` 의 `CAMPAIGNS`, `campaign30.START` |
| 궁금증 훅 42편 (12/4 12편 + 12/10 30편) | `codex/campaign_hook10.py`(h01~h42, 2027-01-14까지, 편마다 `not_before` 날짜)를 **맨 앞**, `START`(2026-12-04)부터 번호 순서로. 조회수 분석상 반전·빈칸 훅이 잘 돼서 제목은 답을 숨긴다. 새 디자인 B안 `tools/hook_design.py`: 글자 없는 사진(`assets/covers/h*.editorial-v3.jpg`) 위에 제목을 코드로 얹고, 모든 본문 장면 위에 제목 띠(쇼츠 썸네일이 어느 장면이든 제목이 보이게). 27편 남은 24~27편은 `campaign27.OWNER_HOLD`로 보류 | `src/campaign.py` 의 `CAMPAIGNS`, 회귀 테스트 `codex/tests/test_hook10_1204.py` |
| 쓰레드 | 본편 글 1개 + **스하리(soft) 글 하루 1번(21:40)**. 단문 콘텐츠 글·답글 체인 끔 | `microposts.yaml` 의 `tracks`, `THREADS_CHAIN=1` |

- 새 편을 쓸 때: `yt_title`(유튜브 제목), `hashtags`(주제 태그 3개 이하, 게시물 수 수만~수십만), 가정값이면 `sources`·캡션·쓰레드 본문에 "가정"을 적는다.
- 회귀 테스트: `codex/tests/test_daily_reels_0929.py`, 첫 10편 `codex/tests/test_first10_1015.py`, 발행 시계 `codex/tests/test_publish_clock_1015.py`
- 발행 시계(10/15): GitHub 예약 실행이 빠져도 슬롯을 지키도록 `publish-clock.yml` 이 dispatch 릴레이로 `post.yml`(본편)·`threads-micro.yml`(스하리 21:40)을 쏜다. `publish-clock-watchdog.yml` 이 시계가 끊기면 다시 띄운다. 슬롯은 `src/run.py` 의 `SLOTS` 와 같아야 한다.
- TTS 429 대비(10/21): 나레이션은 `assets/tts-cache/`(문장 해시 mp3, 커밋됨)를 먼저 쓴다. 시계가 슬롯 180·90·40분 전에 `tts-prewarm.yml`(tools/prewarm_tts.py)로 다음 2편 음성을 미리 만든다. 429 면 15·30·60·90초 기다려 재시도, 발행이 실패하면 시계가 40분 뒤 다시 쏜다(한 슬롯 3번까지). 회귀 테스트 `codex/tests/test_tts_429_1021.py`.

## 1. 두 트랙은 서로 건드리지 않는다

| 트랙 | 코드 | 콘텐츠 | 발행 요일(20:00 KST) |
|---|---|---|---|
| GPT / Codex | `codex/` | `codex/content.json` | 월·수·금·토 |
| Claude | `src/` | `content/queue.yaml` | 화·목·일 |

공용은 `.github/workflows/`, `content/telegram_owner.enc`, 텔레그램 봇,
`codex/approvals.py` 및 승인 수신기 `codex/engine.py`다.
2026-09-19 소유자 요청으로 두 트랙의 승인 처리를 통합했다.
상대 트랙 파일을 고쳐야 하면 먼저 사람에게 묻는다.

## 2. 큐에 편을 넣거나 뺄 때

1. **한 슬롯에 한 편.** `publish_at` 중복 금지. 빈 슬롯을 먼저 찾고, 없으면 마지막 편 뒤에 붙인다.
2. **`codex/tests/test_seed_three.py` 의 편수도 같이 고친다.** 편이 실수로 사라지는 걸 잡으려고
   하드코딩해 둔 값이다.
3. **`hook` 을 비워 두지 않는다.** 비면 표지 문구가 빈 채로 렌더된다. 보통 `slides[0]['title']`.
4. 가격 출처가 없는 편(`verification.real_world_price_claim: false`)이 캡션에 금액을 쓰려면
   ① 캡션에 가정임을 명시 ② 쓰레드 본문에도 명시 ③ 조건이 뒤집히는 지점(손익분기)을 함께 적는다.

## 3. 두 트랙 모두 같은 승인 / 미루기 흐름을 쓴다

발행 전날 20:00에 미리보기와 **[승인] / [미루기]** 버튼을 보낸다.
승인은 콘텐츠·미디어 버전에 묶어 저장하고, 저장 성공 뒤 **승인됐어요**와 게시 예정 시간을 보낸다.
미루기를 누르면 다시 승인하기 전에는 게시하지 않는다. 원래 예정 시간이 지난 뒤 승인하면
다음 실행에서 게시할 수 있도록 새 예정 시간을 저장한다. 실행 지연이 있을 수 있다.

- 텔레그램 `getUpdates` 수신은 **`codex.engine.Engine.callbacks` 한 곳만** 담당한다.
  다른 작업에서 조회하거나 offset을 비우면 상대 트랙의 승인이 사라진다. 추가하지 않는다.
- GPT: `codex/state.enc`의 `records`에 승인과 게시 상태를 저장한다.
- Claude: `eve-approval.yml`은 미리보기와 `content/reviews/*.enc` 요청만 등록하고 종료한다.
  공용 수신기가 `codex/state.enc`의 `shared_reviews`에 결정을 저장하고 기존 발행기를 호출한다.
- `codex-approval.yml`은 약 5분 간격으로 수신·확인 메시지·예정된 게시를 처리한다.
- 승인한 결과물은 다시 렌더하지 않고 그대로 쓴다. 내용이나 파일이 달라지면 새 승인이 필요하다.
- 일반 게시에는 승인이 필요하다. 과거 누락분의 별도 복구는 소유자가 명시적으로 허락한
  대상·콘텐츠 버전·기간에 한하며, 실제 피드와 게시 기록을 먼저 확인해 중복을 막는다.

## 4. 이미 발행된 편은 건드리지 않는다

`content/posted.json`, `content/delivery.json`, `codex/state.enc` 에 기록이 있는 편은
내용을 바꾸지 않는다. SNS 에 이미 나간 것과 저장소가 어긋난다.

## 5. 내부 값과 공개 문구를 섞지 않는다

`track`(어느 트랙에서 왔는지)은 내부용이다. 사람에게 보여줄 출처는 `sources` 에만 넣는다.
예전에 이 둘을 한 필드로 쓰다가 유튜브 설명란에 "기준·출처: codex" 가 그대로 나갔다.

## 6. 유튜브 (2026-09-20 심사 통과 → 보류 해제)

지금 상태: `content/youtube_hold.json` 의 `hold` 는 **false**. 세 곳에 같은 날 올라간다.

| 경로 | 무엇을 올리나 | 언제 |
|---|---|---|
| `post.yml` → `src/run.py` | Claude 트랙 릴스 편의 mp4 를 쇼츠로 | 인스타·쓰레드와 같은 자리 (YT_AUTO=1, public) |
| `youtube-shorts.yml` → `src/youtube_run.py --auto` | 카드뉴스 편 · GPT 트랙 편 | 하루 종일 20분 간격, 하루 `YT_DAILY_MAX`(기본 3)편까지 |

- 같은 편을 두 번 올리지 않는 근거는 `content/delivery.json` 의 `youtube` 키 하나다.
  이 원장을 건너뛰고 업로드하는 코드를 새로 만들지 않는다.
- 하루 상한을 크론으로 대신하지 않는다. 20분 간격 × `--count 3` 이면 할당량
  (업로드 1건 1,600 units / 기본 10,000)을 오전에 다 태운다.
  회귀 테스트: `codex/tests/test_youtube_daily_cap.py`
- 올린 뒤 **실제 공개상태를 채널에서 다시 읽는다.** 요청(public)과 다르면 텔레그램으로
  알린다. 업로드 응답만 보고 완료로 치지 않는다.

### 6-1. 보류 스위치는 남겨 둔다 (심사가 다시 막힐 때)

구글 심사(audit) 전에 `videos.insert` 로 올린 영상은 **비공개로 잠기고 채널 주인이
손으로도 공개로 못 바꾼다.** 그런데 올라간 순간 `content/delivery.json` 에
`youtube: done` 으로 남아, 나중에 심사가 풀려 몰아 올릴 때 그 편들을 전부 건너뛴다.
= 영영 공개 못 하는 편이 조용히 쌓인다.

그래서 `content/youtube_hold.json` 의 `hold: true` 동안 **정기 발행(`src/run.py`)은
유튜브만 건너뛴다.** 인스타·쓰레드는 그대로 나간다.

- 이 검사를 지우거나 우회하지 않는다. 회귀 테스트: `codex/tests/test_youtube_hold.py`
- 설정 파일이 없거나 깨졌으면 **보류**가 기본이다. 기본값을 '올림'으로 바꾸지 않는다.
- 손으로 돌리는 백필(`--id` / `--count`, 워크플로 수동 실행)은 이 값과 하루 상한
  둘 다와 무관하게 올라간다. 밀린 편을 몰아 올리는 경로가 그것이다.
- 막는 방법: `hold` 를 `true` 로 바꾼다. 정기 발행과 정기 따라올리기가 즉시 멈춘다.
  푸는 방법도 그 반대 하나뿐이다.

## 2026-10-13 새 디자인 및 30편 표지 인계

새 영상의 본문·엔딩과 10/15~11/13 기획 표지를 작업할 때 먼저 `docs/claude-design-handoff.md`를 읽는다. 표지 원본과 주제 대응표는 `assets/cover-packs/2026-10-15_30days/`에 있다. 기획 날짜는 발행 예약이 아니며 새 콘텐츠 ID 연결은 인계 문서 순서를 따른다.

반영 결과(2026-10-13, Claude): 원고 30편 `codex/campaign30.py`, 운영 표지 `assets/covers/n01~n30-*.editorial-v3.jpg`
(원본 PNG → 1080×1920 JPEG, 대응표 `content_id` 채움). PR #4 에서 바뀌었던 두 장면은 소유자 결정대로 되돌림 —
유튜브 마지막 장 = 표지 + '좋아요 + 구독'(10/06 A안), 결론 = 핵심 숫자 포함(09/29). 회귀 테스트 `codex/tests/test_campaign30_1013.py`.
