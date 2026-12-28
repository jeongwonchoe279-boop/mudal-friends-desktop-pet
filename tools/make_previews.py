#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""무달 & 친구들 PC 펫 — 아이콘 · 체크표시 · 커버 이미지 생성.

만들어 내는 파일:
    assets/friends_icon.ico          (Windows exe 아이콘, 16~256px 멀티 사이즈)
    assets/friends_icon_preview.png  (아이콘 미리보기 256x256)
    assets/check_mark.png            (런처 체크박스용 흰 체크 24x24)
    preview_4friends_cover.png       (다운로드/소개용 커버 1280x720)

사용:  python tools/make_previews.py
필요:  pillow, numpy  (글꼴: assets/fonts/Jua-Regular.ttf + Noto Sans CJK KR 등 자동 탐색)
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = ROOT / "assets"
CHARS = ROOT / "characters"

FONT_CANDIDATES_BODY = [
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Bold.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "C:/Windows/Fonts/malgun.ttf",
    "C:/Windows/Fonts/malgunbd.ttf",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
]
FONT_CANDIDATES_BOLD = [
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Bold.ttf",
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "C:/Windows/Fonts/malgunbd.ttf",
]


def find_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    for c in (FONT_CANDIDATES_BOLD if bold else FONT_CANDIDATES_BODY) + FONT_CANDIDATES_BODY:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                continue
    return ImageFont.load_default()


def find_jua(size: int) -> ImageFont.FreeTypeFont:
    p = ASSETS / "fonts" / "Jua-Regular.ttf"
    try:
        return ImageFont.truetype(str(p), size)
    except Exception:
        return find_font(size, bold=True)


def load_pose(char: str, pose: str = "idle") -> Image.Image:
    return Image.open(CHARS / char / f"{pose}.png").convert("RGBA")


def text_w(d: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> int:
    bb = d.textbbox((0, 0), text, font=font)
    return bb[2] - bb[0]


def draw_jua(d: ImageDraw.ImageDraw, x: int, y: int, text: str, size: int, fill) -> int:
    """주아체로 그리되, 주아체에 없는 가운뎃점(·)은 본고딕으로 대신 그린다.

    반환: 그린 전체 너비(px)."""
    fj = find_jua(size)
    fd_dot = find_font(max(10, int(size * 0.86)), bold=True)
    cx = x
    parts = text.split("·")
    for i, seg in enumerate(parts):
        if seg:
            d.text((cx, y), seg, font=fj, fill=fill)
            cx += text_w(d, seg, fj)
        if i < len(parts) - 1:
            wdot = max(4, int(size * 0.34))
            # 가운뎃점을 글자 가운데 높이에 찍는다
            r = max(2, int(size * 0.065))
            cy = y + int(size * 0.60)
            d.ellipse((cx + wdot // 2 - r, cy - r, cx + wdot // 2 + r, cy + r), fill=fill)
            cx += wdot
    return cx - x


def jua_width(d: ImageDraw.ImageDraw, text: str, size: int) -> int:
    parts = text.split("·")
    fj = find_jua(size)
    w0 = sum(text_w(d, seg, fj) for seg in parts if seg)
    return w0 + (len(parts) - 1) * max(4, int(size * 0.34))


# --------------------------------------------------------------------------- #
# 1. 4총사 앱 아이콘 (무달 · 보리 · 고도리 · 모래 나란히)
# --------------------------------------------------------------------------- #
def make_icon() -> None:
    canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    # 포근한 크림 원형 배경
    d.ellipse((16, 16, 496, 496), fill=(249, 240, 226, 255), outline=(156, 79, 19, 255), width=16)
    d.ellipse((36, 36, 476, 476), outline=(247, 224, 200, 255), width=10)

    order = ["mudal", "bori", "godori", "morae"]
    imgs = []
    for cid in order:
        im = load_pose(cid, "idle")
        bb = im.getbbox()
        imgs.append(im.crop(bb) if bb else im)
    # 2x2 배열로 아이콘 안을 꽉 채운다 (작은 16px 아이콘에서도 또렷하게)
    max_w, max_h = 186.0, 178.0
    cells = [  # (center_x, bottom_y)
        (160, 252), (352, 252), (160, 462), (352, 462),
    ]
    for im, (cxc, by) in zip(imgs, cells):
        s = min(max_w / im.width, max_h / im.height)
        w0, h0 = max(1, int(im.width * s)), max(1, int(im.height * s))
        small = im.resize((w0, h0), Image.LANCZOS)
        canvas.alpha_composite(small, (cxc - w0 // 2, by - h0))

    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    canvas.save(ASSETS / "friends_icon.ico", format="ICO", sizes=sizes)
    canvas.resize((256, 256), Image.LANCZOS).save(ASSETS / "friends_icon_preview.png")
    print("assets/friends_icon.ico", (ASSETS / "friends_icon.ico").stat().st_size, "bytes")


# --------------------------------------------------------------------------- #
# 2. 체크박스용 흰 체크 PNG (24x24)
# --------------------------------------------------------------------------- #
def make_check_mark() -> None:
    im = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(18, 50), (40, 72), (78, 26)]
    d.line(pts, fill=(255, 252, 246, 255), width=16, joint="curve")
    for p in pts:
        r = 8
        d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=(255, 252, 246, 255))
    im.resize((24, 24), Image.LANCZOS).save(ASSETS / "check_mark.png")
    print("assets/check_mark.png", (ASSETS / "check_mark.png").stat().st_size, "bytes")


# --------------------------------------------------------------------------- #
# 3. 4총사 커버 1280x720 (웹앱과 같은 포근한 크림 테마)
# --------------------------------------------------------------------------- #
def _radial_glow(W: int, H: int, cx: float, cy: float, rx: float, ry: float, color, strength: float) -> np.ndarray:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dd = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    a = np.clip(1.0 - dd, 0.0, 1.0) ** 2 * strength
    out = np.zeros((H, W, 4), np.float32)
    out[..., 0], out[..., 1], out[..., 2], out[..., 3] = color[0], color[1], color[2], a
    return out


def make_cover() -> None:
    W, H = 1280, 720
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    top = np.array([252, 246, 236], np.float32)   # #fcf6ec
    bot = np.array([239, 220, 196], np.float32)   # #efdcc4
    t = (yy / (H - 1))[..., None]
    img = top * (1 - t) + bot * t
    glows = [
        _radial_glow(W, H, 610, 560, 620, 360, (255, 244, 224), 0.75),
        _radial_glow(W, H, 250, 520, 360, 300, (250, 214, 176), 0.42),
        _radial_glow(W, H, 760, 540, 360, 300, (240, 222, 196), 0.40),
        _radial_glow(W, H, 1080, 540, 360, 320, (250, 226, 192), 0.45),
        _radial_glow(W, H, 640, 60, 640, 260, (255, 250, 240), 0.55),
    ]
    for g in glows:
        a = g[..., 3:4]
        img = img * (1 - a) + g[..., :3] * a
    bg = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    # ---- 은은한 점 장식 ------------------------------------------------------
    rng = np.random.default_rng(44)
    dots = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dots)
    for _ in range(80):
        x = float(rng.uniform(20, W - 20))
        y = float(rng.uniform(10, 640))
        r = float(rng.uniform(1.0, 3.0))
        a = int(rng.uniform(16, 52))
        dd.ellipse((x - r, y - r, x + r, y + r), fill=(156, 110, 66, a))
    bg.alpha_composite(dots)

    # ---- 바닥 그림자 ----------------------------------------------------------
    ground = 612
    chars = [  # (id, size, cx, flip)
        ("mudal", 236, 178, False),
        ("bori", 244, 446, True),
        ("godori", 280, 762, False),
        ("morae", 232, 1066, False),
    ]
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sdw = ImageDraw.Draw(sh)
    for cid, size, cx, flip in chars:
        sw = size * 0.32
        sdw.ellipse((cx - sw, ground - size * 0.055, cx + sw, ground + size * 0.03), fill=(120, 84, 52, 78))
    sh = sh.filter(ImageFilter.GaussianBlur(12))
    bg.alpha_composite(sh)

    for cid, size, cx, flip in chars:
        im = load_pose(cid, "idle").resize((size, size), Image.LANCZOS)
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        bbox = im.getbbox()
        bottom_pad = size - bbox[3] if bbox else 0
        y_top = ground - size + bottom_pad + 4
        x0 = cx - size // 2
        bg.alpha_composite(im, (x0, y_top))

    # ---- 이름표 알약 ----------------------------------------------------------
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    names = [
        (178, "무달 · 아기수달", (170, 128, 86)),
        (446, "보리 · 레서판다", (190, 104, 58)),
        (762, "고도리 · 아기고릴라", (124, 86, 58)),
        (1066, "모래 · 사막여우", (188, 146, 82)),
    ]
    for cx0, label, col in names:
        tw = jua_width(d, label, 22)
        w0 = tw + 34
        x0 = cx0 - w0 // 2
        y0 = 622
        d.rounded_rectangle((x0, y0, x0 + w0, y0 + 34), radius=17, fill=(255, 252, 246, 238), outline=(*col, 220), width=2)
        draw_jua(d, x0 + 17, y0 + 1, label, 22, (*col, 255))
    bg.alpha_composite(layer)

    # ---- 말풍선 (고도리 가슴 퉁퉁 + 모래) ---------------------------------------
    def bubble(anchor_x: int, anchor_y: int, text: str, font: ImageFont.FreeTypeFont,
               outline=(156, 79, 19, 235), color=(74, 44, 27, 255)) -> tuple[int, int, int, int]:
        tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        bb = tmp.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        pad_x, pad_y, tail = 16, 9, 11
        bw, bh = tw + pad_x * 2, th + pad_y * 2
        x0 = anchor_x - bw // 2
        x0 = max(8, min(x0, W - bw - 8))
        y0 = max(8, anchor_y - bh - tail)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        bx = ImageDraw.Draw(lay)
        bx.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=14, fill=(255, 251, 243, 248), outline=outline, width=3)
        ty = y0 + bh - 1
        ax = max(x0 + 18, min(anchor_x, x0 + bw - 18))
        bx.polygon([(ax - 9, ty), (ax, ty + tail), (ax + 9, ty)], fill=(255, 251, 243, 248))
        bx.line((ax - 9, ty, ax, ty + tail, ax + 9, ty), fill=outline, width=3)
        bx.text((x0 + pad_x - bb[0], y0 + pad_y - bb[1]), text, font=font, fill=color)
        bg.alpha_composite(lay)
        return x0, y0, x0 + bw, y0 + bh

    fbub = find_jua(21)
    b1 = bubble(700, 386, "퉁-퉁! 내 가슴 소리 어때?", fbub, outline=(140, 100, 66, 240))
    b2 = bubble(1010, 398, "우와, 멋져 고도리야!", fbub, outline=(188, 146, 82, 240), color=(86, 54, 24, 255))
    b3 = bubble(200, 400, "오늘도 같이 놀자!", fbub, outline=(170, 128, 86, 240), color=(74, 53, 37, 255))
    print("bubbles:", b1, b2, b3)

    # ---- 고도리 퉁퉁 소리 물결 + 반짝이 ----------------------------------------
    deco = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ddec = ImageDraw.Draw(deco)

    def sparkle(cx0: float, cy0: float, r: float, col) -> None:
        k = 0.28
        ddec.polygon([
            (cx0, cy0 - r), (cx0 + r * k, cy0 - r * k), (cx0 + r, cy0), (cx0 + r * k, cy0 + r * k),
            (cx0, cy0 + r), (cx0 - r * k, cy0 + r * k), (cx0 - r, cy0), (cx0 - r * k, cy0 - r * k),
        ], fill=col)

    def heart(cx0: float, cy0: float, r: float, col) -> None:
        ddec.ellipse((cx0 - r, cy0 - r, cx0 + r * 0.2, cy0 + r * 0.8), fill=col)
        ddec.ellipse((cx0 - r * 0.2, cy0 - r, cx0 + r, cy0 + r * 0.8), fill=col)
        ddec.polygon([(cx0 - r * 0.95, cy0 + r * 0.15), (cx0 + r * 0.95, cy0 + r * 0.15), (cx0, cy0 + r * 1.15)], fill=col)

    heart(296, 396, 10, (220, 118, 136, 220))
    heart(324, 424, 7, (220, 118, 136, 190))
    sparkle(590, 430, 10, (230, 186, 110, 220))
    sparkle(924, 410, 9, (230, 186, 110, 210))
    sparkle(1130, 380, 8, (230, 186, 110, 190))
    # 가슴 두드리는 소리 물결 (고도리 오른쪽 위)
    for i, rr in enumerate((18, 30, 42)):
        ddec.arc((870 + i * 6, 470 - rr, 870 + rr * 2 + i * 6, 470 + rr), start=-55, end=55,
                 fill=(140, 100, 66, 190 - i * 45), width=4)
    bg.alpha_composite(deco)

    # ---- 하단 작업 표시줄 (포근한 크림) -----------------------------------------
    bar = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bar)
    bd.rectangle((0, 668, W, H), fill=(232, 212, 185, 235))
    bd.line((0, 668, W, 668), fill=(156, 79, 19, 40), width=2)
    palette = [(156, 79, 19, 230), (197, 138, 38, 230), (79, 122, 163, 230), (198, 95, 125, 230)]
    cx = 470
    for i, col in enumerate(palette):
        bd.rounded_rectangle((cx + i * 58, 684, cx + i * 58 + 34, 718), radius=9, fill=col)
    ix = cx + 4 * 58
    bd.rounded_rectangle((ix - 8, 678, ix + 48, 718), radius=10, outline=(156, 79, 19, 220), width=3)
    icon_pm = Image.open(ASSETS / "friends_icon_preview.png").convert("RGBA").resize((32, 32), Image.LANCZOS)
    bar.alpha_composite(icon_pm, (ix + 4, 684))
    bg.alpha_composite(bar)

    # ---- 상단 배지 / 제목 / 부제 ------------------------------------------------
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    fbadge = find_font(19, bold=True)
    badge_txt = "100% 무료 · FREE   |   Windows 10 / 11   |   한국어 / English   |   v1.1.0"
    bb = d.textbbox((0, 0), badge_txt, font=fbadge)
    bw = bb[2] - bb[0] + 36
    d.rounded_rectangle((48, 32, 48 + bw, 72), radius=20, fill=(247, 224, 200, 255), outline=(156, 79, 19, 150), width=2)
    d.text((48 + 18 - bb[0], 32 + 10 - bb[1]), badge_txt, font=fbadge, fill=(122, 72, 32, 255))

    # 제목: "무달 & 친구들 PC 펫" + "(무료 · 4총사 선택형)"
    title = "무달 & 친구들 PC 펫"
    title_px = 66
    while title_px > 44:
        ftitle = find_jua(title_px)
        if text_w(d, title, ftitle) <= 760:
            break
        title_px -= 2
    ftitle = find_jua(title_px)
    d.text((46, 80), title, font=ftitle, fill=(84, 46, 18, 255))
    draw_jua(d, 50, 150, "(무료 · 4총사 선택형)", 44, (156, 79, 19, 255))

    fsub = find_font(21, bold=True)
    d.text((52, 212), "체크해서 원하는 친구만 골라 함께 띄우는 통합 PC 펫", font=fsub, fill=(58, 40, 27, 255))
    fsub2 = find_font(16)
    d.text(
        (52, 242),
        "Mudal · Bori · Godori · Morae — pick any 1, 2, 3 or all 4 friends with a single checkbox. 100% free.",
        font=fsub2, fill=(122, 96, 73, 255),
    )
    bg.alpha_composite(layer)

    # ---- 기능 칩 (제목 아래, 캐릭터 위) -----------------------------------------
    fchip = find_jua(20)
    chips = [
        ("★ 체크로 골라 띄우기", (156, 79, 19)),
        ("★ 동물친구 효과음", (79, 122, 163)),
        ("★ 새 친구 자동 추가", (70, 130, 96)),
    ]
    lay2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(lay2)
    x = 50
    y = 282
    for text, col in chips:
        bb = d2.textbbox((0, 0), text, font=fchip)
        w0 = bb[2] - bb[0] + 30
        d2.rounded_rectangle((x, y, x + w0, y + 38), radius=19, fill=(255, 252, 246, 225), outline=(*col, 170), width=2)
        d2.text((x + 15 - bb[0], y + 5 - bb[1]), text, font=fchip, fill=(*col, 255))
        x += w0 + 10
    bg.alpha_composite(lay2)

    # ---- 오른쪽 위: 런처 미리보기 카드 -------------------------------------------
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cx0, cy0, cw, ch = 852, 36, 388, 312
    cd.rounded_rectangle((cx0, cy0, cx0 + cw, cy0 + ch), radius=20, fill=(255, 252, 246, 242), outline=(217, 191, 164, 255), width=2)
    cd.rounded_rectangle((cx0, cy0, cx0 + cw, cy0 + 46), radius=20, fill=(247, 224, 200, 255))
    cd.rounded_rectangle((cx0, cy0 + 24, cx0 + cw, cy0 + 46), radius=0, fill=(247, 224, 200, 255))
    fmini_t = find_jua(21)
    draw_jua(cd, cx0 + 18, cy0 + 8, "함께할 친구를 골라 주세요", 21, (84, 46, 18, 255))

    fmini = find_font(16, bold=True)
    rows = [
        ("무달이 · 아기수달", (249, 230, 205)),
        ("보리 · 레서판다", (248, 220, 200)),
        ("고도리 · 덩치 큰 아기고릴라", (239, 225, 204)),
        ("모래 · 아기 사막여우", (241, 223, 194)),
    ]
    ry = cy0 + 58
    for label, av in rows:
        cd.ellipse((cx0 + 18, ry + 2, cx0 + 46, ry + 30), fill=av, outline=(190, 160, 128, 200), width=1)
        # 체크 박스 (모두 선택된 기본 상태)
        bx0 = cx0 + 58
        cd.rounded_rectangle((bx0, ry + 7, bx0 + 20, ry + 27), radius=6, fill=(156, 79, 19, 255))
        cd.line([(bx0 + 5, ry + 17), (bx0 + 9, ry + 22), (bx0 + 16, ry + 11)], fill=(255, 252, 246, 255), width=3, joint="curve")
        cd.text((cx0 + 88, ry + 3), label, font=fmini, fill=(58, 40, 27, 255))
        ry += 40
    # 시작하기 버튼
    cd.rounded_rectangle((cx0 + 18, cy0 + 244, cx0 + cw - 18, cy0 + 288), radius=16, fill=(156, 79, 19, 255))
    fbtn = find_jua(22)
    btn_txt = "시작하기"
    bb = cd.textbbox((0, 0), btn_txt, font=fbtn)
    btw = bb[2] - bb[0]
    tx = cx0 + cw // 2 - (btw + 26) // 2
    cd.text((tx - bb[0], cy0 + 252 - bb[1]), btn_txt, font=fbtn, fill=(255, 252, 246, 255))
    ax = tx + btw + 12
    cd.line([(ax, cy0 + 268), (ax + 14, cy0 + 268)], fill=(255, 252, 246, 255), width=4)
    cd.polygon([(ax + 20, cy0 + 268), (ax + 9, cy0 + 260), (ax + 9, cy0 + 276)], fill=(255, 252, 246, 255))
    bg.alpha_composite(card)

    out = ROOT / "preview_4friends_cover.png"
    bg.convert("RGB").save(out, optimize=True)
    print("preview_4friends_cover.png", out.stat().st_size, "bytes")


if __name__ == "__main__":
    make_icon()
    make_check_mark()
    make_cover()
