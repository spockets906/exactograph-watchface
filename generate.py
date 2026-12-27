#!/usr/bin/env python3
"""生成精准时图（Exactograph 放大态）WFF4 资源。

运动模型（与 demo.html 的 orbit 模式一致）：
  大盘圆心 C(t) = P - D*u(alpha)，u(alpha) = (sin alpha, -cos alpha)（方位角自 12 点顺时针）
  大盘圆心绕 P 顺时针公转（角速度与手针相同），大盘自身相对屏幕不自转（Phi = 0，纯平移）。
  WFF4 实现：外层 Group 绕 P 旋转 +alpha，内层 Group 绕局部圆心 Q=(240, 240+D) 反向旋转 -alpha。
  内层 Group 的 height 取 2*Qy，故其 pivotX/pivotY 均为 0.5（pivot 恰好是 Q），子元素坐标无负偏移。
"""
import math
import os
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
RES = ROOT / "res"
W = H = 480
PX, PY = 240.0, 240.0
S_MAP = 1.5
SS = 3  # 预览与精灵超采样倍数

_LOCAL_FONT = Path("/Users/xiaoli/Documents/字体工程/fonts/GoogleSansFlex-Regular.ttf")
_REPO_FONT = ROOT / "fonts" / "GoogleSansFlex-Regular.ttf"
FONT_PATH = os.environ.get("GSF_FONT_PATH") or (str(_REPO_FONT) if _REPO_FONT.exists() or not _LOCAL_FONT.exists() else str(_LOCAL_FONT))
FONT_INSTANCE = "Regular"

# 配色槽位约定（与同心2 一致，每个 ColorOption 4 个颜色）：
#   .0 = 时盘系（时针本体、小时刻度与数字）
#   .1 = 分针系（分针本体、分钟大盘、表心外环）
#   .2 = 指针内腔玻璃色（偏暗槽位）
#   .3 = 秒针系（秒针、秒针大盘、表心内环）
PALETTES = [
    ("Classic", "经典原版", "#8EE6FE #5DDC7A #477080 #FEFE78"),
    ('Moonstone', '月岩灰', "#D9DFF7 #B8C4FF #565E77 #B1A3EF"),
    ('Ivy', '黛绿', "#E3EAE4 #C6D5CF #627770 #D5EEAE"),
    ('Porcelain', '浅陶米', "#E8E2D9 #C2BEB9 #73665E #EFD0BA"),
    ('Iris', '鸢尾紫', "#B8C5FF #7286E4 #6067A7 #E3FBA1"),
    ('Lemongrass', '香茅绿', "#F9FFE9 #E7EF9B #7D8F6B #A6A5FF"),
    ('Jade', '薄雾绿', "#EFF3E1 #CADBA2 #818B6D #FDECA0"),
    ('Indigo', '靛蓝色', "#F0EFFE #9AB2F9 #5B67A2 #FFAEFA"),
    ('Peony', '牡丹粉', "#FFF9FA #FF7E9C #A8677C #C0A5FF"),
    ('Terra', '大地', "#FFF6E2 #EAD2C1 #A18E81 #E1BDA4"),
    ('Pebble', '鹅卵石', "#DCD7CA #B2AB97 #9A9A8B #C6BAB2"),
    ('Moss', '苔藓', "#D3D7D3 #889288 #91AE83 #ADC3AD"),
    ('Meadow', '草地', "#B5E4C2 #93CC85 #FCFFB6 #E3FF8E"),
    ('Glacier', '冰川', "#7CB3E5 #4B5EA3 #A3BDFF #2295FF"),
    ('Atlantic', '大西洋', "#C6DFFB #A3CCFB #708FDF #7584B9"),
    ('Azalea', '杜鹃花', "#FFBDF8 #D99CD5 #D1ABE3 #FF79FA"),
    ('Hibiscus', '木槿', "#EF80F5 #FF3232 #E57F7D #D11F49"),
    ('Sunflower', '向日葵', "#DCD7CA #7A7A7A #A18E81 #FCFF7A"),
    ('Redeye', '红眼', "#DCD7CA #7A7A7A #D0D0D0 #FF3E32"),
    ('Bloom', '花朵', "#CFE7D9 #ACC4B5 #7BA38B #F472FF"),
    ('Autumn', '秋季', "#DFE0CE #FCFFB6 #B99982 #FF7253"),
    ('Sonic', '音速', "#E4EDF8 #CADAEB #6F8194 #EDFC92"),
    ('Cottoncandy', '棉花糖', "#BED3EC #A3CCFB #7CC8F3 #FF61D3"),
    ('Rosebush', '蔷薇丛', "#FFBACF #DA7DB5 #FC64AD #9DF89B"),
    ('Icecream', '冰淇淋', "#FFBDF8 #DA7DD1 #FF79FA #4DC9FF"),
    ('Cedar', '雪松', "#CDFFF3 #84A479 #EBD7C9 #FFB891"),
    ('Jester', '小丑', "#C4C6C1 #7092EA #FFE454 #CE7FB3"),
    ('Beachball', '沙滩球', "#D1FF87 #52FF95 #3BAFF0 #FF5EEF"),
    ('Ooze', '软泥', "#C5FF97 #72F95C #84D5C1 #FF774D"),
    ('System', '系统', "#C8E2FF #FF5942 #6AC6FA #C5FE4B"),
    ('Nocturnal', '夜色', "#72B8F8 #6DFFA8 #83AFC7 #C273FF"),
    ('Petal', '花瓣', "#FFA6DB #B98DFF #99F3FF #AFFA8B"),
    ('Carnival', '狂欢节', "#D6FA8B #2BB2FF #F94BEC #F94968"),
    ('Paradise', '天堂', "#FFB053 #0CC5FF #8FFFF8 #F767FA"),
    ('Nightcrawler', '夜行者', "#FFA8FC #FF8A00 #199AE2 #5FFF26"),
    ('Cosmic', '宇宙', "#00FF6A #007EF2 #FF41F7 #E4FF41"),
    ('Unicorn', '独角兽', "#FFF6E2 #D5BEAD #3BAFF0 #FF5EEF"),
    ('Campari', '金巴利', "#FF96A9 #FF3C6B #FF8469 #FF5E3B"),
    ('Terminus', '终点站', "#D9D9D9 #95B5A9 #ADD63C #BBFC02"),
    ('Freeze', '冰冻', "#9DADC0 #D8E2E2 #889AA7 #FFFFFF"),
    ('Aquifer', '深泉', "#AFD4FF #D8E2E2 #32A9FF #FFFFFF"),
    ('Sterling', '纯银', "#F4F6FF #A2A8C0 #616479 #B1BEF9"),
    ('Parakeet', '长尾小鹦鹉', "#8C9DB0 #6F8194 #CADAEB #0BC35F"),
    ('Chlorophyll', '叶绿素', "#51FF77 #8DEF75 #A4EDB4 #00C22B"),
    ('Celadon', '青瓷', "#C5E0B1 #C2FD93 #A2C984 #D9F9C0"),
    ('Vermillion', '朱红', "#E22B41 #CE3C5F #DE3D5A #FA3D5F"),
    ('Sunbeam', '日光', "#D2E4FF #9FAFC7 #616479 #FFDDC9"),
    ('Montauk', '蒙托克', "#C6DFFB #95B5A9 #708FDF #7584B9"),
    ('Algae', '水藻', "#F9FFEA #C5F9C7 #699156 #F1FF9E"),
    ('Kiwi', '猕猴桃', "#D4EBBD #BBE096 #90A07F #FFABC9"),
    ('Icy', '寒冰', "#BDBDC5 #FF3767 #DEFFCE #7FF0FF"),
    ('Beetle', '甲虫', "#B0B7FF #C378D5 #80BCDE #B7FF9E"),
    ('Tourmaline', '碧玺', "#B0B7FF #FF197A #80DECD #FFAED0"),
    ('Peacock', '孔雀', "#A3DEFF #7CB3E5 #2D81FF #B6FF3E"),
    ('Mariner', '水手', "#96CDFF #778FB3 #006BE9 #23CAFF"),
]
DEFAULT_COLORS = [c.strip() for c in PALETTES[0][2].split()]
CFG_HOUR = "[CONFIGURATION.colorway.0]"
CFG_MIN = "[CONFIGURATION.colorway.1]"
CFG_INNER = "[CONFIGURATION.colorway.2]"
CFG_SEC = "[CONFIGURATION.colorway.3]"

SCALES = {
    "sec": dict(
        D=444.50 * S_MAP,          # 666.75
        Rtick=554.52 * S_MAP,      # 831.78
        Rnum=541.7 * S_MAP,        # 812.55
        tint=CFG_SEC,
        angle_expr="6 * [SECOND]",
        angle_neg="0 - 6 * [SECOND]",
        num_prefix="num_s",
        ambient_hide=True,
    ),
    "min": dict(
        D=319.85 * S_MAP,          # 479.775
        Rtick=394.84 * S_MAP,      # 592.26
        Rnum=383.06 * S_MAP,       # 574.59
        tint=CFG_MIN,
        angle_expr="6 * [MINUTE] + [SECOND] * 0.1",
        angle_neg="0 - (6 * [MINUTE] + [SECOND] * 0.1)",
        num_prefix="num_m",
        ambient_hide=False,
    ),
}

HOUR_TICK_R = 45 * S_MAP     # 67.5
HOUR_NUM_R = 28 * S_MAP      # 42.0

NUM_BOX = 44  # 数字精灵逻辑边长（正方形，pivot 在中心）
HOUR_NUM_BOX = 44

# Apple Newsroom 官方 2x 原图（1306x1306）像素实测，单位均为 480 画布 px，s 为距表心 P 的有向距离
HAND_SPEC = {
    "hour": dict(
        cx=14, cy=85, w=28, h=93,
        s_bot_outer=18.66, s_tip=81.05,  # 外胶囊底/顶（外半径 8.11，底弧圆心 s=26.77）
        s_bot_inner=22.76, s_top_inner=76.95,
        bar_s1=58.25, bar_s2=73.50, bar_w=2.05,
        body_rgb=(142, 230, 254), inner_rgb=(71, 112, 128),
    ),
    "min": dict(
        cx=14, cy=135, w=28, h=143,
        s_bot_outer=19.0, s_tip=130.08,  # 底弧圆心 s=27.11
        s_bot_inner=23.11, s_top_inner=125.98,
        bar_s1=110.60, bar_s2=120.00, bar_w=1.90,
        body_rgb=(93, 220, 122), inner_rgb=(45, 109, 62),
    ),
    "sec": dict(
        cx=8, cy=174, w=16, h=205,
        s_tail=-27.3, s_tip=170.25, line_w=2.2,
        rgb=(254, 254, 120),
    ),
}
HAND_OUTER_W = 16.22
HAND_NECK_W = 4.35
HUB_BOX = 20  # 表心精灵逻辑边长，P 位于正中

# 条带样式（官方正视图实测比例，官方小时盘外半径 74.02 ≈ 本画布 74.5，近似 1:1）
DARK_BAND = "#262628"       # 条带与小时盘上的深色刻度/数字/描边
BAND_OUT_OFF = 13.5         # 带外缘距刻度中心 Rtick 向外偏移（主刻度外尖端再留 6.5px 边距）
SUBDIAL_R = 74.5            # 小时圆盘填充半径
SUBDIAL_BOX = 160
BAND_HOUR_NUM_R = 39.0      # 12/3/6/9 中心半径
BHAND_OUTER_W = 16.0        # 胶囊外宽
BHAND_INNER_W = 8.8         # 白色内腔宽（描边厚约 3.6）
BHAND_NECK_W = 6.0          # 表心到胶囊之间的实心深色颈宽
BHAND_SPEC = {
    "hour": dict(cx=14, cy=85, w=28, h=93, s_bot_outer=18.5, s_tip=75.5, s_bot_inner=21.5, s_top_inner=70.5),
    "min": dict(cx=14, cy=135, w=28, h=143, s_bot_outer=18.5, s_tip=119.5, s_bot_inner=21.5, s_top_inner=115.5),
    "sec": dict(cx=8, cy=180, w=16, h=234, s_tail=-50.0, s_tip=172.3, line_w=2.2),
}
BAND_HUB_R = 7.2
BAND_DOT_R = 1.8


def band_r_out(sc):
    return sc["Rtick"] + BAND_OUT_OFF


def band_r_in(key, sc):
    # 内切条件：分大盘内圈与小时圆盘外圈 |C_min - P| = D_min = R_in_min - R_SUB（任意时刻成立）；
    # 秒/分大盘圆心与 P 共线同侧（C_sec 与 C_min 距离最近）时 |C_sec - C_min| = D_sec - D_min = R_in_sec - R_out_min。
    if key == "min":
        return sc["D"] + SUBDIAL_R
    return band_r_out(SCALES["min"]) + (sc["D"] - SCALES["min"]["D"])


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def blend_on_black(h, a):
    r, g, b = hex_rgb(h)
    return "#%02X%02X%02X" % (round(r * a), round(g * a), round(b * a))


def wrap180(deg):
    return (deg + 180.0) % 360.0 - 180.0


def num_rot(n):
    r = (6 * n) % 360
    if r > 180:
        r -= 360
    if r > 90:
        r -= 180
    if r < -90:
        r += 180
    return r


def u_vec(deg):
    rad = math.radians(deg)
    return math.sin(rad), -math.cos(rad)


def make_font(px_size):
    f = ImageFont.truetype(FONT_PATH, int(round(px_size * SS)))
    f.set_variation_by_name(FONT_INSTANCE)
    return f


def build_sprites():
    out = RES / "drawable-nodpi"
    out.mkdir(parents=True, exist_ok=True)
    white = (255, 255, 255)
    f_big = make_font(21)
    f_hour = make_font(22)
    for key, sc in SCALES.items():
        Qx, Qy = PX, PY + sc["D"]
        span = sc["Rtick"] + 30
        side = int(math.ceil(2 * span))
        canvas = Image.new("RGBA", (side * SS, side * SS), (255, 255, 255, 0))
        d = ImageDraw.Draw(canvas)
        bx = int(round(Qx - side / 2))
        by = int(round(Qy - side / 2))
        ox = (Qx - bx) * SS
        oy = (Qy - by) * SS
        Rt = sc["Rtick"] * SS
        for i in range(600):
            is_maj = i % 10 == 0
            is_mid = (i % 5 == 0) and not is_maj
            if is_maj:
                ln, a, w = 14.0 * SS, 242, int(round(2 * SS))
            elif is_mid:
                ln, a, w = 9.0 * SS, 242, int(round(2 * SS))
            else:
                ln, a, w = 9.0 * SS, 158, int(round(1.1 * SS))
            a_rad = math.radians(0.6 * i)
            sx, sy = math.sin(a_rad), -math.cos(a_rad)
            cx_t, cy_t = ox + Rt * sx, oy + Rt * sy
            r1, r2 = -ln / 2, ln / 2
            d.line([(cx_t + r1 * sx, cy_t + r1 * sy), (cx_t + r2 * sx, cy_t + r2 * sy)],
                   fill=white + (a,), width=w)
        for n in range(60):
            sbox = int(round(NUM_BOX * SS))
            im = Image.new("RGBA", (sbox, sbox), (255, 255, 255, 0))
            ImageDraw.Draw(im).text((sbox / 2, sbox / 2), f"{n:02d}", font=f_big, fill=white + (255,), anchor="mm")
            im = im.rotate(-num_rot(n), resample=Image.BICUBIC, expand=True)
            a_rad = math.radians(6 * n)
            nx = ox + sc["Rnum"] * SS * math.sin(a_rad)
            ny = oy - sc["Rnum"] * SS * math.cos(a_rad)
            canvas.alpha_composite(im, (int(round(nx - im.width / 2)), int(round(ny - im.height / 2))))
        canvas = canvas.resize((side, side), Image.BILINEAR)
        canvas.save(out / f"dial_{key}.png", optimize=True)
        sc["img_side"] = side
        sc["img_bx"] = bx
        sc["img_by"] = by
    for h in (12, 3, 6, 9):
        side = int(round(HOUR_NUM_BOX * SS))
        im = Image.new("RGBA", (side, side), (255, 255, 255, 0))
        d = ImageDraw.Draw(im)
        d.text((side / 2, side / 2), str(h), font=f_hour, fill=white + (255,), anchor="mm")
        im.save(out / f"num_h_{h}.png", optimize=True)

    # 条带样式精灵：纯白蒙版供 tintColor 染主题色
    Image.new("RGBA", (W, H), white + (255,)).save(out / "bg_solid.png", optimize=True)
    for key, sc in SCALES.items():
        rin, rout = band_r_in(key, sc), band_r_out(sc)
        bside = 2 * int(math.ceil(rout + 4))
        canvas = Image.new("RGBA", (bside * SS, bside * SS), white + (0,))
        d = ImageDraw.Draw(canvas)
        c = bside * SS / 2
        d.ellipse([c - rout * SS, c - rout * SS, c + rout * SS, c + rout * SS], fill=white + (255,))
        d.ellipse([c - rin * SS, c - rin * SS, c + rin * SS, c + rin * SS], fill=white + (0,))
        canvas.resize((bside, bside), Image.BILINEAR).save(out / f"bband_{key}.png", optimize=True)
        sc["band_side"] = bside

    side = int(round(SUBDIAL_BOX * SS))
    im = Image.new("RGBA", (side, side), white + (0,))
    c = side / 2
    ImageDraw.Draw(im).ellipse([c - SUBDIAL_R * SS, c - SUBDIAL_R * SS, c + SUBDIAL_R * SS, c + SUBDIAL_R * SS],
                               fill=white + (255,))
    im.resize((SUBDIAL_BOX, SUBDIAL_BOX), Image.BILINEAR).save(out / "bsubdial.png", optimize=True)

    build_hand_sprites()


def build_hand_sprites():
    # 纯白 RGB + alpha 蒙版：配合 PartImage tintColor 染色，叠层顺序为 本体 -> 内腔 -> 亮芯
    out = RES / "drawable-nodpi"
    HS = 8  # 手针/表心超采样倍数，保证小数宽度与半径精确

    def make_layer(spec):
        w, h = spec["w"] * HS, spec["h"] * HS
        im = Image.new("RGBA", (w, h), (255, 255, 255, 0))
        return im, ImageDraw.Draw(im)

    make_blayer = make_layer

    def rrect(d, cx, cy, s_lo, s_hi, width):
        # 手针局部坐标：s 沿针尖方向（向上为 -y），t 向右
        x0 = (cx - width / 2) * HS
        x1 = (cx + width / 2) * HS
        y0 = (cy - s_hi) * HS
        y1 = (cy - s_lo) * HS
        r = width / 2
        d.rounded_rectangle([x0, y0, x1, y1], radius=r * HS, fill=(255, 255, 255, 255))

    ro = HAND_OUTER_W / 2
    for key in ("hour", "min"):
        sp = HAND_SPEC[key]
        neck_top = (sp["s_bot_outer"] + sp["s_bot_inner"]) / 2

        body, db = make_layer(sp)
        rrect(db, sp["cx"], sp["cy"], 0.0, neck_top, HAND_NECK_W)
        rrect(db, sp["cx"], sp["cy"], sp["s_bot_outer"], sp["s_tip"], HAND_OUTER_W)

        inner, di = make_layer(sp)
        rrect(di, sp["cx"], sp["cy"], sp["s_bot_inner"], sp["s_top_inner"],
              HAND_OUTER_W - 2 * (ro - 4.01))

        bar, dbar = make_layer(sp)
        rrect(dbar, sp["cx"], sp["cy"], sp["bar_s1"], sp["bar_s2"], sp["bar_w"])

        for suffix, im in (("body", body), ("inner", inner), ("bar", bar)):
            im.resize((sp["w"], sp["h"]), Image.BILINEAR).save(out / f"hand_{key}_{suffix}.png", optimize=True)

    sp = HAND_SPEC["sec"]
    im, d = make_layer(sp)
    rrect(d, sp["cx"], sp["cy"], sp["s_tail"], sp["s_tip"], sp["line_w"])
    im.resize((sp["w"], sp["h"]), Image.BILINEAR).save(out / "hand_sec.png", optimize=True)
    stale_ball = out / "sec_ball.png"
    if stale_ball.exists():
        stale_ball.unlink()

    HS_H = 16
    side = HUB_BOX * HS_H
    c = side / 2
    for name, r, col in (("hub_outer", 7.6, (255, 255, 255)), ("hub_inner", 5.2, (255, 255, 255)), ("hub_hole", 2.35, (0, 0, 0))):
        im = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse([c - r * HS_H, c - r * HS_H, c + r * HS_H, c + r * HS_H], fill=col + (255,))
        im.resize((HUB_BOX, HUB_BOX), Image.BILINEAR).save(out / f"{name}.png", optimize=True)
    for old in ("hand_hour.png", "hand_min.png", "hub_center.png"):
        p = out / old
        if p.exists():
            p.unlink()

    # 条带样式手针：深色外轮廓+实心颈（tint DARK_BAND）叠白色内腔（不染色）
    for key in ("hour", "min"):
        sp = BHAND_SPEC[key]
        outer, do = make_blayer(sp)
        rrect(do, sp["cx"], sp["cy"], 0.0, 20.0, BHAND_NECK_W)
        rrect(do, sp["cx"], sp["cy"], sp["s_bot_outer"], sp["s_tip"], BHAND_OUTER_W)
        inner, di = make_blayer(sp)
        rrect(di, sp["cx"], sp["cy"], sp["s_bot_inner"], sp["s_top_inner"], BHAND_INNER_W)
        outer.resize((sp["w"], sp["h"]), Image.BILINEAR).save(out / f"bhand_{key}_outer.png", optimize=True)
        inner.resize((sp["w"], sp["h"]), Image.BILINEAR).save(out / f"bhand_{key}_inner.png", optimize=True)

    sp = BHAND_SPEC["sec"]
    im, d = make_blayer(sp)
    rrect(d, sp["cx"], sp["cy"], sp["s_tail"], sp["s_tip"], sp["line_w"])
    im.resize((sp["w"], sp["h"]), Image.BILINEAR).save(out / "bhand_sec.png", optimize=True)

    for name, r in (("bhub_dark", BAND_HUB_R), ("bhub_dot", BAND_DOT_R)):
        im = Image.new("RGBA", (side, side), (255, 255, 255, 0))
        ImageDraw.Draw(im).ellipse([c - r * HS_H, c - r * HS_H, c + r * HS_H, c + r * HS_H],
                                   fill=(255, 255, 255, 255))
        im.resize((HUB_BOX, HUB_BOX), Image.BILINEAR).save(out / f"{name}.png", optimize=True)


def fmt(v):
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def build_big_scale(key, sc):
    D = sc["D"]
    Qy = PY + D
    H_in = int(round(2 * Qy))
    piv_y = Qy / H_in
    ang = sc["angle_expr"]
    neg = sc["angle_neg"]
    lines = [f'    <Group name="{key}_orbit_outer" x="0" y="0" width="480" height="480" pivotX="0.5" pivotY="0.5">']
    lines.append(f'      <Transform target="angle" value="{escape(ang)}">')
    lines.append('        <Animation interpolation="LINEAR" angleDirection="CLOCKWISE" fps="15" duration="1" />')
    lines.append('      </Transform>')
    if sc["ambient_hide"]:
        lines.append('      <Variant mode="AMBIENT" target="alpha" value="0" />')
    lines.append(f'      <Group name="{key}_translate_inner" x="0" y="0" width="480" height="{H_in}" pivotX="0.5" pivotY="{piv_y:.6f}">')
    lines.append(f'        <Transform target="angle" value="{escape(neg)}">')
    lines.append('          <Animation interpolation="LINEAR" angleDirection="COUNTER_CLOCKWISE" fps="15" duration="1" />')
    lines.append('        </Transform>')
    bx, by, side = sc["img_bx"], sc["img_by"], sc["img_side"]
    lines += [
        f'        <PartImage x="{bx}" y="{by}" width="{side}" height="{side}" tintColor="{sc["tint"]}">',
        f'          <Image resource="dial_{key}" />',
        '        </PartImage>',
    ]
    lines.append("      </Group>")
    lines.append("    </Group>")
    return "\n".join(lines)


def build_hour_dial():
    out = []
    for maj_group, alpha_attr in ((True, ""), (False, ' alpha="158"')):
        out.append(f'    <PartDraw x="150" y="150" width="180" height="180"{alpha_attr}>')
        for i in range(60):
            maj = i % 5 == 0
            if maj != maj_group:
                continue
            r1 = HOUR_TICK_R - (11 if maj else 6)
            r2 = HOUR_TICK_R + 2
            a = math.radians(6 * i)
            sx, sy = math.sin(a), -math.cos(a)
            x1, y1 = 90 + r1 * sx, 90 + r1 * sy
            x2, y2 = 90 + r2 * sx, 90 + r2 * sy
            th = "2.2" if maj else "1.3"
            out.append(
                f'      <Line startX="{fmt(x1)}" startY="{fmt(y1)}" endX="{fmt(x2)}" endY="{fmt(y2)}">'
                f'<Stroke color="{CFG_HOUR}" thickness="{th}" cap="ROUND" /></Line>'
            )
        out.append("    </PartDraw>")
    half = HOUR_NUM_BOX / 2
    for h in (12, 3, 6, 9):
        b = math.radians(30 * (h % 12))
        cx = PX + HOUR_NUM_R * math.sin(b)
        cy = PY - HOUR_NUM_R * math.cos(b)
        out += [
            f'    <PartImage x="{int(round(cx - half))}" y="{int(round(cy - half))}" width="{HOUR_NUM_BOX}" height="{HOUR_NUM_BOX}" name="hour_num_{h}" tintColor="{CFG_HOUR}">',
            f'      <Image resource="num_h_{h}" />',
            "    </PartImage>",
        ]
    return "\n".join(out)


def build_hands():
    # 所有 x/y/width/height 均为整数（WFF4 运行时按 parseInt 解析）
    def hand_layers(key, suffixes_tints):
        sp = HAND_SPEC[key]
        x = int(round(PX - sp["cx"]))
        y = int(round(PY - sp["cy"]))
        assert x + sp["cx"] == PX and y + sp["cy"] == PY
        out = []
        for res, tint in suffixes_tints:
            t_attr = f' tintColor="{tint}"' if tint else ''
            out += [
                f'      <PartImage x="{x}" y="{y}" width="{sp["w"]}" height="{sp["h"]}"{t_attr}>',
                f'        <Image resource="{res}" />',
                "      </PartImage>",
            ]
        return "\n".join(out)

    s_ang = SCALES["sec"]["angle_expr"]
    m_ang = SCALES["min"]["angle_expr"]
    h_ang = "30 * [HOUR_0_11] + [MINUTE] * 0.5 + [SECOND] / 120"
    half_hub = HUB_BOX // 2
    hub_x = int(PX - half_hub)
    hub_y = int(PY - half_hub)

    def hub_part(res, tint=None):
        t_attr = f' tintColor="{tint}"' if tint else ''
        return "\n".join([
            f'    <PartImage name="{res}" x="{hub_x}" y="{hub_y}" width="{HUB_BOX}" height="{HUB_BOX}"{t_attr}>',
            f'      <Image resource="{res}" />',
            "    </PartImage>",
        ])

    return "\n".join([
        '    <Group name="hour_hand" x="0" y="0" width="480" height="480" pivotX="0.5" pivotY="0.5">',
        f'      <Transform target="angle" value="{escape(h_ang)}">',
        '        <Animation interpolation="LINEAR" angleDirection="CLOCKWISE" fps="15" duration="1" />',
        '      </Transform>',
        hand_layers("hour", (("hand_hour_body", CFG_HOUR), ("hand_hour_inner", CFG_INNER), ("hand_hour_bar", CFG_HOUR))),
        "    </Group>",
        '    <Group name="minute_hand" x="0" y="0" width="480" height="480" pivotX="0.5" pivotY="0.5">',
        f'      <Transform target="angle" value="{escape(m_ang)}">',
        '        <Animation interpolation="LINEAR" angleDirection="CLOCKWISE" fps="15" duration="1" />',
        '      </Transform>',
        hand_layers("min", (("hand_min_body", CFG_MIN), ("hand_min_inner", CFG_INNER), ("hand_min_bar", CFG_MIN))),
        "    </Group>",
        '    <Group name="second_hand" x="0" y="0" width="480" height="480" pivotX="0.5" pivotY="0.5">',
        f'      <Transform target="angle" value="{escape(s_ang)}">',
        '        <Animation interpolation="LINEAR" angleDirection="CLOCKWISE" fps="15" duration="1" />',
        '      </Transform>',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        hand_layers("sec", (("hand_sec", CFG_SEC),)),
        "    </Group>",
        hub_part("hub_outer", CFG_MIN),
        hub_part("hub_inner", CFG_SEC),
        hub_part("hub_hole"),
    ])


def build_band_scale(key, sc):
    D = sc["D"]
    Qx, Qy = PX, PY + D
    H_in = int(round(2 * Qy))
    piv_y = Qy / H_in
    ang, neg = sc["angle_expr"], sc["angle_neg"]
    bside = sc["band_side"]
    bbx, bby = int(round(Qx - bside / 2)), int(round(Qy - bside / 2))
    ds, dbx, dby = sc["img_side"], sc["img_bx"], sc["img_by"]
    lines = [f'        <Group name="band_{key}_orbit_outer" x="0" y="0" width="480" height="480" pivotX="0.5" pivotY="0.5">']
    lines.append(f'          <Transform target="angle" value="{escape(ang)}">')
    lines.append('            <Animation interpolation="LINEAR" angleDirection="CLOCKWISE" fps="15" duration="1" />')
    lines.append('          </Transform>')
    if sc["ambient_hide"]:
        lines.append('          <Variant mode="AMBIENT" target="alpha" value="0" />')
    lines.append(f'          <Group name="band_{key}_translate_inner" x="0" y="0" width="480" height="{H_in}" pivotX="0.5" pivotY="{piv_y:.6f}">')
    lines.append(f'            <Transform target="angle" value="{escape(neg)}">')
    lines.append('              <Animation interpolation="LINEAR" angleDirection="COUNTER_CLOCKWISE" fps="15" duration="1" />')
    lines.append('            </Transform>')
    lines += [
        f'            <PartImage name="band_{key}_fill" x="{bbx}" y="{bby}" width="{bside}" height="{bside}" tintColor="{sc["tint"]}">',
        f'              <Image resource="bband_{key}" />',
        '            </PartImage>',
        f'            <PartImage name="band_{key}_ticks" x="{dbx}" y="{dby}" width="{ds}" height="{ds}" tintColor="{DARK_BAND}">',
        f'              <Image resource="dial_{key}" />',
        '            </PartImage>',
        "          </Group>",
        "        </Group>",
    ]
    return "\n".join(lines)


def build_band_mode():
    out = [
        '      <Group name="band_bg" x="0" y="0" width="480" height="480">',
        '        <Variant mode="AMBIENT" target="alpha" value="0" />',
        f'        <PartImage x="0" y="0" width="480" height="480" tintColor="{CFG_INNER}">',
        '          <Image resource="bg_solid" />',
        '        </PartImage>',
        '      </Group>',
        build_band_scale("min", SCALES["min"]),
        build_band_scale("sec", SCALES["sec"]),
        '      <PartImage name="band_subdial" x="160" y="160" width="160" height="160" tintColor="%s">' % CFG_HOUR,
        '        <Image resource="bsubdial" />',
        '      </PartImage>',
        f'      <PartDraw x="165" y="165" width="150" height="150">',
    ]
    # 小时圆盘刻度：7.5° 三等分间距、三档长度（30° / 15° / 7.5°），深炭色
    for i in range(48):
        if i % 4 == 0:
            r1, th = 53.0, 2.2
        elif i % 2 == 0:
            r1, th = 57.8, 1.8
        else:
            r1, th = 62.5, 1.4
        r2 = 67.75
        a = math.radians(7.5 * i)
        sx, sy = math.sin(a), -math.cos(a)
        out.append(
            f'        <Line startX="{fmt(75 + r1 * sx)}" startY="{fmt(75 + r1 * sy)}" '
            f'endX="{fmt(75 + r2 * sx)}" endY="{fmt(75 + r2 * sy)}">'
            f'<Stroke color="{DARK_BAND}" thickness="{th}" /></Line>'
        )
    out.append('      </PartDraw>')
    half = HOUR_NUM_BOX / 2
    for h in (12, 3, 6, 9):
        b = math.radians(30 * (h % 12))
        cx = PX + BAND_HOUR_NUM_R * math.sin(b)
        cy = PY - BAND_HOUR_NUM_R * math.cos(b)
        out += [
            f'      <PartImage x="{int(round(cx - half))}" y="{int(round(cy - half))}" width="{HOUR_NUM_BOX}" height="{HOUR_NUM_BOX}" tintColor="{DARK_BAND}">',
            f'        <Image resource="num_h_{h}" />',
            '      </PartImage>',
        ]

    h_ang = "30 * [HOUR_0_11] + [MINUTE] * 0.5 + [SECOND] / 120"
    m_ang = SCALES["min"]["angle_expr"]
    s_ang = SCALES["sec"]["angle_expr"]
    for name, key, ang, ambient in (("band_hour_hand", "hour", h_ang, False),
                                    ("band_min_hand", "min", m_ang, False),
                                    ("band_sec_hand", "sec", s_ang, True)):
        sp = BHAND_SPEC[key]
        x = int(round(PX - sp["cx"]))
        y = int(round(PY - sp["cy"]))
        assert x + sp["cx"] == PX and y + sp["cy"] == PY
        out += [
            f'      <Group name="{name}" x="0" y="0" width="480" height="480" pivotX="0.5" pivotY="0.5">',
            f'        <Transform target="angle" value="{escape(ang)}">',
            '          <Animation interpolation="LINEAR" angleDirection="CLOCKWISE" fps="15" duration="1" />',
            '        </Transform>',
        ]
        if ambient:
            out.append('        <Variant mode="AMBIENT" target="alpha" value="0" />')
        out += [
            f'        <PartImage x="{x}" y="{y}" width="{sp["w"]}" height="{sp["h"]}" tintColor="{DARK_BAND}">',
            f'          <Image resource="bhand_{key}_outer" />' if key != "sec" else '          <Image resource="bhand_sec" />',
            '        </PartImage>',
        ]
        if key != "sec":
            out += [
                f'        <PartImage x="{x}" y="{y}" width="{sp["w"]}" height="{sp["h"]}">',
                f'          <Image resource="bhand_{key}_inner" />',
                '        </PartImage>',
            ]
        out.append('      </Group>')

    hub_x = int(PX - HUB_BOX // 2)
    hub_y = int(PY - HUB_BOX // 2)
    out += [
        f'      <PartImage x="{hub_x}" y="{hub_y}" width="{HUB_BOX}" height="{HUB_BOX}" tintColor="{DARK_BAND}">',
        '        <Image resource="bhub_dark" />',
        '      </PartImage>',
        f'      <PartImage x="{hub_x}" y="{hub_y}" width="{HUB_BOX}" height="{HUB_BOX}">',
        '        <Image resource="bhub_dot" />',
        '      </PartImage>',
    ]
    return "\n".join(out)


def build_scale_style_config():
    classic_inner = "\n".join([
        build_big_scale("sec", SCALES["sec"]),
        build_big_scale("min", SCALES["min"]),
        build_hour_dial(),
        build_hands(),
    ])
    classic_indented = "\n".join(("  " + ln if ln else "") for ln in classic_inner.splitlines())
    band_indented = build_band_mode()
    return "\n".join([
        '    <ListConfiguration id="scale_style">',
        '      <ListOption id="0">',
        '        <Group name="scale_classic" x="0" y="0" width="480" height="480">',
        classic_indented,
        '        </Group>',
        '      </ListOption>',
        '      <ListOption id="1">',
        '        <Group name="scale_band" x="0" y="0" width="480" height="480">',
        band_indented,
        '        </Group>',
        '      </ListOption>',
        '    </ListConfiguration>',
    ])


def write_static_files():
    (RES / "raw").mkdir(parents=True, exist_ok=True)
    (RES / "values").mkdir(parents=True, exist_ok=True)
    (RES / "values-zh-rCN").mkdir(parents=True, exist_ok=True)
    (RES / "xml").mkdir(parents=True, exist_ok=True)

    cfg_lines = [
        '  <UserConfigurations>',
        '    <ColorConfiguration id="colorway" displayName="@string/cfg_colorway" defaultValue="0">',
    ]
    en_strings = ['  <string name="face_name">Exactograph</string>', '  <string name="cfg_colorway">Color theme</string>',
                  '  <string name="cfg_scale_style">Scale style</string>',
                  '  <string name="cfg_scale_style_0">Classic</string>',
                  '  <string name="cfg_scale_style_1">Band</string>']
    zh_strings = ['  <string name="face_name">精准时图</string>', '  <string name="cfg_colorway">配色</string>',
                  '  <string name="cfg_scale_style">刻度样式</string>',
                  '  <string name="cfg_scale_style_0">经典样式</string>',
                  '  <string name="cfg_scale_style_1">条带样式</string>']
    for i, (en, zh, colors) in enumerate(PALETTES):
        cfg_lines.append(
            f'      <ColorOption id="{i}" displayName="@string/cfg_colorway_{i}" colors="{colors}" />'
        )
        en_strings.append(f'  <string name="cfg_colorway_{i}">{escape(en)}</string>')
        zh_strings.append(f'  <string name="cfg_colorway_{i}">{escape(zh)}</string>')
    cfg_lines += [
        '    </ColorConfiguration>',
        '    <ListConfiguration id="scale_style" displayName="@string/cfg_scale_style" defaultValue="0">',
        '      <ListOption id="0" displayName="@string/cfg_scale_style_0" />',
        '      <ListOption id="1" displayName="@string/cfg_scale_style_1" />',
        '    </ListConfiguration>',
        '  </UserConfigurations>',
    ]
    cfg_block = "\n".join(cfg_lines)

    body = build_scale_style_config()
    xml = f'''<?xml version="1.0" encoding="utf-8"?>
<WatchFace width="480" height="480" clipShape="CIRCLE">
  <Metadata key="CLOCK_TYPE" value="ANALOG" />
  <Metadata key="PREVIEW_TIME" value="10:09:30" />
{cfg_block}
  <Scene backgroundColor="#000000">
{body}
  </Scene>
</WatchFace>
'''
    (RES / "raw" / "watchface.xml").write_text(xml, encoding="utf-8")

    (RES / "values" / "strings.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n' + "\n".join(en_strings) + "\n</resources>\n",
        encoding="utf-8",
    )
    (RES / "values-zh-rCN" / "strings.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n' + "\n".join(zh_strings) + "\n</resources>\n",
        encoding="utf-8",
    )
    (RES / "xml" / "watch_face_info.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<WatchFaceInfo>\n'
        '  <Preview value="@drawable/preview" />\n'
        '  <Category value="CATEGORY_EMPTY" />\n'
        '  <MultipleInstancesAllowed value="true" />\n'
        '  <Editable value="true" />\n'
        '</WatchFaceInfo>\n',
        encoding="utf-8",
    )
    (ROOT / "AndroidManifest.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="local.faceports.exactograph" android:versionCode="2" android:versionName="1.0.1">\n'
        '    <uses-feature android:name="android.hardware.type.watch" android:required="true"/>\n'
        '    <application android:label="@string/face_name" android:icon="@drawable/preview" android:hasCode="false">\n'
        '        <property android:name="com.google.wear.watchface.format.version" android:value="4"/>\n'
        '        <meta-data android:name="com.google.android.wearable.standalone" android:value="true"/>\n'
        '    </application>\n'
        '</manifest>\n',
        encoding="utf-8",
    )


def paste_sprite(canvas, sprite, cx, cy, cw_rot_deg=0.0):
    if cw_rot_deg:
        sprite = sprite.rotate(-cw_rot_deg, resample=Image.BICUBIC, expand=False)
    half = sprite.width / 2
    canvas.alpha_composite(sprite, (int(round(cx * SS - half)), int(round(cy * SS - half))))


def tint_image(im, hexcol):
    r, g, b = hex_rgb(hexcol)
    rr, gg, bb, aa = im.split()
    rr = rr.point(lambda v, k=r: v * k // 255)
    gg = gg.point(lambda v, k=g: v * k // 255)
    bb = bb.point(lambda v, k=b: v * k // 255)
    return Image.merge("RGBA", (rr, gg, bb, aa))


def render_frame(h, m, s_float, out_path, colors=None):
    c_hour, c_min, c_inner, c_sec = colors or DEFAULT_COLORS
    size = W * SS
    # 圆形屏幕裁剪
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([(PX - 239) * SS, (PY - 239) * SS, (PX + 239) * SS, (PY + 239) * SS], fill=255)
    base = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    sec_v = s_float
    min_v = m + s_float / 60.0
    hour_v = (h % 12) + min_v / 60.0

    dials = {key: Image.open(RES / "drawable-nodpi" / f"dial_{key}.png") for key in SCALES}

    # 大盘（秒先、分后，与 demo 图层顺序一致）；纯平移 Φ=0，直接在 C 偏移处绘制
    for key, sc, v, tint in (("sec", SCALES["sec"], sec_v, c_sec), ("min", SCALES["min"], min_v, c_min)):
        alpha = 6 * v
        ar = math.radians(alpha)
        Cx, Cy = PX - sc["D"] * math.sin(ar), PY + sc["D"] * math.cos(ar)
        dial_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        im = dials[key].resize((sc["img_side"] * SS, sc["img_side"] * SS), Image.BILINEAR)
        im = tint_image(im, tint)
        dial_layer.alpha_composite(im, (int(round((Cx - sc["img_side"] / 2) * SS)), int(round((Cy - sc["img_side"] / 2) * SS))))
        base.alpha_composite(dial_layer)

    # 小时小盘
    hd = ImageDraw.Draw(base)
    for i in range(60):
        maj = i % 5 == 0
        r1 = HOUR_TICK_R - (11 if maj else 6)
        r2 = HOUR_TICK_R + 2
        a = math.radians(6 * i)
        sx, sy = math.sin(a), -math.cos(a)
        col = blend_on_black(c_hour, 0.95 if maj else 0.62)
        th = 2.2 if maj else 1.3
        hd.line([((PX + r1 * sx) * SS, (PY + r1 * sy) * SS), ((PX + r2 * sx) * SS, (PY + r2 * sy) * SS)],
                fill=col, width=int(round(th * SS)))
    f_hour_sprites = {h0: tint_image(Image.open(RES / "drawable-nodpi" / f"num_h_{h0}.png"), c_hour) for h0 in (12, 3, 6, 9)}
    for h0 in (12, 3, 6, 9):
        b = math.radians(30 * (h0 % 12))
        paste_sprite(base, f_hour_sprites[h0], PX + HOUR_NUM_R * math.sin(b), PY - HOUR_NUM_R * math.cos(b))

    # 三根针（本体+内腔+亮芯染色叠合后绕 P 顺时针旋转）与表心
    for key, ang, body_col in (("hour", 30 * hour_v, c_hour), ("min", 6 * min_v, c_min), ("sec", 6 * sec_v, c_sec)):
        sp = HAND_SPEC[key]
        box = (sp["w"] * SS, sp["h"] * SS)
        layer_sprite = Image.new("RGBA", box, (0, 0, 0, 0))
        if key in ("hour", "min"):
            parts = ((f"hand_{key}_body", body_col), (f"hand_{key}_inner", c_inner), (f"hand_{key}_bar", body_col))
        else:
            parts = (("hand_sec", c_sec),)
        for res, col in parts:
            p = Image.open(RES / "drawable-nodpi" / f"{res}.png").resize(box, Image.BILINEAR)
            layer_sprite.alpha_composite(tint_image(p, col))
        layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        layer.alpha_composite(layer_sprite, (int(round((PX - sp["cx"]) * SS)), int(round((PY - sp["cy"]) * SS))))
        layer = layer.rotate(-ang, resample=Image.BICUBIC, center=(PX * SS, PY * SS))
        base.alpha_composite(layer)
    for name, tint in (("hub_outer", c_min), ("hub_inner", c_sec), ("hub_hole", None)):
        hub = Image.open(RES / "drawable-nodpi" / f"{name}.png").resize((HUB_BOX * SS, HUB_BOX * SS), Image.BILINEAR)
        if tint:
            hub = tint_image(hub, tint)
        base.alpha_composite(hub, (int(round((PX - HUB_BOX / 2) * SS)), int(round((PY - HUB_BOX / 2) * SS))))

    out_im = Image.new("RGBA", (size, size), (0, 0, 0, 255))
    out_im.paste(base, (0, 0), mask)
    out_im = out_im.resize((W, H), Image.BILINEAR)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_im.convert("RGB").save(out_path)


def render_band_frame(h, m, s_float, out_path, colors=None):
    c_hour, c_min, c_inner, c_sec = colors or DEFAULT_COLORS
    size = W * SS
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([(PX - 239) * SS, (PY - 239) * SS, (PX + 239) * SS, (PY + 239) * SS], fill=255)
    base = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bg = tint_image(Image.open(RES / "drawable-nodpi" / "bg_solid.png"), c_inner).resize((size, size))
    base.alpha_composite(bg)

    sec_v = s_float
    min_v = m + s_float / 60.0
    hour_v = (h % 12) + min_v / 60.0
    dark_hex = DARK_BAND

    for key, v, tint in (("min", min_v, c_min), ("sec", sec_v, c_sec)):
        sc = SCALES[key]
        alpha = 6 * v
        ar = math.radians(alpha)
        Cx, Cy = PX - sc["D"] * math.sin(ar), PY + sc["D"] * math.cos(ar)
        layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        ring = Image.open(RES / "drawable-nodpi" / f"bband_{key}.png").resize(
            (sc["band_side"] * SS, sc["band_side"] * SS), Image.BILINEAR)
        layer.alpha_composite(tint_image(ring, tint),
                              (int(round((Cx - sc["band_side"] / 2) * SS)), int(round((Cy - sc["band_side"] / 2) * SS))))
        dial = Image.open(RES / "drawable-nodpi" / f"dial_{key}.png").resize(
            (sc["img_side"] * SS, sc["img_side"] * SS), Image.BILINEAR)
        layer.alpha_composite(tint_image(dial, dark_hex),
                              (int(round((Cx - sc["img_side"] / 2) * SS)), int(round((Cy - sc["img_side"] / 2) * SS))))
        base.alpha_composite(layer)

    disc = Image.open(RES / "drawable-nodpi" / "bsubdial.png").resize((SUBDIAL_BOX * SS, SUBDIAL_BOX * SS), Image.BILINEAR)
    base.alpha_composite(tint_image(disc, c_hour), (int(round((PX - SUBDIAL_BOX / 2) * SS)), int(round((PY - SUBDIAL_BOX / 2) * SS))))
    hd = ImageDraw.Draw(base)
    for i in range(48):
        if i % 4 == 0:
            r1, th = 53.0, 2.2
        elif i % 2 == 0:
            r1, th = 57.8, 1.8
        else:
            r1, th = 62.5, 1.4
        r2 = 67.75
        a = math.radians(7.5 * i)
        sx, sy = math.sin(a), -math.cos(a)
        hd.line([((PX + r1 * sx) * SS, (PY + r1 * sy) * SS), ((PX + r2 * sx) * SS, (PY + r2 * sy) * SS)],
                fill=dark_hex, width=int(round(th * SS)))
    for h0 in (12, 3, 6, 9):
        im = tint_image(Image.open(RES / "drawable-nodpi" / f"num_h_{h0}.png"), dark_hex)
        im = im.resize((HOUR_NUM_BOX * SS, HOUR_NUM_BOX * SS), Image.BILINEAR)
        b = math.radians(30 * (h0 % 12))
        paste_sprite(base, im, PX + BAND_HOUR_NUM_R * math.sin(b), PY - BAND_HOUR_NUM_R * math.cos(b))

    h_ang = 30 * hour_v
    m_ang = 6 * min_v
    s_ang = 6 * sec_v
    for key, ang in (("hour", h_ang), ("min", m_ang), ("sec", s_ang)):
        sp = BHAND_SPEC[key]
        box = (sp["w"] * SS, sp["h"] * SS)
        layer_sprite = Image.new("RGBA", box, (0, 0, 0, 0))
        if key in ("hour", "min"):
            outer = Image.open(RES / "drawable-nodpi" / f"bhand_{key}_outer.png").resize(box, Image.BILINEAR)
            inner = Image.open(RES / "drawable-nodpi" / f"bhand_{key}_inner.png").resize(box, Image.BILINEAR)
            layer_sprite.alpha_composite(tint_image(outer, dark_hex))
            layer_sprite.alpha_composite(inner)
        else:
            sec_sp = Image.open(RES / "drawable-nodpi" / "bhand_sec.png").resize(box, Image.BILINEAR)
            layer_sprite.alpha_composite(tint_image(sec_sp, dark_hex))
        layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        layer.alpha_composite(layer_sprite, (int(round((PX - sp["cx"]) * SS)), int(round((PY - sp["cy"]) * SS))))
        layer = layer.rotate(-ang, resample=Image.BICUBIC, center=(PX * SS, PY * SS))
        base.alpha_composite(layer)

    for name, tint in (("bhub_dark", dark_hex), ("bhub_dot", None)):
        hub = Image.open(RES / "drawable-nodpi" / f"{name}.png").resize((HUB_BOX * SS, HUB_BOX * SS), Image.BILINEAR)
        if tint:
            hub = tint_image(hub, tint)
        base.alpha_composite(hub, (int(round((PX - HUB_BOX / 2) * SS)), int(round((PY - HUB_BOX / 2) * SS))))

    out_im = Image.new("RGBA", (size, size), (0, 0, 0, 255))
    out_im.paste(base, (0, 0), mask)
    out_im = out_im.resize((W, H), Image.BILINEAR)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_im.convert("RGB").save(out_path)


def verify_geometry():
    max_c_err = 0.0
    max_tick_err = 0.0
    max_bearing_err = 0.0
    for hh in (0, 5, 10, 11, 23):
        for mm in (0, 9, 27, 59):
            for ss in (0.0, 7.3, 30.0, 42.0, 59.99):
                sec_v = ss
                min_v = mm + ss / 60.0
                for key, v in (("sec", sec_v), ("min", min_v)):
                    sc = SCALES[key]
                    alpha = 6 * v
                    ar = math.radians(alpha)
                    # WFF 模型：外层绕 P 旋转 alpha，内层 pivot Q_local=(PX, PY+D) 反向旋转 -alpha，圆心局部为 Q_local
                    # 旋转后圆心屏幕坐标：
                    qx_l, qy_l = PX, PY + sc["D"]
                    dx, dy = qx_l - PX, qy_l - PY
                    # 先内层绕 Q 旋转（圆心不动），再外层绕 P 顺时针旋转 alpha
                    cx_w = PX + dx * math.cos(ar) - dy * math.sin(ar)
                    cy_w = PY + dx * math.sin(ar) + dy * math.cos(ar)
                    cx_expected = PX - sc["D"] * math.sin(ar)
                    cy_expected = PY + sc["D"] * math.cos(ar)
                    max_c_err = max(max_c_err, math.hypot(cx_w - cx_expected, cy_w - cy_expected))

                    # 内层任意图案偏移 (ox, oy) 相对局部圆心 Q_local，经内层 -alpha 再外层 +alpha 后净旋转应为 0
                    ox, oy = 37.0, -123.0
                    # 内层旋转 -alpha（顺时针角速度，负号即逆时针）：
                    an = math.radians(-alpha)
                    ix = ox * math.cos(an) - oy * math.sin(an)
                    iy = ox * math.sin(an) + oy * math.cos(an)
                    # 外层再转 +alpha：
                    fx = ix * math.cos(ar) - iy * math.sin(ar)
                    fy = ix * math.sin(ar) + iy * math.cos(ar)
                    max_tick_err = max(max_tick_err, math.hypot(fx - ox, fy - oy))

                    # 当前读数刻度位置 M = C + Rtick*u(6v)，与 P + (R-D)*u(alpha) 应重合且在手针方位角 alpha 上
                    b6 = math.radians(6 * v)
                    Mx, My = cx_w + sc["Rtick"] * math.sin(b6), cy_w - sc["Rtick"] * math.cos(b6)
                    rho = sc["Rtick"] - sc["D"]
                    Mx2, My2 = PX + rho * math.sin(ar), PY - rho * math.cos(ar)
                    max_tick_err = max(max_tick_err, math.hypot(Mx - Mx2, My - My2))
                    bear = math.degrees(math.atan2(Mx - PX, -(My - PY))) % 360
                    max_bearing_err = max(max_bearing_err, abs(wrap180(bear - alpha)))
    # 内切自检：分带内圈与小时盘外圈任意时刻内切；三针同指（12:00:00）时秒带内圈与分带外圈相切
    rin_min = band_r_in("min", SCALES["min"])
    rout_min = band_r_out(SCALES["min"])
    rin_sec = band_r_in("sec", SCALES["sec"])
    max_tan_err = 0.0
    for v in (0.0, 9.37, 27.0, 45.5):
        ar = math.radians(6 * v)
        cmx, cmy = PX - SCALES["min"]["D"] * math.sin(ar), PY + SCALES["min"]["D"] * math.cos(ar)
        d_cm_p = math.hypot(cmx - PX, cmy - PY)
        max_tan_err = max(max_tan_err, abs(d_cm_p - (rin_min - SUBDIAL_R)))
    max_tan_err = max(max_tan_err, abs((D2 := SCALES["sec"]["D"] - SCALES["min"]["D"]) - (rin_sec - rout_min)))
    print(f"内切自检：分带内圈-小时盘最大误差 {max_tan_err:.2e}px；带内缘宽 分={rin_min:.3f}..{rout_min:.3f} 秒={rin_sec:.3f}..{band_r_out(SCALES['sec']):.3f}")
    assert max_tan_err < 1e-9
    print(f"自检：C 圆心误差 {max_c_err:.2e}px，净平移/最近点位置误差 {max_tick_err:.2e}px，共线方位角误差 {max_bearing_err:.2e}°")
    assert max_c_err < 1e-9 and max_tick_err < 1e-9 and max_bearing_err < 1e-9


if __name__ == "__main__":
    build_sprites()
    write_static_files()
    verify_geometry()
    rd = ROOT / "renders"
    render_frame(10, 9, 30.0, RES / "drawable-nodpi" / "preview.png")
    render_frame(10, 9, 30.0, rd / "t_10_09_30.png")
    render_frame(10, 9, 42.0, rd / "t_10_09_42.png")
    render_frame(10, 9, 15.0, rd / "t_10_09_15.png")
    render_frame(10, 40, 20.0, rd / "t_10_40_20.png")
    stale_preview = rd / "preview_ball_style.png"
    if stale_preview.exists():
        stale_preview.unlink()
    render_band_frame(10, 9, 30.0, rd / "band_t_10_09_30.png")
    render_band_frame(10, 9, 42.0, rd / "band_t_10_09_42.png")
    render_band_frame(10, 40, 20.0, rd / "band_t_10_40_20.png")
    render_band_frame(10, 9, 30.0, rd / "band_moonstone.png", [c.strip() for c in PALETTES[1][2].split()])
    render_band_frame(12, 0, 0.0, rd / "band_tangent_12_00_00.png")
    print("生成完成：res/raw/watchface.xml、精灵图、preview.png、renders/*.png")
