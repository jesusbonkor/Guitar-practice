#!/usr/bin/env python3
"""홈 화면 앱 아이콘 3종을 그린다.

    python3 build/make_icons.py

크림색 수첩(#FAF6EC) 위에 네이비 테두리 + 적갈색 안쪽 금선,
가운데에 네이비 8분음표 두 개(빔은 적갈색)를 그린 엠블럼.
2048px 로 그린 뒤 LANCZOS 로 줄여 512 / 192 / 180(애플) 을 만든다.
"""
from PIL import Image, ImageDraw
import os

S = 2048                         # 작업 해상도
CREAM = (250, 246, 236, 255)     # #FAF6EC  (매니페스트 background_color)
NAVY  = (29, 41, 66, 255)        # #1d2942  (앱 --ink)
RUST  = (192, 74, 43, 255)       # #C04A2B  (매니페스트 theme_color)
RULE  = (29, 41, 66, 20)         # 아주 옅은 수첩 줄

OUT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def stroke_rounded(size, box, radius, color, width):
    """테두리만 그린 레이어."""
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(box, radius=radius, outline=color, width=width)
    return layer


def note_head(cx, cy, w, h, angle, color):
    """살짝 기울인 타원 머리(음표 머리)."""
    pad = 10
    tile = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(tile).ellipse((pad, pad, pad + w, pad + h), fill=color)
    tile = tile.rotate(angle, resample=Image.BICUBIC, expand=True)
    return tile, (int(cx - tile.width / 2), int(cy - tile.height / 2))


def build_master():
    img = Image.new("RGBA", (S, S), CREAM)

    # ── 위쪽 종이 결(아주 옅은 크림) ──
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(80):
        gd.rectangle((0, i * 6, S, i * 6 + 6), fill=(238, 229, 205, int(12 * (1 - i / 80))))
    img = Image.alpha_composite(img, glow)

    # ── 네이비 둥근 테두리 ──
    inset = int(S * 0.072)
    img = Image.alpha_composite(
        img, stroke_rounded(S, (inset, inset, S - inset, S - inset),
                            int(S * 0.135), NAVY, int(S * 0.014)))

    # ── 적갈색 안쪽 금선 ──
    inset2 = int(S * 0.098)
    img = Image.alpha_composite(
        img, stroke_rounded(S, (inset2, inset2, S - inset2, S - inset2),
                            int(S * 0.115), RUST, int(S * 0.0045)))

    # ── 수첩 줄: 금선 안쪽에만, 아주 옅게 ──
    rule = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rule)
    step = int(S * 0.081)
    for y in range(step, S, step):
        rd.line([(0, y), (S, y)], fill=RULE, width=max(1, int(S * 0.0026)))
    inner = int(S * 0.108)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (inner, inner, S - inner, S - inner), radius=int(S * 0.105), fill=255)
    img = Image.alpha_composite(img, Image.composite(rule, Image.new("RGBA", (S, S), (0, 0, 0, 0)), mask))

    # ── 엠블럼: 8분음표 두 개 ──
    hw = int(S * 0.152)          # 머리 너비
    hh = int(S * 0.104)          # 머리 높이
    sw = int(S * 0.0300)         # 기둥 굵기
    stem = int(S * 0.335)        # 기둥 길이
    beam_t = int(S * 0.049)      # 빔 두께

    lcx, lcy = int(S * 0.387), int(S * 0.640)
    rcx, rcy = int(S * 0.630), int(S * 0.575)

    lsx = lcx + int(S * 0.0580)  # 기둥 x = 머리 오른쪽 끝(타원 안쪽)
    rsx = rcx + int(S * 0.0580)
    ltop = lcy - stem
    rtop = rcy - stem

    d = ImageDraw.Draw(img)
    # 기둥: 아래 끝은 머리 기울기를 따라 비스듬히 잘라 머리 속에 묻어 둠
    d.polygon([(lsx - sw // 2, ltop), (lsx + sw // 2, ltop),
               (lsx + sw // 2, lcy - int(S * 0.012)),
               (lsx - sw // 2, lcy + int(S * 0.004))], fill=NAVY)
    d.polygon([(rsx - sw // 2, rtop), (rsx + sw // 2, rtop),
               (rsx + sw // 2, rcy - int(S * 0.012)),
               (rsx - sw // 2, rcy + int(S * 0.004))], fill=NAVY)
    # 빔: 기둥 꼭대기를 잇는 비스듬한 띠
    d.polygon([(lsx - sw // 2, ltop),
               (rsx + sw // 2, rtop),
               (rsx + sw // 2, rtop + beam_t),
               (lsx - sw // 2, ltop + beam_t)], fill=RUST)
    # 빔-기둥 이음매 메우기
    d.rectangle((lsx - sw // 2, ltop, lsx + sw // 2, ltop + beam_t), fill=RUST)
    d.rectangle((rsx - sw // 2, rtop, rsx + sw // 2, rtop + beam_t), fill=RUST)

    # 머리 (기울여서)
    for cx, cy in ((lcx, lcy), (rcx, rcy)):
        tile, pos = note_head(cx, cy, hw, hh, -18, NAVY)
        img.alpha_composite(tile, pos)

    # ── 저장 ──
    for name, size in (("icon-512.png", 512), ("icon-192.png", 192), ("apple-touch-icon.png", 180)):
        out = img.convert("RGB").resize((size, size), Image.LANCZOS)
        path = os.path.join(OUT_DIR, name)
        out.save(path, "PNG", optimize=True)
        print(f"{name:22s} {size}x{size}  {os.path.getsize(path)} B")

    os.makedirs(os.path.join(OUT_DIR, "build", "shots"), exist_ok=True)
    img.convert("RGB").resize((1024, 1024), Image.LANCZOS).save(
        os.path.join(OUT_DIR, "build", "shots", "icon-preview-1024.png"), "PNG")
    print("preview: build/shots/icon-preview-1024.png")


if __name__ == "__main__":
    build_master()
