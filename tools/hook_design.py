"""2026-12-04 새 디자인(B안) — 궁금증 훅 10편(codex/campaign_hook10.py)용.

소유자 결정(2026-12-04)
- 표지: 사진을 화면 가득 채우고(빈 여백 없음) 위쪽만 어둡게 깐 뒤, 흰 제목 + 노란 강조 한 줄.
  검은 테두리 글씨는 쓰지 않는다. 제목은 코드로 얹는다(그림 생성기가 쓰는 글자는 오타가 난다).
- 본문·결론: 표지 사진을 흐리게 깐 배경 + 큰 카드. 모든 장면 위쪽에 제목 띠를 깐다 —
  쇼츠 썸네일은 유튜브가 영상에서 아무 장면이나 고르므로, 어느 장면이 뽑혀도 제목이 보이게.
- 유튜브 마지막 장면은 표지 + '좋아요 + 구독'(2026-10-06 A안 유지).
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from src.render import wrap

W, H = 1080, 1920
CREAM = '#F4F0E8'
INK = '#111418'
YELLOW = '#FFD43B'
ORANGE = '#EE613F'
GREY = '#3A4045'
MARGIN = 64
BOUNDS: list[dict] = []


@lru_cache(maxsize=256)
def font(size: int, weight: int = 800) -> ImageFont.FreeTypeFont:
    p = Path('C:/Windows/Fonts/NotoSansKR-VF.ttf')
    if p.exists():
        f = ImageFont.truetype(str(p), size)
        f.set_variation_by_axes([weight])
        return f
    from src import theme as T
    return T.font('Black' if weight >= 800 else 'Bold' if weight >= 650 else 'Regular', size)


def _fit(d, text, size, width, weight=800, floor=28):
    """한 줄이 width 안에 들어오는 가장 큰 글자 크기."""
    while size > floor and d.textlength(text, font=font(size, weight)) > width:
        size -= 2
    if d.textlength(text, font=font(size, weight)) > width:
        raise ValueError(f'Overflow: {text}')
    return size


def _record(d, xy, text, f):
    b = d.textbbox(xy, text, font=f)
    if b[0] < 40 or b[2] > W - 40 or b[1] < 40 or b[3] > H - 40:
        raise ValueError((text, b))
    BOUNDS.append({'text': text, 'bounds': b, 'font': f.size})


def para(d, text, x, y, width, size, fill, weight=500, max_lines=4, leading=1.4):
    """여러 줄 문단. 줄 수가 넘치면 글자를 줄인다."""
    for n in range(size, 27, -2):
        f = font(n, weight)
        lines = wrap(d, text, f, width)
        if len(lines) <= max_lines:
            break
    else:
        raise ValueError(f'Overflow: {text}')
    for line in lines:
        d.text((x, y), line, font=f, fill=fill)
        _record(d, (x, y), line, f)
        y += round(n * leading)
    return y


def photo(e, root) -> Image.Image:
    return ImageOps.fit(Image.open(root / e['cover_file']).convert('RGB'), (W, H),
                        method=Image.Resampling.LANCZOS, centering=(0.5, 0.55))


def _hook_lines(e):
    return [l for l in e['hook'].split('\n') if l.strip()]


COVER_SHIFT = 240   # 사진을 아래로 내려 얼굴이 제목 아래로 오게(위쪽은 흐린 사진으로 이어 붙임)


def _shifted(e, root) -> Image.Image:
    base = photo(e, root)
    canvas = base.filter(ImageFilter.GaussianBlur(40))
    mask = Image.new('L', (W, H), 255)
    md = ImageDraw.Draw(mask)
    for y in range(200):
        md.line((0, y, W, y), fill=int(255 * y / 200))
    canvas.paste(base, (0, COVER_SHIFT), mask)
    return canvas


def cover(e, root) -> Image.Image:
    im = _shifted(e, root)
    ov = Image.new('RGBA', (W, H))
    od = ImageDraw.Draw(ov)
    for y in range(0, 1000):
        od.line((0, y, W, y), fill=(8, 10, 14, int(240 * (1 - y / 1000) ** 0.8)))
    for y in range(H - 260, H):      # 아래 브랜드 글자 자리만 살짝
        od.line((0, y, W, y), fill=(8, 10, 14, int(150 * (y - (H - 260)) / 260)))
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    d = ImageDraw.Draw(im)
    tag = e['tag']
    f = font(36, 700)
    tw = d.textlength(tag, font=f)
    d.rounded_rectangle((MARGIN, 110, MARGIN + tw + 44, 170), radius=30, fill=YELLOW)
    d.text((MARGIN + 22, 114), tag, font=f, fill=INK)
    y = 210
    hi = e.get('highlight', len(_hook_lines(e)) - 1)
    for i, line in enumerate(_hook_lines(e)):
        n = _fit(d, line, 128, W - 2 * MARGIN)
        fl = font(n)
        d.text((MARGIN, y), line, font=fl, fill=YELLOW if i == hi else 'white')
        _record(d, (MARGIN, y), line, fl)
        y += round(n * 1.28)
    d.text((MARGIN, H - 110), '돈값하나', font=font(40, 800), fill='white')
    return im


def _band_lines(d, lines):
    """제목 띠 두 줄. 훅의 원래 줄바꿈 자리에서만 나눈다(말이 중간에 끊기지 않게)."""
    if len(lines) == 1:
        return lines
    best = None
    for k in range(1, len(lines)):
        cand = [' '.join(lines[:k]), ' '.join(lines[k:])]
        n = 70
        while n > 40 and max(d.textlength(c, font=font(n, 800)) for c in cand) > W - 2 * MARGIN:
            n -= 2
        if best is None or n > best[0]:
            best = (n, cand)
    return best[1]


def _backdrop(e, root) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    # 배경은 표지 사진 그대로(살짝 어둡게) — 카드 아래로 사진이 보여 빈 여백이 생기지 않는다.
    bg = photo(e, root)
    ov = Image.new('RGBA', (W, H))
    od = ImageDraw.Draw(ov)
    for y in range(H):
        od.line((0, y, W, y), fill=(8, 10, 14, int(200 - 90 * max(0, (y - 1100) / 820))))
    im = Image.alpha_composite(bg.convert('RGBA'), ov).convert('RGB')
    d = ImageDraw.Draw(im)
    # 제목 띠 — 쇼츠 썸네일이 어느 장면에서 뽑혀도 제목이 보이게
    d.rectangle((0, 0, W, 300), fill=CREAM)
    title = _band_lines(d, _hook_lines(e))
    n = 70
    while n > 40 and max(d.textlength(t, font=font(n, 800)) for t in title) > W - 2 * MARGIN:
        n -= 2
    f = font(n, 800)
    step = round(n * 1.25)
    y = 150 - step * len(title) // 2 - 6
    for line in title:
        d.text((MARGIN, y), line, font=f, fill=INK)
        _record(d, (MARGIN, y), line, f)
        y += step
    return im, d


def _marker(d, xy, text, f):
    b = d.textbbox(xy, text, font=f)
    d.rectangle((b[0] - 8, b[1] + round(f.size * 0.3), b[2] + 8, b[3] + 6), fill=YELLOW)
    d.text(xy, text, font=f, fill=INK)
    _record(d, xy, text, f)


def _card(im, draw_fn):
    """카드 내용을 먼저 그려 높이를 재고, 제목 띠 아래 남는 자리 가운데에 카드를 놓는다(빈 여백 줄이기)."""
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    mark = len(BOUNDS)
    bottom = draw_fn(ld, 0)
    pad = 80
    h = bottom + 2 * pad
    top = 360   # 띠 바로 아래에 붙인다. 카드 아래로는 사진이 보인다.
    for b in BOUNDS[mark:]:      # 실제 위치로 옮겨 검사
        x0, y0, x1, y1 = b['bounds']
        b['bounds'] = (x0, y0 + top + pad, x1, y1 + top + pad)
        if b['bounds'][3] > H - 40:
            raise ValueError(('카드가 화면을 넘침', b['text']))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((MARGIN, top, W - MARGIN, top + h), radius=40, fill=CREAM)
    im.paste(layer, (0, top + pad), layer)
    return im


def _rec(d, xy, text, f):
    BOUNDS.append({'text': text, 'bounds': d.textbbox(xy, text, font=f), 'font': f.size})


def _para(d, text, x, y, width, size, fill, weight=500, max_lines=4, leading=1.4):
    for n in range(size, 27, -2):
        f = font(n, weight)
        lines = wrap(d, text, f, width)
        if len(lines) <= max_lines:
            break
    else:
        raise ValueError(f'Overflow: {text}')
    for line in lines:
        d.text((x, y), line, font=f, fill=fill)
        _rec(d, (x, y), line, f)
        y += round(n * leading)
    return y


def _mark(d, xy, text, f):
    b = d.textbbox(xy, text, font=f)
    d.rectangle((b[0] - 8, b[1] + round(f.size * 0.3), b[2] + 8, b[3] + 6), fill=YELLOW)
    d.text(xy, text, font=f, fill=INK)
    _rec(d, xy, text, f)
    return b[3]


X, CW = 120, W - 240


def body(e, root, i) -> Image.Image:
    c = e['cards'][i]
    im, _ = _backdrop(e, root)

    def draw(d, y):
        d.text((X, y), f'{i + 1:02d}', font=font(48, 800), fill=ORANGE)
        y = _para(d, c['title'], X, y + 90, CW, 72, INK, 800, max_lines=2, leading=1.25)
        n = _fit(d, c['figure'], 190, CW, 900)
        y = _mark(d, (X, y + 40), c['figure'], font(n, 900)) + 70
        y = _para(d, c['body'], X, y, CW, 60, GREY, 500, max_lines=5, leading=1.45)
        if e['screen'][i]:
            y = _para(d, e['screen'][i], X, y + 40, CW, 38, '#7A8288', 500, max_lines=2)
        for k in range(4):
            d.rounded_rectangle((X + k * 70, y + 50, X + k * 70 + 52, y + 62), radius=6,
                                fill=YELLOW if k <= i else '#C9CDD0')
        return y + 62
    return _card(im, draw)


def conclusion(e, root) -> Image.Image:
    im, _ = _backdrop(e, root)

    def draw(d, y):
        d.text((X, y), '결론', font=font(48, 800), fill=ORANGE)
        y = _para(d, e['key']['label'], X, y + 90, CW, 56, GREY, 700, max_lines=2)
        n = _fit(d, e['key']['figure'], 170, CW, 900)
        y = _mark(d, (X, y + 30), e['key']['figure'], font(n, 900)) + 80
        for line in e['verdict_text'].split('\n'):
            m = _fit(d, line, 80, CW, 800)
            d.text((X, y), line, font=font(m, 800), fill=INK)
            _rec(d, (X, y), line, font(m, 800))
            y += round(m * 1.3)
        return _para(d, e['note'], X, y + 50, CW, 36, '#7A8288', 500, max_lines=2)
    return _card(im, draw)


def cta(e, root, platform) -> Image.Image:
    im, _ = _backdrop(e, root)
    label = '좋아요 + 팔로우' if platform == 'instagram' else '좋아요 + 구독'

    def draw(d, y):
        y = _para(d, e['question'], X, y, CW, 84, INK, 800, max_lines=3, leading=1.3)
        d.rounded_rectangle((X, y + 70, W - X, y + 300), radius=28, fill=ORANGE)
        n = _fit(d, label, 104, CW - 80, 900)
        d.text((X + 40, y + 70 + (230 - round(n * 1.45)) // 2), label, font=font(n, 900), fill='white')
        return _para(d, '댓글로 알려 주면 다음 편에 반영할게요.', X, y + 360, CW, 44, GREY, 500, max_lines=2)
    return _card(im, draw)


def cta_cover(e, root) -> Image.Image:
    """유튜브 마지막 장면 = 표지 + '좋아요 + 구독'(쇼츠 썸네일 후보가 표지가 되도록)."""
    im = cover(e, root)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((MARGIN, 1500, W - MARGIN, 1700), radius=28, fill=ORANGE)
    d.text((MARGIN + 40, 1528), '좋아요 + 구독', font=font(96, 900), fill='white')
    return im


def render_frames(e, root):
    root = Path(root)
    frames = [('01-cover', cover(e, root), e['narration'][0])]
    frames += [(f'{i + 2:02d}-body', body(e, root, i), e['narration'][i + 1]) for i in range(4)]
    frames += [('06-conclusion', conclusion(e, root), e['narration'][-1])]
    frames += [('07-instagram-cta', cta(e, root, 'instagram'), e['cta']['instagram']['narration']),
               ('07-youtube-cta', cta_cover(e, root), e['cta']['youtube']['narration'])]
    return frames
