import math
import random
import sys
import asyncio
import pygame

async def main():
    # ... existing setup ...
    while running:
        # ... existing game loop ...
        pygame.display.flip()
        await asyncio.sleep(0)  # yields to the browser every frame

if __name__ == "__main__":
    asyncio.run(main())
# Logical canvas resolution & dense monospaced ASCII grid
WIDTH, HEIGHT = 1280, 720
FPS = 60

FONT_SIZE = 10
CELL_W = 6
CELL_H = 8
COLS = WIDTH // CELL_W   # 213 columns
ROWS = HEIGHT // CELL_H  # 90 rows

# Hero 3D Christmas tree geometry
TREE_BASE_X = WIDTH * 0.50
TREE_BASE_Y = 642.0
TREE_H = 408.0
TREE_BASE_R = 178.0
CAM_Z = 940.0

# Radiant full moon position (upper-right clear sky)
MOON_CX = 894
MOON_CY = 128
MOON_R = 62
MOON_HALO_R = 158

# Alpine railway viaduct sitting behind the hero tree clearing
TRAIN_Y = 408

# Village landmarks (spaced cleanly for larger 6-row villagers & big fox)
CABIN1_X, CABIN1_Y = 178, 546
BAKERY_X, BAKERY_Y = 1142, 538
CABIN3_X, CABIN3_Y = 920, 502
WINDMILL_X, WINDMILL_Y = 384, 514
WINDMILL_HUB_Y = 464
CAMPFIRE_X, CAMPFIRE_Y = 408, 636
SNOWMAN_X, SNOWMAN_Y = 1044, 594

# Interactive cursor / touch physics tuning
HOVER_RADIUS = 92.0
HOVER_FORCE = 1040.0
PRESS_RADIUS = 136.0
PRESS_FORCE = 2100.0
SPRING_K = 26.0
DAMPING = 5.4

# Intro cloud-parting & Santa flyby timing (seconds)
CLOUD_PART_START = 0.35
CLOUD_PART_DUR = 3.60
SANTA_START = 1.15
SANTA_DUR = 11.40
SANTA_LOOP_PERIOD = 21.0

# Santa offscreen ASCII-sampling buffer dimensions
SANTA_RAW_W = 540
SANTA_RAW_H = 150
SANTA_OX = 92
SANTA_OY = 96
SANTA_COLS = SANTA_RAW_W // CELL_W  # 90 cols
SANTA_ROWS = SANTA_RAW_H // CELL_H  # 18 rows

LIGHT_MODES = (
    "Classic Twinkle",
    "Spiral Chase",
    "Aurora Shimmer",
    "Grand Finale Pulse",
)

# Diverse gift shapes & festive color palettes (body, ribbon, accent)
GIFT_SHAPES = ("cube", "tall", "wide", "striped", "round", "sack", "polka")
GIFT_PALETTES = (
    ((224, 42, 58),  (255, 222, 86),  (255, 168, 122)),  # crimson & gold
    ((46, 136, 238), (244, 248, 255), (146, 218, 255)),  # royal blue & silver
    ((38, 168, 96),  (255, 216, 78),  (164, 255, 198)),  # emerald & gold
    ((156, 68, 218), (255, 234, 132), (232, 164, 255)),  # plum & champagne
    ((232, 126, 46), (255, 246, 218), (255, 208, 118)),  # copper & ivory
    ((38, 178, 186), (255, 128, 182), (218, 252, 255)),  # teal & rose
    ((186, 36, 86),  (148, 246, 212), (255, 186, 206)),  # cranberry & mint
    ((58, 78, 168),  (255, 198, 72),  (186, 206, 255)),  # midnight navy & amber
    ((238, 108, 152),(255, 250, 248), (255, 206, 224)),  # blush rose & snow
    ((242, 244, 252),(228, 42, 58),   (255, 188, 192)),  # candy-cane white & red
)

# Pure ASCII luminance ramp + structural & sign accents
LUM_RAMP = " .,:;-=+*x#%@"
EXTRA_CHARS = "oO/\\|_~'^()[]{}MWv8\"!<>HTV`Y&?qbdpnIAmBAKERY$cLuUDJ"
ALL_CHARS = sorted(set(LUM_RAMP + EXTRA_CHARS))


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def clamp_byte(v: float) -> int:
    iv = int(v)
    return 0 if iv < 0 else (255 if iv > 255 else iv)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_in_out_cubic(v: float) -> float:
    x = clamp(v)
    return 4.0 * x * x * x if x < 0.5 else 1.0 - ((-2.0 * x + 2.0) ** 3) / 2.0


def lerp_rgb(c1, c2, t: float):
    t = clamp(t)
    return (
        clamp_byte(c1[0] + (c2[0] - c1[0]) * t),
        clamp_byte(c1[1] + (c2[1] - c1[1]) * t),
        clamp_byte(c1[2] + (c2[2] - c1[2]) * t),
    )


def lum_char(lum: float, seed: int = 0) -> str:
    dither = ((seed * 2654435761) & 15) / 15.0 - 0.5
    v = clamp(lum + dither * 0.06)
    idx = int(v * (len(LUM_RAMP) - 1) + 0.45)
    return LUM_RAMP[max(0, min(len(LUM_RAMP) - 1, idx))]


def left_path_y(x: float) -> float:
    f = clamp((x - 208.0) / (560.0 - 208.0))
    return lerp(556.0, 650.0, f) + math.sin(f * math.pi) * 20.0


def right_path_y(x: float) -> float:
    f = clamp((1144.0 - x) / (1144.0 - 728.0))
    return lerp(546.0, 650.0, f) + math.sin(f * math.pi) * 22.0


def build_glyph_bank(font: pygame.font.Font):
    base_glyphs = {}
    for ch in ALL_CHARS:
        raw = font.render(ch, True, (255, 255, 255))
        cell = pygame.Surface((CELL_W, CELL_H), pygame.SRCALPHA)
        ox = (CELL_W - raw.get_width()) // 2
        oy = (CELL_H - raw.get_height()) // 2
        cell.blit(raw, (ox, oy))
        base_glyphs[ch] = cell

    tint_cache = {}

    def get_glyph(ch: str, r: float, g: float, b: float) -> pygame.Surface:
        if ch not in base_glyphs:
            ch = "*"
        qr = clamp_byte(((int(r) + 6) // 12) * 12)
        qg = clamp_byte(((int(g) + 6) // 12) * 12)
        qb = clamp_byte(((int(b) + 6) // 12) * 12)
        key = (ch, qr, qg, qb)
        surf = tint_cache.get(key)
        if surf is None:
            if len(tint_cache) > 12500:
                tint_cache.clear()
            surf = base_glyphs[ch].copy()
            surf.fill((qr, qg, qb, 255), special_flags=pygame.BLEND_RGBA_MULT)
            tint_cache[key] = surf
        return surf

    return get_glyph


def make_add_glow(radius: int, rgb, core_rgb=None, power: float = 2.4) -> pygame.Surface:
    size = radius * 2 + 2
    c = size // 2
    surf = pygame.Surface((size, size))
    surf.fill((0, 0, 0))
    for r in range(radius, 0, -1):
        f = (1.0 - r / radius) ** power
        if core_rgb is not None and r < radius * 0.34:
            cf = 1.0 - r / (radius * 0.34)
            col = (
                clamp_byte(lerp(rgb[0] * f, core_rgb[0], cf)),
                clamp_byte(lerp(rgb[1] * f, core_rgb[1], cf)),
                clamp_byte(lerp(rgb[2] * f, core_rgb[2], cf)),
            )
        else:
            col = (
                clamp_byte(rgb[0] * f),
                clamp_byte(rgb[1] * f),
                clamp_byte(rgb[2] * f),
            )
        pygame.draw.circle(surf, col, (c, c), r)
    return surf


def blit_glow_scaled(target: pygame.Surface, glow_spr: pygame.Surface, cx: float, cy: float, mult: float):
    if mult <= 0.03:
        return
    if mult >= 0.96:
        target.blit(glow_spr, (int(cx - glow_spr.get_width() // 2), int(cy - glow_spr.get_height() // 2)), special_flags=pygame.BLEND_RGB_ADD)
        return
    tmp = glow_spr.copy()
    v = clamp_byte(255 * mult)
    tmp.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
    target.blit(tmp, (int(cx - tmp.get_width() // 2), int(cy - tmp.get_height() // 2)), special_flags=pygame.BLEND_RGB_ADD)


def make_tree_core_surface() -> pygame.Surface:
    surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    num_tiers = 11
    for tier in range(num_tiers - 1, -1, -1):
        t_bot = tier / num_tiers
        t_top = min(1.0, (tier + 1.38) / num_tiers)
        y_bot = TREE_BASE_Y - (20.0 + t_bot * (TREE_H - 22.0))
        y_top = TREE_BASE_Y - (20.0 + t_top * (TREE_H - 22.0))
        hw_bot = max(6.0, (1.0 - t_bot * 0.90) * TREE_BASE_R * 0.96)
        hw_top = max(2.0, (1.0 - t_top * 0.92) * TREE_BASE_R * 0.42)
        pts = [
            (TREE_BASE_X - hw_top, y_top),
            (TREE_BASE_X + hw_top, y_top),
            (TREE_BASE_X + hw_bot, y_bot + 16),
            (TREE_BASE_X + hw_bot * 0.56, y_bot + 6),
            (TREE_BASE_X + hw_bot * 0.18, y_bot + 18),
            (TREE_BASE_X - hw_bot * 0.18, y_bot + 18),
            (TREE_BASE_X - hw_bot * 0.56, y_bot + 6),
            (TREE_BASE_X - hw_bot, y_bot + 16),
        ]
        shade = 0.72 + 0.28 * (1.0 - t_bot)
        pygame.draw.polygon(surf, (clamp_byte(4 * shade), clamp_byte(24 * shade), clamp_byte(16 * shade), 188), pts)
    return surf


def make_moon_ascii(get_glyph, moon_r: int, halo_r: int) -> pygame.Surface:
    mw = int(math.ceil((halo_r * 2 + 12) / CELL_W)) * CELL_W
    mh = int(math.ceil((halo_r * 2 + 12) / CELL_H)) * CELL_H
    cx, cy = mw * 0.5, mh * 0.5
    surf = pygame.Surface((mw, mh), pygame.SRCALPHA)

    mist = pygame.Surface((mw, mh), pygame.SRCALPHA)
    for r in range(halo_r, moon_r - 1, -2):
        f = (1.0 - (r - moon_r) / max(1.0, halo_r - moon_r)) ** 2.6
        pygame.draw.circle(mist, (186, 206, 246, clamp_byte(76 * f)), (int(cx), int(cy)), r)
    pygame.draw.circle(mist, (108, 120, 148, 118), (int(cx), int(cy)), moon_r)
    surf.blit(mist, (0, 0))

    m_cols, m_rows = mw // CELL_W, mh // CELL_H
    for row in range(m_rows):
        py = row * CELL_H + CELL_H * 0.5
        dy = py - cy
        for col in range(m_cols):
            px = col * CELL_W + CELL_W * 0.5
            dx = px - cx
            dist = math.hypot(dx, dy)
            if dist > halo_r:
                continue
            if dist <= moon_r:
                edge = dist / moon_r
                nz = math.sqrt(max(0.0, 1.0 - edge * edge))
                nx, ny = dx / moon_r, dy / moon_r
                maria = (
                    0.5
                    + 0.28 * math.sin(nx * 2.85 + 0.65) * math.cos(ny * 2.60 - 0.50)
                    + 0.22 * math.sin((nx * 1.9 - ny * 2.35) * 2.15 + 1.05)
                )
                rim = 1.0 + 0.10 * (edge ** 3.0)
                lum = clamp((0.70 + 0.28 * nz) * (0.76 + 0.24 * (1.0 - maria)) * rim)
                ch = lum_char(0.42 + 0.58 * lum, col * 19 + row * 37)
                surf.blit(get_glyph(ch, 252 * lum, 253 * lum, min(255, 255 * lum + 6)), (col * CELL_W, row * CELL_H))
            else:
                d_out = (dist - moon_r) / max(1.0, halo_r - moon_r)
                halo = math.exp(-d_out * 3.8) * 0.72
                if halo > 0.08:
                    v = 212 * halo
                    ch = ":" if halo > 0.34 else ("~" if (col + row) % 3 == 0 else ".")
                    surf.blit(get_glyph(ch, v * 0.94, v, min(255, v * 1.12)), (col * CELL_W, row * CELL_H))
    return surf


def make_cloud_ascii(get_glyph, w: int, h: int, seed: int, alpha_max: int = 236, mist_scale: float = 0.82) -> pygame.Surface:
    rng = random.Random(seed)
    raw = pygame.Surface((w, h), pygame.SRCALPHA)
    puffs = []
    puff_count = 44 if w > 500 else 24
    for _ in range(puff_count):
        px = rng.uniform(w * 0.10, w * 0.90)
        py = rng.uniform(h * 0.26, h * 0.76)
        rx = rng.uniform(w * 0.08, w * 0.18)
        ry = rng.uniform(h * 0.16, h * 0.34)
        puffs.append((px, py, rx, ry))

    for px, py, rx, ry in puffs:
        pygame.draw.ellipse(raw, (22, 32, 60, clamp_byte(alpha_max * 0.84)), (px - rx, py - ry + 10, rx * 2, ry * 2))
    for px, py, rx, ry in puffs:
        pygame.draw.ellipse(raw, (64, 80, 120, clamp_byte(alpha_max * 0.86)), (px - rx * 0.94, py - ry * 0.92, rx * 1.88, ry * 1.84))
    for px, py, rx, ry in puffs:
        pygame.draw.ellipse(raw, (138, 158, 198, clamp_byte(alpha_max * 0.58)), (px - rx * 0.78, py - ry * 0.86 - 5, rx * 1.56, ry * 1.38))
    for px, py, rx, ry in puffs:
        if rng.random() > 0.32:
            pygame.draw.ellipse(raw, (212, 228, 252, clamp_byte(alpha_max * 0.45)), (px - rx * 0.56, py - ry * 0.78 - 8, rx * 1.12, ry * 0.92))

    cw = max(1, w // CELL_W)
    ch_rows = max(1, h // CELL_H)
    small = pygame.transform.smoothscale(raw, (cw, ch_rows))

    out = pygame.Surface((w, h), pygame.SRCALPHA)
    for row in range(ch_rows):
        for col in range(cw):
            r, g, b, a = small.get_at((col, row))
            if a < 20:
                continue
            pygame.draw.rect(
                out,
                (clamp_byte(r * 0.34), clamp_byte(g * 0.36), clamp_byte(b * 0.42), clamp_byte(a * mist_scale)),
                (col * CELL_W, row * CELL_H, CELL_W, CELL_H),
            )
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            if a < 115:
                ch = "~" if (col + row) % 2 == 0 else "."
            elif lum > 0.55:
                ch = lum_char(0.55 + lum * 0.45, col * 13 + row * 29)
            else:
                ch = lum_char(0.28 + lum * 0.65, col * 11 + row * 17)
            glyph = get_glyph(ch, min(255, r * 1.32), min(255, g * 1.32), min(255, b * 1.34)).copy()
            glyph.set_alpha(clamp_byte(a * 1.08))
            out.blit(glyph, (col * CELL_W, row * CELL_H))
    return out


def draw_snow_pine(surf: pygame.Surface, cx: int, base_y: int, h: int, w: int, shade: float):
    trunk_w = max(3, int(w * 0.12))
    trunk_h = max(6, int(h * 0.14))
    pygame.draw.rect(
        surf,
        lerp_rgb((24, 18, 18), (52, 34, 24), shade),
        (cx - trunk_w // 2, base_y - trunk_h, trunk_w, trunk_h + 4),
    )

    dark_col = lerp_rgb((8, 22, 32), (18, 60, 48), shade)
    mid_col = lerp_rgb((12, 36, 46), (34, 96, 72), shade)
    snow_col = lerp_rgb((126, 152, 194), (232, 244, 255), shade)

    tiers = 5 if h > 95 else 4
    for i in range(tiers):
        f = i / max(1, tiers - 1)
        ty_bot = base_y - trunk_h * 0.5 - f * (h * 0.68)
        ty_top = ty_bot - (h * (0.34 - 0.04 * f))
        tw = w * (0.56 - 0.24 * f)
        pygame.draw.polygon(surf, dark_col, [(cx, ty_top), (cx - tw, ty_bot), (cx + tw, ty_bot)])
        pygame.draw.polygon(surf, mid_col, [(cx, ty_top), (cx + tw * 0.15, ty_bot), (cx + tw, ty_bot)])
        snow_pts = [
            (cx, ty_top),
            (cx - tw * 0.62, lerp(ty_top, ty_bot, 0.55)),
            (cx - tw * 0.20, lerp(ty_top, ty_bot, 0.44)),
            (cx + tw * 0.24, lerp(ty_top, ty_bot, 0.56)),
            (cx + tw * 0.68, lerp(ty_top, ty_bot, 0.52)),
        ]
        pygame.draw.polygon(surf, snow_col, snow_pts)


def build_bg_ascii(get_glyph) -> pygame.Surface:
    raw = pygame.Surface((WIDTH, HEIGHT))
    rng = random.Random(2026)

    for y in range(472):
        f = y / 471.0
        pygame.draw.line(raw, lerp_rgb((4, 8, 22), (34, 54, 92), f ** 1.35), (0, y), (WIDTH, y))

    for _ in range(190):
        sx, sy = rng.randrange(WIDTH), rng.randrange(360)
        v = rng.randint(120, 230)
        pygame.draw.circle(raw, (v - 8, v, min(255, v + 18)), (sx, sy), 1 if rng.random() > 0.2 else 2)

    for base_h, amp, freq, phase, shadow_c, lit_c in (
        (398, 56, 0.0052, 0.3, (22, 34, 62), (124, 146, 192)),
        (438, 38, 0.0068, 2.1, (18, 28, 52), (154, 176, 218)),
    ):
        pts = [(0, HEIGHT)]
        for x in range(0, WIDTH + 20, 16):
            ridge = (
                base_h
                - abs(math.sin(x * freq + phase)) * amp
                - math.cos(x * freq * 2.3 + phase * 1.4) * (amp * 0.34)
            )
            pts.append((x, ridge))
        pts.append((WIDTH, HEIGHT))
        pygame.draw.polygon(raw, shadow_c, pts)
        snow_line = pts[1:-1]
        for i in range(len(snow_line) - 1):
            x1, y1 = snow_line[i]
            x2, y2 = snow_line[i + 1]
            if y2 > y1 - 2.0:
                pygame.draw.polygon(raw, lit_c, [(x1, y1), (x2, y2), (x2, y2 + 18), (x1, y1 + 14)])

    pygame.draw.rect(raw, (46, 54, 78), (0, TRAIN_Y, WIDTH, 48))
    pygame.draw.rect(raw, (132, 152, 188), (0, TRAIN_Y - 2, WIDTH, 5))
    for ax in range(28, WIDTH, 76):
        pygame.draw.ellipse(raw, (20, 28, 50), (ax - 24, TRAIN_Y + 14, 48, 46))
        pygame.draw.rect(raw, (72, 84, 114), (ax - 38, TRAIN_Y + 6, 14, 42))

    for hill_y, amp, phase, col in (
        (468, 18, 0.4, (44, 64, 98)),
        (506, 22, 2.0, (80, 106, 148)),
        (554, 16, 4.1, (132, 158, 198)),
        (606, 12, 1.2, (172, 196, 232)),
    ):
        pts = [(0, HEIGHT)]
        for x in range(0, WIDTH + 20, 20):
            pts.append((x, hill_y + math.sin(x * 0.0046 + phase) * amp + math.cos(x * 0.011 + phase) * 5.0))
        pts.append((WIDTH, HEIGHT))
        pygame.draw.polygon(raw, col, pts)

    for path_x0, path_x1, path_fn in ((208, 560, left_path_y), (1144, 728, right_path_y)):
        steps = 26
        pts_p = [(lerp(path_x0, path_x1, i / (steps - 1)), path_fn(lerp(path_x0, path_x1, i / (steps - 1)))) for i in range(steps)]
        for i in range(len(pts_p) - 1):
            p1, p2 = pts_p[i], pts_p[i + 1]
            w_half = lerp(14, 34, i / len(pts_p))
            pygame.draw.polygon(
                raw,
                (206, 222, 246),
                [(p1[0], p1[1] - w_half * 0.4), (p2[0], p2[1] - w_half * 0.4), (p2[0], p2[1] + w_half), (p1[0], p1[1] + w_half)],
            )

    for x in range(12, WIDTH, 26):
        by = int(474 + math.sin(x * 0.0046 + 0.4) * 16 + rng.randint(-6, 8))
        draw_snow_pine(raw, x + rng.randint(-6, 6), by, rng.randint(36, 58), rng.randint(22, 34), 0.25)

    for fx, fy, fh, fw, sh in (
        (36, 540, 134, 76, 0.55), (96, 534, 122, 70, 0.52), (168, 520, 104, 60, 0.45),
        (286, 526, 108, 58, 0.52), (446, 536, 104, 54, 0.58),
        (838, 534, 106, 58, 0.62), (998, 530, 118, 64, 0.68), (1052, 522, 108, 58, 0.66),
        (1224, 536, 136, 76, 0.74), (1256, 548, 128, 70, 0.72),
    ):
        draw_snow_pine(raw, fx, fy, fh, fw, sh)

    for fx, fy, fh, fw, sh in ((26, 644, 198, 108, 0.85), (1252, 650, 206, 112, 0.88)):
        draw_snow_pine(raw, fx, fy, fh, fw, sh)

    # Distant Cozy Cottage 3 on right ridge
    c3x, c3y = CABIN3_X, CABIN3_Y
    pygame.draw.rect(raw, (86, 54, 38), (c3x - 24, c3y - 20, 48, 24))
    pygame.draw.rect(raw, (104, 92, 102), (c3x + 12, c3y - 40, 8, 18))
    pygame.draw.polygon(raw, (62, 38, 30), [(c3x - 30, c3y - 18), (c3x, c3y - 42), (c3x + 30, c3y - 18)])
    pygame.draw.polygon(raw, (226, 238, 254), [(c3x - 32, c3y - 18), (c3x, c3y - 44), (c3x + 32, c3y - 18), (c3x + 26, c3y - 14), (c3x, c3y - 34), (c3x - 26, c3y - 14)])
    pygame.draw.rect(raw, (255, 204, 96), (c3x - 16, c3y - 14, 12, 10))
    pygame.draw.rect(raw, (255, 204, 96), (c3x + 6, c3y - 14, 12, 10))

    # Spinning Alpine Windmill Tower
    wx, wy = WINDMILL_X, WINDMILL_Y
    pygame.draw.polygon(raw, (108, 74, 52), [(wx - 22, wy + 2), (wx - 13, wy - 56), (wx + 13, wy - 56), (wx + 22, wy + 2)])
    pygame.draw.polygon(raw, (72, 46, 34), [(wx - 18, wy - 54), (wx, wy - 74), (wx + 18, wy - 54)])
    pygame.draw.polygon(raw, (228, 240, 254), [(wx - 19, wy - 54), (wx, wy - 76), (wx + 19, wy - 54), (wx + 14, wy - 50), (wx, wy - 66), (wx - 14, wy - 50)])
    pygame.draw.rect(raw, (255, 206, 98), (wx - 5, wy - 36, 10, 12))
    pygame.draw.rect(raw, (58, 34, 22), (wx - 7, wy - 16, 14, 18))

    # Main Log Cabin 1 (slightly taller door nicely frames 6-row villagers)
    cx, cy = CABIN1_X, CABIN1_Y
    pygame.draw.ellipse(raw, (240, 202, 142), (cx - 28, cy + 4, 132, 38))
    pygame.draw.rect(raw, (104, 92, 104), (cx + 62, cy - 118, 22, 48))
    pygame.draw.rect(raw, (232, 242, 255), (cx + 60, cy - 122, 26, 8))
    pygame.draw.rect(raw, (102, 60, 38), (cx - 42, cy - 58, 136, 66))
    for ly in range(cy - 52, cy + 8, 9):
        pygame.draw.line(raw, (68, 38, 24), (cx - 42, ly), (cx + 94, ly), 2)
    pygame.draw.polygon(raw, (58, 36, 30), [(cx - 58, cy - 54), (cx + 26, cy - 112), (cx + 110, cy - 54)])
    pygame.draw.polygon(raw, (238, 246, 255), [(cx - 60, cy - 54), (cx + 26, cy - 116), (cx + 112, cy - 54), (cx + 98, cy - 46), (cx + 26, cy - 96), (cx - 46, cy - 46)])
    for win_x in (cx - 28, cx + 48):
        pygame.draw.rect(raw, (255, 208, 98), (win_x, cy - 40, 28, 26), border_radius=2)
    pygame.draw.rect(raw, (64, 34, 20), (cx + 14, cy - 44, 26, 52))
    pygame.draw.circle(raw, (34, 148, 64), (cx + 27, cy - 26), 7, 2)
    pygame.draw.circle(raw, (245, 48, 56), (cx + 27, cy - 32), 2)

    # Village Bakery
    c2x, c2y = BAKERY_X, BAKERY_Y
    pygame.draw.ellipse(raw, (238, 202, 148), (c2x - 62, c2y + 2, 128, 38))
    pygame.draw.rect(raw, (104, 92, 104), (c2x + 28, c2y - 96, 14, 34))
    pygame.draw.rect(raw, (232, 242, 255), (c2x + 26, c2y - 100, 18, 6))
    pygame.draw.rect(raw, (124, 76, 48), (c2x - 48, c2y - 50, 96, 54))
    for ly in range(c2y - 44, c2y + 4, 9):
        pygame.draw.line(raw, (78, 44, 26), (c2x - 48, ly), (c2x + 48, ly), 2)
    pygame.draw.polygon(raw, (62, 36, 28), [(c2x - 60, c2y - 46), (c2x, c2y - 94), (c2x + 60, c2y - 46)])
    pygame.draw.polygon(raw, (238, 246, 255), [(c2x - 62, c2y - 46), (c2x, c2y - 97), (c2x + 62, c2y - 46), (c2x + 52, c2y - 40), (c2x, c2y - 82), (c2x - 52, c2y - 40)])
    pygame.draw.rect(raw, (255, 224, 128), (c2x - 36, c2y - 34, 72, 26), border_radius=2)
    pygame.draw.rect(raw, (88, 52, 30), (c2x - 40, c2y - 8, 80, 12))

    # Snowman body
    sx, sy = SNOWMAN_X, SNOWMAN_Y
    pygame.draw.ellipse(raw, (132, 154, 192), (sx - 28, sy - 6, 56, 14))
    pygame.draw.circle(raw, (238, 246, 255), (sx, sy - 22), 24)
    pygame.draw.circle(raw, (246, 250, 255), (sx, sy - 54), 17)
    pygame.draw.circle(raw, (252, 254, 255), (sx, sy - 78), 12)
    pygame.draw.line(raw, (88, 56, 36), (sx - 15, sy - 54), (sx - 36, sy - 70), 3)
    pygame.draw.rect(raw, (230, 42, 52), (sx - 14, sy - 69, 28, 6), border_radius=3)
    pygame.draw.rect(raw, (28, 30, 42), (sx - 15, sy - 89, 30, 4))
    pygame.draw.rect(raw, (28, 30, 42), (sx - 9, sy - 108, 18, 20))
    pygame.draw.rect(raw, (230, 42, 52), (sx - 9, sy - 93, 18, 4))
    pygame.draw.polygon(raw, (255, 142, 36), [(sx, sy - 78), (sx + 14, sy - 75), (sx, sy - 72)])

    # Split-rail wooden fence & lamppost poles
    for x in (316, 362, 408, 868, 916, 964, 1012):
        fy = int(588 + math.sin(x * 0.008) * 10)
        pygame.draw.rect(raw, (92, 60, 40), (x - 4, fy - 24, 8, 28))
        pygame.draw.rect(raw, (232, 242, 255), (x - 5, fy - 26, 10, 5), border_radius=2)
    for x1, x2 in ((316, 362), (362, 408), (868, 916), (916, 964), (964, 1012)):
        y1 = int(588 + math.sin(x1 * 0.008) * 10)
        y2 = int(588 + math.sin(x2 * 0.008) * 10)
        pygame.draw.line(raw, (108, 72, 48), (x1, y1 - 15), (x2, y2 - 15), 4)
        pygame.draw.line(raw, (108, 72, 48), (x1, y1 - 7), (x2, y2 - 7), 4)

    for lx, ly in ((334, 588), (434, 624), (846, 624), (976, 594)):
        pygame.draw.rect(raw, (46, 50, 62), (lx - 2, ly - 62, 5, 64))
        pygame.draw.line(raw, (46, 50, 62), (lx, ly - 62), (lx + 10, ly - 62), 3)

    pygame.draw.ellipse(raw, (96, 102, 118), (CAMPFIRE_X - 18, CAMPFIRE_Y - 5, 36, 12))
    pygame.draw.line(raw, (96, 54, 30), (CAMPFIRE_X - 12, CAMPFIRE_Y), (CAMPFIRE_X + 12, CAMPFIRE_Y - 6), 5)
    pygame.draw.line(raw, (112, 64, 34), (CAMPFIRE_X - 12, CAMPFIRE_Y - 6), (CAMPFIRE_X + 12, CAMPFIRE_Y), 5)

    small = pygame.transform.smoothscale(raw, (COLS, ROWS))
    ascii_bg = pygame.Surface((WIDTH, HEIGHT))
    ascii_bg.fill((2, 4, 12))

    for row in range(ROWS):
        py = row * CELL_H
        for col in range(COLS):
            r, g, b, _ = small.get_at((col, row))
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            bg_tint = (clamp_byte(r * 0.24), clamp_byte(g * 0.26), clamp_byte(b * 0.30))
            if lum > 0.05:
                pygame.draw.rect(ascii_bg, bg_tint, (col * CELL_W, py, CELL_W, CELL_H))
            if lum < 0.032:
                continue
            lum_g = min(1.0, (lum ** 0.86) * 1.18)
            ch = lum_char(lum_g, col * 17 + row * 31)
            ascii_bg.blit(get_glyph(ch, min(255, r * 1.32), min(255, g * 1.32), min(255, b * 1.34)), (col * CELL_W, py))

    for oy in (540, 552):
        ascii_bg.blit(get_glyph("o", 24, 26, 36), ((SNOWMAN_X // CELL_W) * CELL_W, (oy // CELL_H) * CELL_H))
    return ascii_bg


def draw_reindeer_raw(surf: pygame.Surface, x: float, y: float, phase: float, is_lead: bool):
    bob = math.sin(phase) * 4.5
    ry = y + bob
    leg_angles = (
        math.sin(phase) * 0.72,
        math.sin(phase + 0.55) * 0.65,
        math.sin(phase + math.pi) * 0.72,
        math.sin(phase + math.pi + 0.55) * 0.65,
    )
    for hx, hy, ang, col in (
        (x + 12, ry + 6, leg_angles[0], (148, 92, 56)),
        (x + 8, ry + 7, leg_angles[1], (182, 118, 72)),
        (x - 14, ry + 6, leg_angles[2], (148, 92, 56)),
        (x - 10, ry + 7, leg_angles[3], (182, 118, 72)),
    ):
        kx = hx + math.sin(ang) * 14.0
        ky = hy + math.cos(ang) * 14.0
        fx = kx + math.sin(ang - 0.35) * 13.0
        fy = ky + math.cos(ang - 0.35) * 13.0
        pygame.draw.line(surf, (*col, 255), (hx, hy), (kx, ky), 5)
        pygame.draw.line(surf, (*col, 255), (kx, ky), (fx, fy), 4)

    body_col = (192, 126, 76, 255)
    pygame.draw.ellipse(surf, body_col, (x - 21, ry - 10, 42, 22))
    pygame.draw.ellipse(surf, (232, 186, 134, 255), (x - 12, ry + 2, 24, 9))
    pygame.draw.circle(surf, (250, 246, 238, 255), (int(x - 21), int(ry - 2)), 5)

    neck_pts = [(x + 8, ry - 5), (x + 22, ry - 23), (x + 30, ry - 18), (x + 17, ry + 5)]
    pygame.draw.polygon(surf, body_col, neck_pts)
    pygame.draw.ellipse(surf, body_col, (x + 19, ry - 30, 22, 13))
    pygame.draw.ellipse(surf, (214, 146, 92, 255), (x + 31, ry - 27, 13, 9))
    pygame.draw.polygon(surf, body_col, [(x + 22, ry - 29), (x + 15, ry - 38), (x + 26, ry - 31)])
    pygame.draw.line(surf, (242, 48, 58, 255), (x + 10, ry + 5), (x + 21, ry - 12), 4)
    ant_c = (242, 220, 174, 255)
    pygame.draw.line(surf, ant_c, (x + 24, ry - 29), (x + 18, ry - 50), 4)
    pygame.draw.line(surf, ant_c, (x + 20, ry - 41), (x + 11, ry - 47), 3)
    pygame.draw.line(surf, ant_c, (x + 28, ry - 28), (x + 33, ry - 48), 4)
    pygame.draw.line(surf, ant_c, (x + 31, ry - 39), (x + 41, ry - 45), 3)
    if is_lead:
        pygame.draw.circle(surf, (255, 62, 68, 255), (int(x + 43), int(ry - 22)), 6)


def render_santa_ascii(santa_raw, santa_surf, get_glyph, t, rudolph_glow, sleigh_glow):
    santa_raw.fill((0, 0, 0, 0))
    santa_surf.fill((0, 0, 0, 0))
    ox, oy = SANTA_OX, SANTA_OY

    reindeer_xs = (ox + 128, ox + 206, ox + 284, ox + 362)
    for idx, rx in enumerate(reindeer_xs):
        ry_off = math.sin(idx * 1.1) * 6.0 - 4.0
        draw_reindeer_raw(santa_raw, rx, oy + ry_off, t * 9.8 + idx * 1.25, idx == 3)
        harness_y = oy + ry_off - 4.0 + math.sin(t * 9.8 + idx * 1.25) * 3.5
        pygame.draw.line(santa_raw, (255, 224, 112, 255), (ox + 28, oy - 10), (rx + 12, harness_y), 3)

    pygame.draw.ellipse(santa_raw, (176, 128, 78, 255), (ox - 60, oy - 40, 48, 38))
    pygame.draw.rect(santa_raw, (255, 58, 72, 255), (ox - 50, oy - 48, 18, 16))
    pygame.draw.rect(santa_raw, (255, 224, 82, 255), (ox - 43, oy - 48, 4, 16))
    pygame.draw.rect(santa_raw, (68, 184, 255, 255), (ox - 30, oy - 46, 15, 16))

    pygame.draw.ellipse(santa_raw, (242, 34, 48, 255), (ox - 24, oy - 36, 42, 36))
    pygame.draw.rect(santa_raw, (32, 30, 38, 255), (ox - 19, oy - 15, 32, 6))
    pygame.draw.rect(santa_raw, (255, 226, 86, 255), (ox - 4, oy - 17, 10, 9))
    pygame.draw.circle(santa_raw, (255, 214, 184, 255), (ox - 2, oy - 44), 12)
    pygame.draw.circle(santa_raw, (252, 252, 255, 255), (ox - 1, oy - 35), 11)
    pygame.draw.circle(santa_raw, (252, 252, 255, 255), (ox + 7, oy - 37), 6)
    pom_bob = math.sin(t * 7.5) * 3.0
    pygame.draw.polygon(santa_raw, (242, 34, 48, 255), [(ox - 15, oy - 50), (ox + 11, oy - 50), (ox - 24, oy - 66 + pom_bob)])
    pygame.draw.ellipse(santa_raw, (255, 255, 255, 255), (ox - 16, oy - 55, 30, 10))
    pygame.draw.circle(santa_raw, (255, 255, 255, 255), (int(ox - 25), int(oy - 65 + pom_bob)), 6)
    pygame.draw.line(santa_raw, (242, 34, 48, 255), (ox + 8, oy - 24), (ox + 28, oy - 10), 8)
    wave_ang = math.sin(t * 6.5) * 0.45
    wx = ox - 16 - math.sin(wave_ang) * 16
    wy = oy - 56 + math.cos(wave_ang) * 5
    pygame.draw.line(santa_raw, (228, 30, 44, 255), (ox - 12, oy - 26), (wx, wy), 8)
    pygame.draw.circle(santa_raw, (255, 255, 255, 255), (int(wx), int(wy)), 5)

    body_pts = [
        (ox - 70, oy - 36), (ox - 56, oy - 26), (ox - 16, oy - 16), (ox + 18, oy - 14),
        (ox + 46, oy - 30), (ox + 58, oy - 22), (ox + 48, oy + 11), (ox - 60, oy + 13),
    ]
    pygame.draw.polygon(santa_raw, (226, 26, 44, 255), body_pts)
    pygame.draw.lines(santa_raw, (255, 224, 88, 255), False, body_pts[:6], 4)
    runner_pts = [
        (ox - 76, oy + 19), (ox - 52, oy + 21), (ox + 50, oy + 21),
        (ox + 70, oy + 14), (ox + 80, oy + 2), (ox + 76, oy - 9),
    ]
    pygame.draw.lines(santa_raw, (255, 226, 98, 255), False, runner_pts, 5)
    pygame.draw.line(santa_raw, (242, 186, 56, 255), (ox - 36, oy + 12), (ox - 36, oy + 21), 4)
    pygame.draw.line(santa_raw, (242, 186, 56, 255), (ox + 24, oy + 10), (ox + 24, oy + 21), 4)

    small = pygame.transform.smoothscale(santa_raw, (SANTA_COLS, SANTA_ROWS))
    for sr in range(SANTA_ROWS):
        py = sr * CELL_H
        for sc in range(SANTA_COLS):
            r, g, b, a = small.get_at((sc, sr))
            if a < 36:
                continue
            boost = min(2.4, 255.0 / max(95.0, float(a))) * 1.18
            rr, gg, bb = min(255.0, r * boost), min(255.0, g * boost), min(255.0, b * boost)
            lum = (0.299 * rr + 0.587 * gg + 0.114 * bb) / 255.0
            santa_surf.blit(get_glyph(lum_char(0.45 + 0.55 * lum, sc * 19 + sr * 11), rr, gg, bb), (sc * CELL_W, py))

    lead_bob = math.sin(t * 9.8 + 3 * 1.25) * 4.5 + math.sin(3 * 1.1) * 6.0 - 4.0
    nx, ny = int(ox + 362 + 43), int(oy + lead_bob - 22)
    santa_surf.blit(rudolph_glow, (nx - rudolph_glow.get_width() // 2, ny - rudolph_glow.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
    santa_surf.blit(get_glyph("@", 255, 86, 86), ((nx // CELL_W) * CELL_W, (ny // CELL_H) * CELL_H))

    lx, ly = int(ox + 56), int(oy - 16)
    santa_surf.blit(sleigh_glow, (lx - sleigh_glow.get_width() // 2, ly - sleigh_glow.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
    santa_surf.blit(get_glyph("@", 255, 244, 158), ((lx // CELL_W) * CELL_W, (ly // CELL_H) * CELL_H))


def render_polar_express(train_surf: pygame.Surface, get_glyph, head_x: float, t: float, beam_glow: pygame.Surface):
    train_surf.fill((0, 0, 0, 0))
    r_rail = TRAIN_Y // CELL_H

    def put_t(col: int, row: int, ch: str, r: float, g: float, b: float):
        if 0 <= col < COLS and 0 <= row < ROWS:
            train_surf.blit(get_glyph(ch, r, g, b), (col * CELL_W, row * CELL_H))

    hc = int(head_x // CELL_W)
    bx_px = int((hc + 2) * CELL_W)
    by_px = int((r_rail - 1) * CELL_H)
    train_surf.blit(beam_glow, (bx_px - beam_glow.get_width() // 4, by_px - beam_glow.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
    for d in range(1, 13):
        fade = (1.0 - d / 13.0) ** 1.4
        ch = "=" if d < 4 else ("-" if d < 8 else ".")
        put_t(hc + d, r_rail - 2, ch, 255 * fade, 232 * fade, 142 * fade)
        if d > 2:
            put_t(hc + d, r_rail - 1, "-" if d < 7 else ".", 255 * fade * 0.85, 224 * fade * 0.85, 132 * fade * 0.85)

    wheel_ch = "o" if int(t * 9) % 2 == 0 else "O"
    put_t(hc, r_rail - 1, ">", 224, 58, 62)
    put_t(hc - 1, r_rail - 2, "#", 255, 240, 152)
    put_t(hc - 2, r_rail - 3, "H", 168, 178, 198)
    for dc in range(-6, 0):
        put_t(hc + dc, r_rail - 2, "#", 48, 56, 72)
        put_t(hc + dc, r_rail - 1, "=" if dc % 2 else "#", 196, 42, 48)
    for dc in range(-8, -5):
        put_t(hc + dc, r_rail - 3, "_", 226, 236, 252)
        put_t(hc + dc, r_rail - 2, "#" if dc == -8 else "O", 255 if dc > -8 else 52, 214 if dc > -8 else 60, 96 if dc > -8 else 78)
        put_t(hc + dc, r_rail - 1, "#", 196, 42, 48)
    for dc in (-7, -5, -3, -1):
        put_t(hc + dc, r_rail, wheel_ch, 212, 182, 92)

    for car in range(4):
        c_right = hc - 10 - car * 11
        put_t(c_right + 1, r_rail - 1, "-", 186, 156, 86)
        car_body = (196, 38, 48) if car % 2 == 0 else (34, 128, 76)
        for dc in range(9):
            cc = c_right - dc
            put_t(cc, r_rail - 3, "_", 228, 238, 252)
            if dc in (1, 3, 5, 7):
                glow = 0.85 + 0.15 * math.sin(t * 3.0 + car + dc)
                put_t(cc, r_rail - 2, "O", 255 * glow, 224 * glow, 118 * glow)
            else:
                put_t(cc, r_rail - 2, "#", *car_body)
            put_t(cc, r_rail - 1, "=", 242, 198, 78) if dc % 4 == 0 else put_t(cc, r_rail - 1, "#", *car_body)
        put_t(c_right - 1, r_rail, wheel_ch, 204, 178, 96)
        put_t(c_right - 7, r_rail, wheel_ch, 204, 178, 96)


# ---- CRISP FULL-SIZED ASCII PEOPLE (soft cell backings + grounded shadows!) ----

def _bg_of(col, mult: float = 0.44, alpha: int = 214):
    return (clamp_byte(col[0] * mult), clamp_byte(col[1] * mult), clamp_byte(col[2] * mult), alpha)


def _put_char_cell(surf: pygame.Surface, get_glyph, cc: int, rr: int, ch: str, fg, bg_rgba):
    if 0 <= cc < COLS and 0 <= rr < ROWS:
        px, py = cc * CELL_W, rr * CELL_H
        pygame.draw.rect(surf, bg_rgba, (px, py, CELL_W, CELL_H))
        surf.blit(get_glyph(ch, fg[0], fg[1], fg[2]), (px, py))


def draw_villager_hd(
    people_surf: pygame.Surface,
    put_bloom,
    get_glyph,
    x: float,
    foot_y: float,
    coat_col,
    hat_col,
    scarf_col,
    walk_phase: float,
    facing: int,
    walking: bool,
    prop: str,
    t: float,
):
    """Unmistakable 3-col wide × 6-row tall (~22×48 px) winter villager."""
    bob = abs(math.sin(walk_phase)) * 2.5 if walking else 0.0
    cc = int(x // CELL_W)
    rf = int((foot_y - bob) // CELL_H)

    # Contact shadow oval in snow
    pygame.draw.ellipse(people_surf, (22, 32, 54, 88), (int(x - 13), int(foot_y + 1), 26, 7))

    coat_bg = _bg_of(coat_col, 0.42, 222)
    coat_dk = lerp_rgb(coat_col, (0, 0, 0), 0.25)
    hat_bg = _bg_of(hat_col, 0.48, 222)
    scarf_bg = _bg_of(scarf_col, 0.45, 218)
    skin_fg = (255, 218, 188)
    skin_bg = (146, 102, 78, 226)
    boot_fg = (52, 38, 34)
    boot_bg = (28, 20, 20, 232)

    def put_p(dx: int, dy: int, ch: str, fg, bg):
        _put_char_cell(people_surf, get_glyph, cc + dx * facing, rf + dy, ch, fg, bg)

    # 1. Boots & striding legs (2 rows)
    if walking:
        s = math.sin(walk_phase)
        if s > 0.22:
            put_p(-1, 0, "\\", boot_fg, boot_bg)
            put_p(1, 0, "/", boot_fg, boot_bg)
            put_p(-1, -1, "\\", coat_dk, coat_bg)
            put_p(0, -1, "#", coat_col, coat_bg)
            put_p(1, -1, "/", coat_dk, coat_bg)
        elif s < -0.22:
            put_p(-1, 0, "/", boot_fg, boot_bg)
            put_p(1, 0, "\\", boot_fg, boot_bg)
            put_p(-1, -1, "/", coat_dk, coat_bg)
            put_p(0, -1, "#", coat_col, coat_bg)
            put_p(1, -1, "\\", coat_dk, coat_bg)
        else:
            put_p(0, 0, "H", boot_fg, boot_bg)
            put_p(-1, -1, "#", coat_dk, coat_bg)
            put_p(0, -1, "#", coat_col, coat_bg)
            put_p(1, -1, "#", coat_dk, coat_bg)
    else:
        put_p(-1, 0, "#", boot_fg, boot_bg)
        put_p(1, 0, "#", boot_fg, boot_bg)
        put_p(-1, -1, "#", coat_dk, coat_bg)
        put_p(0, -1, "#", coat_col, coat_bg)
        put_p(1, -1, "#", coat_dk, coat_bg)

    # 2. Broad winter coat torso + center zipper/buttons (row -2)
    put_p(-1, -2, "#", coat_dk, coat_bg)
    put_p(0, -2, ":", (248, 240, 218), coat_bg)
    put_p(1, -2, "#", coat_dk, coat_bg)

    # 3. Shoulders, bright scarf wrap & trailing scarf tail (row -3)
    put_p(-2, -3, "~", scarf_col, scarf_bg)
    put_p(-1, -3, "=", scarf_col, scarf_bg)
    put_p(0, -3, "=", scarf_col, scarf_bg)
    put_p(1, -3, "=", scarf_col, scarf_bg)

    # 4. Head / smiling profile & dark eye (row -4)
    put_p(-1, -4, "(", coat_dk, hat_bg)
    put_p(0, -4, "o", skin_fg, skin_bg)
    put_p(1, -4, "o" if facing > 0 else "o", (26, 22, 28), skin_bg)

    # 5. Knit winter beanie & fluffy white pom-pom (row -5)
    put_p(-1, -5, "/", hat_col, hat_bg)
    put_p(0, -5, "^", (250, 252, 255), hat_bg)
    put_p(1, -5, "\\", hat_col, hat_bg)

    # 6. Animated arms & handheld props (glowing items ALSO bloom on dyn_surf!)
    if prop == "lantern":
        put_p(2, -2, "-", coat_col, coat_bg)
        sway_dy = 0 if math.sin(t * 5.0) > -0.3 else 1
        put_p(3, -2 + sway_dy, "@", (255, 236, 122), (168, 118, 24, 220))
        put_bloom(cc + 3 * facing, rf - 2 + sway_dy, 268.0, "@", 255, 236, 122)
    elif prop == "gift":
        # Dainty compact gift box carried in front
        put_p(2, -2, "#", (238, 52, 66), (132, 26, 36, 222))
        put_p(2, -3, "*", (255, 226, 94), (132, 96, 20, 198))
    elif prop == "bag":
        # Warm golden bakery bag & bread loaf peeking out
        put_p(2, -2, "b", (236, 178, 96), (132, 86, 38, 222))
        put_p(2, -3, "o", (255, 224, 128), (138, 98, 42, 206))
    elif prop == "wave":
        w_up = math.sin(t * 6.5) > 0
        put_p(2, -3, "/" if facing > 0 else "\\", coat_col, coat_bg)
        put_p(2 if not w_up else 3, -4, "o" if w_up else "|", skin_fg, skin_bg)
    elif prop == "warm":
        put_p(2, -2, "=", coat_col, coat_bg)
        put_p(3, -2, "o", skin_fg, skin_bg)
    elif prop == "pay":
        put_p(2, -2, "-", coat_col, coat_bg)
        put_p(3, -3, "$", (255, 232, 92), (146, 108, 18, 212))
        put_bloom(cc + 3 * facing, rf - 3, 268.0, "$", 255, 236, 104)


def draw_thrower_hd(
    people_surf: pygame.Surface,
    get_glyph,
    x: float,
    foot_y: float,
    facing: int,
    coat_col,
    hat_col,
    scarf_col,
    state: str,
    duck: float,
):
    """Full-sized 6-row snowball fighter with crouch/scoop, wind-up, throw, and duck poses."""
    cc = int(x // CELL_W)
    rf = int(foot_y // CELL_H)
    pygame.draw.ellipse(people_surf, (22, 32, 54, 88), (int(x - 14), int(foot_y + 1), 28, 7))

    coat_bg = _bg_of(coat_col, 0.44, 222)
    coat_dk = lerp_rgb(coat_col, (0, 0, 0), 0.25)
    hat_bg = _bg_of(hat_col, 0.48, 222)
    scarf_bg = _bg_of(scarf_col, 0.45, 218)
    skin_fg = (255, 218, 188)
    skin_bg = (146, 102, 78, 226)
    boot_fg = (52, 38, 34)
    boot_bg = (28, 20, 20, 232)

    def put_p(dx: int, dy: int, ch: str, fg, bg):
        _put_char_cell(people_surf, get_glyph, cc + dx * facing, rf + dy, ch, fg, bg)

    if state == "scoop" or duck > 0.35:
        # Crouched 4-row-tall defensive/scooping stance
        put_p(-1, 0, "=", boot_fg, boot_bg)
        put_p(1, 0, "=", boot_fg, boot_bg)
        put_p(-1, -1, "#", coat_dk, coat_bg)
        put_p(0, -1, "v" if duck > 0.35 else "A", coat_col, coat_bg)
        put_p(1, -1, "#", coat_dk, coat_bg)
        put_p(0, -2, "=", scarf_col, scarf_bg)
        put_p(1, -2, "o", skin_fg, skin_bg)
        put_p(1, -3, "^", hat_col, hat_bg)
        if state == "scoop":
            put_p(2, -1, "-", coat_col, coat_bg)
            put_p(3, 0, "o", (232, 250, 255), (120, 168, 212, 224))
        elif duck > 0.50:
            put_p(0, -4, "!", (255, 236, 118), (112, 78, 20, 200))
        return

    # Standing braced 6-row throwing stance
    put_p(-1, 0, "/", boot_fg, boot_bg)
    put_p(1, 0, "\\", boot_fg, boot_bg)
    put_p(-1, -1, "#", coat_dk, coat_bg)
    put_p(0, -1, "#", coat_col, coat_bg)
    put_p(1, -1, "#", coat_dk, coat_bg)
    put_p(-1, -2, "#", coat_dk, coat_bg)
    put_p(0, -2, ":", (248, 240, 218), coat_bg)
    put_p(1, -2, "#", coat_dk, coat_bg)
    put_p(-2, -3, "~", scarf_col, scarf_bg)
    put_p(-1, -3, "=", scarf_col, scarf_bg)
    put_p(0, -3, "=", scarf_col, scarf_bg)
    put_p(1, -3, "=", scarf_col, scarf_bg)
    put_p(-1, -4, "(", coat_dk, hat_bg)
    put_p(0, -4, "o", skin_fg, skin_bg)
    put_p(1, -4, "o", (26, 22, 28), skin_bg)
    put_p(-1, -5, "/", hat_col, hat_bg)
    put_p(0, -5, "^", (250, 252, 255), hat_bg)
    put_p(1, -5, "\\", hat_col, hat_bg)

    if state == "windup":
        put_p(-2, -4, "\\" if facing > 0 else "/", coat_col, coat_bg)
        put_p(-3, -4, "o", (232, 250, 255), (120, 168, 212, 224))
    elif state == "throw":
        put_p(2, -3, "/", coat_col, coat_bg)
        put_p(3, -3, "-", (232, 250, 255), (120, 168, 212, 168))
    else:
        put_p(2, -2, "-", coat_col, coat_bg)


def draw_running_kid_hd(
    people_surf: pygame.Surface,
    get_glyph,
    x: float,
    foot_y: float,
    facing: int,
    jacket_col,
    hat_col,
    scarf_col,
    stride_phase: float,
    hop_y: float,
    laughing: bool,
):
    """Energetic 3-col wide × 5-row tall (~20×40 px) kid running & playing tag."""
    cc = int(x // CELL_W)
    rf = int((foot_y - hop_y) // CELL_H)
    pygame.draw.ellipse(people_surf, (22, 32, 54, 72), (int(x - 11), int(foot_y + 1), 22, 6))

    s = math.sin(stride_phase)
    j_bg = _bg_of(jacket_col, 0.44, 222)
    h_bg = _bg_of(hat_col, 0.48, 222)
    sc_bg = _bg_of(scarf_col, 0.45, 216)
    skin_fg = (255, 222, 194)
    skin_bg = (146, 102, 78, 226)
    boot_fg = (48, 38, 36)
    boot_bg = (28, 20, 20, 230)

    def put_p(dx: int, dy: int, ch: str, fg, bg):
        _put_char_cell(people_surf, get_glyph, cc + dx * facing, rf + dy, ch, fg, bg)

    # Wide running stride legs
    if s > 0.2:
        put_p(-2, 0, "\\", boot_fg, boot_bg)
        put_p(1, 0, "/", boot_fg, boot_bg)
    elif s < -0.2:
        put_p(-1, 0, "/", boot_fg, boot_bg)
        put_p(2, 0, "\\", boot_fg, boot_bg)
    else:
        put_p(0, 0, "H", boot_fg, boot_bg)

    # Puffy winter jacket leaning forward
    put_p(-1, -1, "#", jacket_col, j_bg)
    put_p(0, -1, "A", (248, 248, 255), j_bg)
    put_p(1, -1, "#", jacket_col, j_bg)
    # Trailing scarf & pumping arm
    put_p(-2, -2, "~", scarf_col, sc_bg)
    put_p(-1, -2, "=", scarf_col, sc_bg)
    put_p(0, -2, "=", scarf_col, sc_bg)
    put_p(1, -2, "=", scarf_col, sc_bg)
    put_p(2, -2, "/" if s > 0 else "-", jacket_col, j_bg)
    # Head & bobbing pom-pom hat
    put_p(-1, -3, "(", jacket_col, h_bg)
    put_p(0, -3, "o", skin_fg, skin_bg)
    put_p(1, -3, "o", (26, 22, 28), skin_bg)
    put_p(0, -4, "^", (250, 252, 255), h_bg)
    put_p(-1, -4, "/", hat_col, h_bg)
    if laughing:
        put_p(2, -4, "!", (255, 236, 122), (108, 76, 18, 188))


def render_big_fox(
    surf: pygame.Surface,
    get_glyph,
    cx: float,
    foot_y: float,
    facing: int,
    walk_phase: float,
    moving: bool,
    hop_y: float,
    t: float,
):
    """Unmistakable large pure-ASCII red fox (~15 cols × 6 rows)."""
    surf.fill((0, 0, 0, 0))
    c_mid = int(cx // CELL_W)
    r_foot = int((foot_y - hop_y) // CELL_H)
    pygame.draw.ellipse(surf, (24, 34, 58, 92), (int(cx - 34), int(foot_y + 2), 68, 10))

    OR_B, OR_D, OR_L = (255, 118, 30), (212, 74, 20), (255, 152, 56)
    WH_T, WH_S, DARK = (252, 253, 255), (214, 224, 238), (26, 20, 26)
    BG_OR, BG_OD = (118, 38, 10, 212), (86, 26, 8, 212)
    BG_WH, BG_DK, BG_EYE = (146, 158, 182, 214), (28, 20, 26, 228), (242, 226, 208, 232)

    def flip_ch(ch: str) -> str:
        return ch if facing >= 0 else {"/": "\\", "\\": "/", "<": ">", ">": "<", "(": ")", ")": "("}.get(ch, ch)

    def put_f(dx: int, dy: int, ch: str, fg, bg_rgba):
        _put_char_cell(surf, get_glyph, c_mid + dx * facing, r_foot + dy, flip_ch(ch), fg, bg_rgba)

    tail_up = (math.sin(t * 6.8) > 0.35) if not moving else (math.sin(walk_phase * 0.5) > 0.45)
    if tail_up:
        tail_cells = (
            (-7, -6, "*", WH_T, BG_WH),
            (-8, -5, "(", WH_T, BG_WH), (-7, -5, "@", WH_T, BG_WH), (-6, -5, "#", WH_T, BG_WH),
            (-7, -4, "@", WH_T, BG_WH), (-6, -4, "%", WH_S, BG_WH), (-5, -4, "#", OR_B, BG_OR),
            (-6, -3, "\\", OR_D, BG_OD), (-5, -3, "#", OR_B, BG_OR), (-4, -3, "#", OR_B, BG_OR),
            (-5, -2, "#", OR_D, BG_OD), (-4, -2, "#", OR_B, BG_OR),
        )
    else:
        tail_cells = (
            (-7, -5, "(", WH_T, BG_WH), (-6, -5, "@", WH_T, BG_WH),
            (-8, -4, "(", WH_T, BG_WH), (-7, -4, "@", WH_T, BG_WH), (-6, -4, "#", WH_T, BG_WH), (-5, -4, "#", OR_B, BG_OR),
            (-7, -3, "%", WH_S, BG_WH), (-6, -3, "#", OR_B, BG_OR), (-5, -3, "#", OR_B, BG_OR), (-4, -3, "#", OR_B, BG_OR),
            (-5, -2, "#", OR_D, BG_OD), (-4, -2, "#", OR_B, BG_OR),
        )
    for dx, dy, ch, fg, bg in tail_cells:
        put_f(dx, dy, ch, fg, bg)

    for dx, dy, ch, fg, bg in (
        (-3, -3, "#", OR_B, BG_OR), (-2, -3, "#", OR_B, BG_OR), (-1, -3, "#", OR_B, BG_OR),
        (0, -3, "#", OR_B, BG_OR),  (1, -3, "#", OR_L, BG_OR),
        (-3, -2, "#", OR_D, BG_OD), (-2, -2, "#", OR_D, BG_OD), (-1, -2, "#", OR_B, BG_OR),
        (0, -2, "#", OR_B, BG_OR),  (1, -2, "#", OR_B, BG_OR),
        (2, -2, "@", WH_T, BG_WH),  (3, -2, "@", WH_T, BG_WH),  (4, -2, "%", WH_S, BG_WH),
        (1, -5, "^", DARK, BG_DK),  (3, -5, "^", DARK, BG_DK),
        (1, -4, "#", OR_L, BG_OR),  (2, -4, "#", OR_B, BG_OR),  (3, -4, "#", OR_L, BG_OR), (4, -4, "\\", OR_L, BG_OR),
        (2, -3, "@", OR_B, BG_OR),  (3, -3, "o", DARK, BG_EYE), (4, -3, "#", WH_T, BG_WH),
        (5, -3, "=", OR_L, BG_OR),  (6, -3, ">", DARK, BG_DK),
    ):
        put_f(dx, dy, ch, fg, bg)

    for dx in (-3, -1, 1, 3):
        put_f(dx, -1, "|", WH_S if dx == 3 else OR_D, BG_WH if dx == 3 else BG_OD)

    if moving:
        paws = ((-4, "/"), (-1, "\\"), (1, "/"), (4, "\\")) if math.sin(walk_phase) >= 0.0 else ((-2, "\\"), (-1, "/"), (2, "\\"), (3, "/"))
        for dx, ch in paws:
            put_f(dx, 0, ch, DARK, BG_DK)
    else:
        for dx in (-3, -1, 1, 3):
            put_f(dx, 0, "#", DARK, BG_DK)


def draw_bakery_facade(put_cell, baker_hand_out: float, t: float):
    sign = "BAKERY"
    pulse = 0.88 + 0.12 * math.sin(t * 3.8)
    for i, ch in enumerate(sign):
        put_cell(187 + i, 61, -138.0, ch, 255 * pulse, 232 * pulse, 118 * pulse)
    for dc in range(12):
        is_red = (dc % 2 == 0)
        put_cell(184 + dc, 62, -139.0, "#" if is_red else "=", 232 if is_red else 248, 48 if is_red else 240, 56 if is_red else 224)
    for dc in range(10):
        cc = 185 + dc
        if dc in (1, 3, 7):
            put_cell(cc, 65, -137.0, "o", 232, 168, 72)
        elif dc in (2, 8):
            put_cell(cc, 65, -137.0, "*", 255, 138, 188)
        else:
            put_cell(cc, 65, -138.0, "=", 148, 92, 52)
    bc, br = 190, 64
    put_cell(bc, br - 1, -136.0, "H", 248, 248, 255)
    put_cell(bc, br, -135.5, "o", 252, 214, 184)
    put_cell(bc, br + 1, -136.0, "#", 246, 246, 252)
    if baker_hand_out > 0.2:
        put_cell(bc - 1, br, -134.5, "-", 246, 246, 252)
        put_cell(bc - 2, br, -134.0, "b", 232, 174, 96)
        put_cell(bc - 2, br - 1, -133.5, "*", 255, 232, 118)


def build_tree_particles():
    rng = random.Random(1225)
    particles = []

    def add_p(hx, hy, hz, kind, col, size, phase=0.0, freq=1.0, ang=0.0, t_norm=0.0):
        particles.append([hx, hy, hz, 0.0, 0.0, 0.0, 0.0, 0.0, kind, col, size, phase, freq, ang, t_norm])

    num_tiers = 11
    for i in range(2050):
        t = 1.0 - (rng.random() ** 0.72)
        tier_pos = (t * num_tiers) % 1.0
        tier_idx = int(t * num_tiers)
        tier_flare = 1.0 + 0.36 * ((1.0 - tier_pos) ** 1.42)
        angle = rng.uniform(0.0, math.tau)
        n_branches = max(5, int(lerp(14, 5, t)))
        lobe = 0.76 + 0.30 * abs(math.cos(angle * n_branches * 0.5 + tier_idx * 0.72))
        max_r = max(4.0, (1.0 - t * 0.94) * TREE_BASE_R * tier_flare * lobe)
        is_inner = (i % 3 == 0)
        r_frac = rng.uniform(0.14, 0.78) if is_inner else (rng.uniform(0.74, 1.04) ** 0.62)
        r = max_r * r_frac
        droop = (r_frac ** 1.75) * 20.0 * (1.0 - t * 0.60)
        hx, hz = math.cos(angle) * r, math.sin(angle) * r
        hy = 24.0 + t * (TREE_H - 26.0) - droop + rng.uniform(-5.5, 5.5)
        if r_frac > 0.94 and rng.random() > 0.38:
            col, size = lerp_rgb((186, 236, 232), (248, 253, 255), rng.random()), 1.0
        elif is_inner:
            col, size = lerp_rgb((12, 78, 48), (28, 128, 72), rng.random()), 0.0
        else:
            col, size = lerp_rgb((24, 142, 76), (82, 224, 126), r_frac * 0.72 + rng.random() * 0.28), 0.5
        add_p(hx, hy, hz, "pine", col, size, rng.uniform(0.0, math.tau), rng.uniform(1.0, 2.2), angle, t)

    for i in range(250):
        t = i / 249.0
        angle = t * math.tau * 6.0
        tier_pos = (t * num_tiers) % 1.0
        tier_flare = 1.0 + 0.32 * ((1.0 - tier_pos) ** 1.42)
        r = (1.0 - t * 0.93) * TREE_BASE_R * tier_flare * 1.03
        hx, hz = math.cos(angle) * r, math.sin(angle) * r
        hy = 34.0 + t * (TREE_H - 46.0) + math.sin(angle * 4.0) * 6.0
        add_p(hx, hy, hz, "garland", (255, 224, 98) if i % 2 == 0 else (255, 246, 188), 1.0, rng.uniform(0.0, math.tau), rng.uniform(2.5, 4.5), angle, t)

    for i in range(210):
        t = i / 209.0
        angle = -t * math.tau * 4.5 + 1.2
        tier_pos = (t * num_tiers) % 1.0
        tier_flare = 1.0 + 0.33 * ((1.0 - tier_pos) ** 1.42)
        r = (1.0 - t * 0.93) * TREE_BASE_R * tier_flare * 1.045
        hx, hz = math.cos(angle) * r, math.sin(angle) * r
        hy = 36.0 + t * (TREE_H - 50.0) + math.cos(angle * 3.0) * 5.0
        add_p(hx, hy, hz, "ribbon", (242, 42, 66) if i % 3 != 0 else (255, 198, 86), 1.0, rng.uniform(0.0, math.tau), 3.2, angle, t)

    light_palette = [(255, 66, 74), (255, 224, 76), (82, 220, 255), (255, 122, 232), (96, 255, 152), (255, 248, 218)]
    for i in range(270):
        t = 0.03 + 0.93 * (i / 269.0) ** 0.78
        tier_pos = (t * num_tiers) % 1.0
        tier_flare = 1.0 + 0.36 * ((1.0 - tier_pos) ** 1.42)
        angle = i * 2.39996 + rng.uniform(-0.18, 0.18)
        r = (1.0 - t * 0.92) * TREE_BASE_R * tier_flare * rng.uniform(0.95, 1.07)
        hx, hz = math.cos(angle) * r, math.sin(angle) * r
        hy = 30.0 + t * (TREE_H - 36.0) - 10.0 * (1.0 - t * 0.6) + rng.uniform(-4.0, 4.0)
        add_p(hx, hy, hz, "light", light_palette[i % len(light_palette)], 1.0, rng.uniform(0.0, math.tau), rng.uniform(2.8, 6.2), angle, t)

    bauble_cols = [(248, 46, 62), (255, 212, 68), (64, 162, 255), (236, 86, 214), (242, 248, 255)]
    for i in range(72):
        t = 0.05 + 0.80 * (i / 71.0) ** 0.78
        tier_pos = (t * num_tiers) % 1.0
        tier_flare = 1.0 + 0.36 * ((1.0 - tier_pos) ** 1.42)
        angle = i * 1.9 + rng.uniform(-0.22, 0.22)
        r = (1.0 - t * 0.92) * TREE_BASE_R * tier_flare * 1.02
        hx, hz = math.cos(angle) * r, math.sin(angle) * r
        hy = 30.0 + t * (TREE_H - 48.0) - 10.0 * (1.0 - t * 0.6)
        add_p(hx, hy, hz, "bauble", bauble_cols[i % len(bauble_cols)], 1.0, rng.uniform(0.0, math.tau), 1.5, angle, t)

    for i in range(42):
        t = rng.uniform(0.06, 0.78)
        tier_pos = (t * num_tiers) % 1.0
        tier_flare = 1.0 + 0.36 * ((1.0 - tier_pos) ** 1.42)
        angle = (i / 42.0) * math.tau + rng.uniform(-0.1, 0.1)
        r = (1.0 - t * 0.92) * TREE_BASE_R * tier_flare * 1.03
        hx, hz = math.cos(angle) * r, math.sin(angle) * r
        hy = 24.0 + t * (TREE_H - 36.0) - 18.0 * (1.0 - t * 0.55)
        add_p(hx, hy, hz, "icicle", (162, 232, 255), 1.0, rng.uniform(0.0, math.tau), rng.uniform(2.5, 4.5), angle, t)

    return particles


def draw_gift_ascii(
    put_cell,
    cx: float,
    cy: float,
    shape: str,
    body_col,
    rib_col,
    accent_col,
    z: float,
    parachute: bool = False,
    tilt: float = 0.0,
    rattle_dx: float = 0.0,
    lid_pop: float = 0.0,
):
    """
    Draw one of 7 compact, distinct, knee-high Christmas gift designs (2–5 cols × 2–3 rows):
      cube, tall, wide, striped, round, sack, polka
    """
    c_mid = int((cx + rattle_dx) // CELL_W)
    r_bot = int(cy // CELL_H)
    b_sh = (body_col[0] * 0.80, body_col[1] * 0.80, body_col[2] * 0.80)
    lid_lift = 1 if lid_pop > 0.30 else 0

    if shape == "cube":
        # Tiny 3×2 classic wrapped cube
        put_cell(c_mid - 1, r_bot, z, "#", *body_col)
        put_cell(c_mid,     r_bot, z + 0.3, "|", *rib_col)
        put_cell(c_mid + 1, r_bot, z, "#", *b_sh)
        put_cell(c_mid - 1, r_bot - 1 - lid_lift, z + 0.3, "=", *rib_col)
        put_cell(c_mid,     r_bot - 1 - lid_lift, z + 0.4, "+", *rib_col)
        put_cell(c_mid + 1, r_bot - 1 - lid_lift, z + 0.3, "=", *rib_col)
        top_r = r_bot - 2 - lid_lift
        put_cell(c_mid, top_r, z + 0.5, "*", *rib_col)

    elif shape == "tall":
        # Slender 3×3 vertical perfume/toy tower
        for dr in (0, 2):
            put_cell(c_mid - 1, r_bot - dr - (lid_lift if dr == 2 else 0), z, "#", *body_col)
            put_cell(c_mid,     r_bot - dr - (lid_lift if dr == 2 else 0), z + 0.3, "|", *rib_col)
            put_cell(c_mid + 1, r_bot - dr - (lid_lift if dr == 2 else 0), z, "#", *b_sh)
        put_cell(c_mid - 1, r_bot - 1, z + 0.3, "=", *rib_col)
        put_cell(c_mid,     r_bot - 1, z + 0.4, "+", *rib_col)
        put_cell(c_mid + 1, r_bot - 1, z + 0.3, "=", *rib_col)
        top_r = r_bot - 3 - lid_lift
        put_cell(c_mid, top_r, z + 0.5, "v", *rib_col)

    elif shape == "wide":
        # Flat 5×2 rectangular book/sweater box
        for dc in (-2, -1, 1, 2):
            put_cell(c_mid + dc, r_bot, z, "#", *(body_col if dc < 0 else b_sh))
        put_cell(c_mid, r_bot, z + 0.3, "|", *rib_col)
        for dc in (-2, -1, 1, 2):
            put_cell(c_mid + dc, r_bot - 1 - lid_lift, z + 0.3, "=", *rib_col)
        put_cell(c_mid, r_bot - 1 - lid_lift, z + 0.4, "+", *rib_col)
        top_r = r_bot - 2 - lid_lift
        put_cell(c_mid, top_r, z + 0.5, "*", *rib_col)

    elif shape == "striped":
        # Diagonal candy-striped 4×2 present
        for i, dc in enumerate((-1, 0, 1, 2)):
            put_cell(c_mid + dc, r_bot, z + 0.1, "/" if i % 2 == 0 else "\\", *(body_col if i % 2 == 0 else accent_col))
            put_cell(c_mid + dc, r_bot - 1 - lid_lift, z + 0.2, "\\" if i % 2 == 0 else "/", *(rib_col if i % 2 == 0 else body_col))
        top_r = r_bot - 2 - lid_lift
        put_cell(c_mid, top_r, z + 0.5, "(", *rib_col)
        put_cell(c_mid + 1, top_r, z + 0.5, ")", *rib_col)

    elif shape == "round":
        # Curved 4×2 hatbox / cookie tin
        put_cell(c_mid - 1, r_bot, z, "(", *body_col)
        put_cell(c_mid,     r_bot, z + 0.2, "|", *rib_col)
        put_cell(c_mid + 1, r_bot, z, "%", *b_sh)
        put_cell(c_mid + 2, r_bot, z, ")", *b_sh)
        put_cell(c_mid - 1, r_bot - 1 - lid_lift, z + 0.3, "(", *rib_col)
        put_cell(c_mid,     r_bot - 1 - lid_lift, z + 0.3, "_", *rib_col)
        put_cell(c_mid + 1, r_bot - 1 - lid_lift, z + 0.3, "_", *rib_col)
        put_cell(c_mid + 2, r_bot - 1 - lid_lift, z + 0.3, ")", *rib_col)
        top_r = r_bot - 2 - lid_lift
        put_cell(c_mid, top_r, z + 0.5, "*", *accent_col)

    elif shape == "sack":
        # Plump tied velvet drawstring pouch (3×2 + ruffled top)
        put_cell(c_mid - 1, r_bot, z, "(", *body_col)
        put_cell(c_mid,     r_bot, z + 0.1, "#", *b_sh)
        put_cell(c_mid + 1, r_bot, z, ")", *b_sh)
        put_cell(c_mid - 1, r_bot - 1 - lid_lift, z + 0.3, ">", *rib_col)
        put_cell(c_mid,     r_bot - 1 - lid_lift, z + 0.4, "+", *rib_col)
        put_cell(c_mid + 1, r_bot - 1 - lid_lift, z + 0.3, "<", *rib_col)
        top_r = r_bot - 2 - lid_lift
        put_cell(c_mid, top_r, z + 0.5, "v", *body_col)

    else:  # polka
        # Dotted 3×2 wrapping paper
        put_cell(c_mid - 1, r_bot, z + 0.1, "o", *accent_col)
        put_cell(c_mid,     r_bot, z + 0.3, "|", *rib_col)
        put_cell(c_mid + 1, r_bot, z + 0.1, "o", *accent_col)
        put_cell(c_mid - 1, r_bot - 1 - lid_lift, z + 0.1, "o", *accent_col)
        put_cell(c_mid,     r_bot - 1 - lid_lift, z + 0.4, "+", *rib_col)
        put_cell(c_mid + 1, r_bot - 1 - lid_lift, z + 0.1, "o", *accent_col)
        top_r = r_bot - 2 - lid_lift
        put_cell(c_mid, top_r, z + 0.5, "*", *rib_col)

    # Compact billowing parachute canopy sized to the smaller gifts
    if parachute:
        canopy_r = top_r - 3
        sway_c = int(round(-tilt * 0.10))
        for dc in (-2, -1, 0, 1, 2):
            arch = 1 if abs(dc) == 2 else 0
            ch = "(" if dc == -2 else (")" if dc == 2 else ("^" if dc == 0 else "~"))
            col_p = rib_col if dc % 2 == 0 else (244, 248, 255)
            put_cell(c_mid + sway_c + dc, canopy_r + arch, z + 0.2, ch, *col_p)
        put_cell(c_mid + int(sway_c * 0.5) - 1, canopy_r + 2, z + 0.1, "\\", 214, 224, 246)
        put_cell(c_mid + int(sway_c * 0.5) + 1, canopy_r + 2, z + 0.1, "/", 214, 224, 246)


def draw_star_ascii(put_cell, cx: float, cy: float, t: float):
    cc = int(cx // CELL_W)
    rc = int(cy // CELL_H)
    pulse = 0.82 + 0.18 * math.sin(t * 4.5)
    spin_w = 0.66 + 0.34 * abs(math.cos(t * 1.45))
    z_top = 340.0
    put_cell(cc, rc, z_top + 2.0, "@", 255, 253, 218)
    arm_len = 4 if pulse > 0.91 else 3
    for d in range(1, arm_len + 1):
        fade = 1.0 - (d - 1) * 0.21
        dx = max(1, int(round(d * spin_w * 1.45)))
        put_cell(cc, rc - d, z_top + 1.0, "^" if d == arm_len else "|", 255 * fade, (238 if d <= 2 else 212) * fade, (154 if d == 1 else 74) * fade)
        put_cell(cc, rc + d, z_top + 1.0, "v" if d == arm_len else "|", 255 * fade, (238 if d <= 2 else 212) * fade, (154 if d == 1 else 74) * fade)
        put_cell(cc - dx, rc, z_top + 1.0, "<" if d == arm_len else "-", 255 * fade, (238 if d <= 2 else 212) * fade, (154 if d == 1 else 74) * fade)
        put_cell(cc + dx, rc, z_top + 1.0, ">" if d == arm_len else "-", 255 * fade, (238 if d <= 2 else 212) * fade, (154 if d == 1 else 74) * fade)
    for d in (1, 2):
        fade = 1.0 - (d - 1) * 0.42
        for ox, oy, ch in ((-d, -d, "\\"), (d, -d, "/"), (-d, d, "/"), (d, d, "\\")):
            put_cell(cc + ox, rc + oy, z_top, ch, 255 * fade, 224 * fade, 108 * fade)


def main():
    pygame.init()
    flags = pygame.RESIZABLE | getattr(pygame, "SCALED", 0)
    screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
    pygame.display.set_caption("3D ASCII Christmas Wonderland v6 — Balanced People, Varied Gifts & Fox")
    clock = pygame.time.Clock()

    font = pygame.font.SysFont("consolas,dejavusansmono,menlo,couriernew,monospace", FONT_SIZE, bold=True)
    hint_font = pygame.font.SysFont(None, 22)

    get_glyph = build_glyph_bank(font)
    bg_ascii = build_bg_ascii(get_glyph)
    moon_ascii = make_moon_ascii(get_glyph, MOON_R, MOON_HALO_R)
    tree_core_surf = make_tree_core_surface()

    cloud_left_back = make_cloud_ascii(get_glyph, 880, 320, seed=11, alpha_max=238)
    cloud_right_back = make_cloud_ascii(get_glyph, 880, 320, seed=22, alpha_max=238)
    cloud_center_veil = make_cloud_ascii(get_glyph, 760, 260, seed=33, alpha_max=230)
    cloud_left_front = make_cloud_ascii(get_glyph, 620, 240, seed=44, alpha_max=190)
    cloud_right_front = make_cloud_ascii(get_glyph, 620, 240, seed=55, alpha_max=190)

    drifting_clouds = [
        {"surf": make_cloud_ascii(get_glyph, 340, 104, seed=101, alpha_max=124, mist_scale=0.38), "x": 60.0,   "y": 24,  "speed": 10.5, "bob_p": 0.2, "layer": "back"},
        {"surf": make_cloud_ascii(get_glyph, 430, 122, seed=102, alpha_max=132, mist_scale=0.40), "x": 540.0,  "y": 54,  "speed": 14.0, "bob_p": 1.4, "layer": "back"},
        {"surf": make_cloud_ascii(get_glyph, 300, 92,  seed=103, alpha_max=112, mist_scale=0.34), "x": 1020.0, "y": 14,  "speed": 8.5,  "bob_p": 2.5, "layer": "back"},
        {"surf": make_cloud_ascii(get_glyph, 380, 114, seed=104, alpha_max=118, mist_scale=0.36), "x": 280.0,  "y": 172, "speed": 17.5, "bob_p": 0.8, "layer": "back"},
        {"surf": make_cloud_ascii(get_glyph, 290, 94,  seed=105, alpha_max=96,  mist_scale=0.28), "x": 760.0,  "y": 112, "speed": 21.0, "bob_p": 3.1, "layer": "front"},
        {"surf": make_cloud_ascii(get_glyph, 360, 108, seed=106, alpha_max=108, mist_scale=0.32), "x": 110.0,  "y": 242, "speed": 24.0, "bob_p": 1.9, "layer": "front"},
        {"surf": make_cloud_ascii(get_glyph, 320, 96,  seed=107, alpha_max=98,  mist_scale=0.30), "x": 960.0,  "y": 208, "speed": 19.5, "bob_p": 4.0, "layer": "front"},
    ]

    lamp_g = make_add_glow(48, (255, 196, 88), (255, 248, 200), power=2.6)
    base_g = make_add_glow(148, (76, 152, 86), None, power=2.6)
    cabin_g = make_add_glow(74, (255, 182, 72), None, power=2.7)
    door_g = make_add_glow(64, (255, 196, 94), (255, 242, 180), power=2.3)
    fire_g = make_add_glow(58, (255, 134, 42), (255, 232, 128), power=2.4)
    lantern_walk_g = make_add_glow(42, (255, 212, 92), (255, 248, 210), power=2.3)
    star_halo = make_add_glow(58, (255, 214, 88), (255, 255, 225), power=2.3)
    rudolph_glow = make_add_glow(24, (255, 42, 48), (255, 212, 206), power=2.0)
    sleigh_glow = make_add_glow(32, (255, 212, 92), (255, 255, 232), power=2.2)
    train_beam_glow = make_add_glow(42, (255, 222, 118), (255, 255, 220), power=2.4)
    cursor_glow = make_add_glow(24, (255, 238, 168), (255, 255, 255), power=2.2)

    santa_raw = pygame.Surface((SANTA_RAW_W, SANTA_RAW_H), pygame.SRCALPHA)
    santa_surf = pygame.Surface((SANTA_RAW_W, SANTA_RAW_H), pygame.SRCALPHA)
    train_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    fox_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    people_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    dyn_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    bloom_src = pygame.Surface((WIDTH, HEIGHT))

    n_cells = COLS * ROWS
    zbuf = [-9999.0] * n_cells
    cell_ch = [""] * n_cells
    cell_col = [(0, 0, 0)] * n_cells
    dirty = []

    def put_cell(col: int, row: int, z: float, ch: str, r: float, g: float, b: float):
        if 0 <= col < COLS and 0 <= row < ROWS:
            idx = row * COLS + col
            if z > zbuf[idx]:
                if zbuf[idx] == -9999.0:
                    dirty.append(idx)
                zbuf[idx] = z
                cell_ch[idx] = ch
                cell_col[idx] = (clamp_byte(r), clamp_byte(g), clamp_byte(b))

    tree_particles = build_tree_particles()
    rng = random.Random(77)

    twinkle_stars = [
        (rng.randrange(20, WIDTH - 20), rng.randrange(12, 310), rng.uniform(0, math.tau), rng.uniform(1.6, 3.8))
        for _ in range(78)
    ]
    snowflakes = [
        {
            "x": rng.uniform(0, WIDTH), "y": rng.uniform(0, HEIGHT),
            "speed": rng.uniform(22, 86), "drift": rng.uniform(10, 30),
            "phase": rng.uniform(0, math.tau), "far": i < 95,
            "ch": "." if i < 95 else ("+" if i < 155 else "*"),
        }
        for i in range(215)
    ]

    cabin_lights = []
    for k in range(11):
        f = k / 10.0
        cabin_lights.append((lerp(118, 204, f), lerp(492, 430, f), k))
    for k in range(1, 11):
        f = k / 10.0
        cabin_lights.append((lerp(204, 290, f), lerp(430, 492, f), k + 11))
    for k in range(9):
        cabin_lights.append((lerp(138, 270, k / 8.0), 494, k + 22))
    for k in range(8):
        f = k / 7.0
        cabin_lights.append((lerp(1082, 1142, f), lerp(492, 444, f), k + 35))
        cabin_lights.append((lerp(1142, 1202, f), lerp(444, 492, f), k + 45))

    fence_lights = []
    for x1, x2 in ((316, 362), (362, 408), (868, 916), (916, 964), (964, 1012)):
        y1 = 588 + math.sin(x1 * 0.008) * 10 - 14
        y2 = 588 + math.sin(x2 * 0.008) * 10 - 14
        for k in range(1, 5):
            f = k / 5.0
            fence_lights.append((lerp(x1, x2, f), lerp(y1, y2, f) + math.sin(f * math.pi) * 6.0, int(x1 + k)))
    string_palette = ((255, 68, 74), (255, 224, 78), (84, 224, 255), (96, 255, 152))
    lampposts = ((344, 526), (444, 562), (856, 562), (986, 532))
    sway_pines = (
        (36, 424, 0.2), (96, 428, 1.1), (286, 434, 2.0), (446, 446, 2.7),
        (838, 442, 0.8), (998, 428, 1.7), (1224, 418, 2.9), (26, 466, 0.6), (1252, 464, 1.5),
    )

    shoppers = [
        {"coat": (212, 48, 66),  "hat": (255, 218, 78), "scarf": (248, 248, 255), "offset": 0.0},
        {"coat": (62, 142, 232), "hat": (236, 62, 74),  "scarf": (255, 232, 128), "offset": 4.2},
        {"coat": (162, 78, 224), "hat": (82, 226, 156), "scarf": (255, 214, 88),  "offset": 8.4},
    ]
    SHOP_CYCLE = 12.6

    # 7 distinct compact base gifts tucked naturally beneath the tree skirt
    base_gifts = [
        (556, 650, GIFT_SHAPES[2], *GIFT_PALETTES[1]),  # wide blue box
        (594, 658, GIFT_SHAPES[0], *GIFT_PALETTES[0]),  # mini crimson cube
        (620, 648, GIFT_SHAPES[1], *GIFT_PALETTES[3]),  # tall plum tower
        (648, 666, GIFT_SHAPES[4], *GIFT_PALETTES[4]),  # round copper tin
        (680, 652, GIFT_SHAPES[5], *GIFT_PALETTES[2]),  # tied emerald sack
        (706, 660, GIFT_SHAPES[3], *GIFT_PALETTES[9]),  # candy-striped box
        (732, 650, GIFT_SHAPES[6], *GIFT_PALETTES[5]),  # polka teal box
    ]
    drop_xs = [516, 560, 606, 648, 692, 732, 770]

    snowballs, ice_splashes, foot_dust, bakery_sparkles = [], [], [], []
    falling_gifts, dropped_gifts = [], []
    dropped_flags = [False] * len(drop_xs)
    santa_dust, landing_bursts, smoke_puffs, train_steam = [], [], [], []
    shooting_stars, fw_rockets, fw_sparks, shockwaves = [], [], [], []
    fire_embers, pine_shed_snow, gift_pop_sparks = [], [], []

    def launch_firework(x_pos=None):
        if x_pos is None:
            x_pos = rng.choice([rng.uniform(160, 380), rng.uniform(1035, 1195)])
        fw_rockets.append([x_pos, 412.0, rng.uniform(-18, 18), -rng.uniform(255, 315), rng.uniform(96, 198),
                           rng.choice([(255, 78, 92), (255, 224, 92), (96, 232, 255), (118, 255, 162), (255, 138, 238)])])

    mouse_pos = None
    mouse_down = False
    touches = {}

    t = 0.0
    next_shoot_t, next_fw_t, next_gift_pop_t, next_throw_t = 3.2, 4.6, 6.8, 1.6
    popping_gift = None
    train_x = -260.0
    last_loop_idx = -1
    gift_spawn_seq = 0
    tree_yaw = 0.0
    light_mode = 0
    mode_banner_t = 3.5
    fox_hop_t = 0.0
    throw_turn = 0
    duck_left_t = duck_right_t = 0.0
    left_throw_anim = right_throw_anim = ("idle", 0.0)
    last_buy_pulse = [-1, -1, -1]
    running = True

    while running:
        dt = min(0.04, clock.tick(FPS) / 1000.0)
        t += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_l:
                    light_mode = (light_mode + 1) % len(LIGHT_MODES)
                    mode_banner_t = 2.6
                elif event.key == pygame.K_f:
                    launch_firework(rng.uniform(160, 380))
                    launch_firework(rng.uniform(1035, 1195))
                elif event.key == pygame.K_SPACE:
                    shockwaves.append([TREE_BASE_Y - 12.0, 260.0, 1.0])
                elif event.key == pygame.K_r:
                    t = 0.0
                    last_loop_idx = -1
                    gift_spawn_seq = 0
                    next_shoot_t, next_fw_t, next_gift_pop_t, next_throw_t = 3.2, 4.6, 6.8, 1.6
                    popping_gift = None
                    falling_gifts.clear()
                    dropped_gifts.clear()
                    landing_bursts.clear()
                    santa_dust.clear()
                    fw_rockets.clear()
                    fw_sparks.clear()
                    shockwaves.clear()
                    gift_pop_sparks.clear()
                    snowballs.clear()
                    ice_splashes.clear()
                    foot_dust.clear()
                    bakery_sparkles.clear()
                    last_buy_pulse = [-1, -1, -1]
                    dropped_flags = [False] * len(drop_xs)
            elif event.type == pygame.MOUSEMOTION:
                mouse_pos = event.pos
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mouse_down = True
                mouse_pos = event.pos
                if TREE_BASE_X - 230 <= event.pos[0] <= TREE_BASE_X + 230 and TREE_BASE_Y - TREE_H - 30 <= event.pos[1] <= TREE_BASE_Y + 30:
                    shockwaves.append([float(event.pos[1]), 270.0, 1.0])
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                mouse_down = False
            elif event.type == pygame.WINDOWLEAVE:
                mouse_pos = None
                mouse_down = False
            elif event.type == pygame.FINGERDOWN:
                tx, ty = event.x * WIDTH, event.y * HEIGHT
                touches[event.finger_id] = (tx, ty)
                shockwaves.append([ty, 270.0, 1.0])
            elif event.type == pygame.FINGERMOTION:
                touches[event.finger_id] = (event.x * WIDTH, event.y * HEIGHT)
            elif event.type == pygame.FINGERUP:
                touches.pop(event.finger_id, None)

        active_pointers = []
        if mouse_pos is not None:
            active_pointers.append((mouse_pos[0], mouse_pos[1], PRESS_RADIUS if mouse_down else HOVER_RADIUS, PRESS_FORCE if mouse_down else HOVER_FORCE))
        for tx, ty in touches.values():
            active_pointers.append((tx, ty, PRESS_RADIUS, PRESS_FORCE))

        wind = 14.0 + 40.0 * max(0.0, math.sin(t * 0.28) * math.sin(t * 0.11))
        cloud_p = ease_in_out_cubic((t - CLOUD_PART_START) / CLOUD_PART_DUR)

        for cl in drifting_clouds:
            cl["x"] += (cl["speed"] + wind * 0.28) * dt
            if cl["x"] > WIDTH + 40:
                cl["x"] = -cl["surf"].get_width() - 40

        # Snowball fight positions (cleanly separated from cabin, v1, campfire & kids)
        f_left_x = 96.0 + math.sin(t * 1.15) * 14.0
        f_left_y = 644.0
        f_right_x = 274.0 + math.cos(t * 1.05) * 14.0
        f_right_y = 644.0
        duck_left_t = max(0.0, duck_left_t - dt)
        duck_right_t = max(0.0, duck_right_t - dt)

        tt_rem = next_throw_t - t
        if 0.45 < tt_rem <= 0.90:
            if throw_turn == 0:
                left_throw_anim = ("scoop", 0.0)
            else:
                right_throw_anim = ("scoop", 0.0)
        elif 0.0 < tt_rem <= 0.45:
            if throw_turn == 0:
                left_throw_anim = ("windup", 0.0)
            else:
                right_throw_anim = ("windup", 0.0)
        elif t >= next_throw_t:
            if throw_turn == 0:
                snowballs.append([f_left_x + 18, f_left_y - 26, (f_right_x - f_left_x) / 0.72, -152.0 + rng.uniform(-12, 10), 1, []])
                left_throw_anim = ("throw", 0.34)
            else:
                snowballs.append([f_right_x - 18, f_right_y - 26, (f_left_x - f_right_x) / 0.72, -152.0 + rng.uniform(-12, 10), 0, []])
                right_throw_anim = ("throw", 0.34)
            throw_turn = 1 - throw_turn
            next_throw_t = t + rng.uniform(1.65, 2.35)

        if left_throw_anim[0] == "throw":
            left_throw_anim = ("throw" if left_throw_anim[1] - dt > 0 else "idle", max(0.0, left_throw_anim[1] - dt))
        elif tt_rem > 0.90 and throw_turn == 0:
            left_throw_anim = ("idle", 0.0)
        if right_throw_anim[0] == "throw":
            right_throw_anim = ("throw" if right_throw_anim[1] - dt > 0 else "idle", max(0.0, right_throw_anim[1] - dt))
        elif tt_rem > 0.90 and throw_turn == 1:
            right_throw_anim = ("idle", 0.0)

        # Lantern-bearer patrols upper-left lane cleanly above snowball fighters & campfire
        v1_u = 0.5 - 0.5 * math.cos(t * 0.28)
        v1_x = lerp(228.0, 344.0, v1_u)
        v1_y = left_path_y(v1_x)
        v1_dir = 1 if math.sin(t * 0.28) >= 0 else -1
        v1_walking = abs(math.sin(t * 0.28)) > 0.14

        # Large red fox patrolling its own clear snowy patch
        fox_u = 0.5 - 0.5 * math.cos(t * 0.34 + 0.5)
        fox_x = lerp(890.0, 978.0, fox_u)
        fox_y = 642.0 + math.sin(fox_u * math.pi) * 6.0
        fox_dir = 1 if math.sin(t * 0.34 + 0.5) >= 0 else -1
        fox_moving = abs(math.sin(t * 0.34 + 0.5)) > 0.24
        fox_hop_t = max(0.0, fox_hop_t - dt)
        fox_hop_y = math.sin((fox_hop_t / 0.55) * math.pi) * 16.0 if fox_hop_t > 0 else 0.0

        door_cycle = t % 9.5
        door_blend = clamp((door_cycle - 2.9) / 0.4) if door_cycle < 4.5 else clamp((6.5 - door_cycle) / 0.4)
        if door_cycle < 2.9 or door_cycle > 6.5:
            door_blend = 0.0

        train_x += 48.0 * dt
        if train_x > WIDTH + 520:
            train_x = -260.0
        if rng.random() < 0.42:
            train_steam.append([train_x - 2 * CELL_W, TRAIN_Y - 30.0, -24.0 - wind * 0.6, rng.uniform(-34, -18), 1.0])

        if t >= next_shoot_t and cloud_p > 0.65:
            shooting_stars.append([rng.uniform(80, 980), rng.uniform(18, 125), rng.uniform(340, 480), rng.uniform(95, 165), 0.72])
            next_shoot_t = t + rng.uniform(3.8, 7.2)

        if t >= next_fw_t and cloud_p > 0.75:
            launch_firework()
            if rng.random() > 0.45:
                launch_firework()
            next_fw_t = t + rng.uniform(5.2, 8.8)

        if t >= next_gift_pop_t:
            if dropped_gifts and rng.random() > 0.4:
                popping_gift = [1, rng.randrange(len(dropped_gifts)), 0.0]
            else:
                popping_gift = [0, rng.randrange(len(base_gifts)), 0.0]
            next_gift_pop_t = t + rng.uniform(5.5, 8.5)
        if popping_gift is not None:
            prev_gt = popping_gift[2]
            popping_gift[2] += dt
            if prev_gt < 0.75 <= popping_gift[2]:
                if popping_gift[0] == 0:
                    gx, gy = base_gifts[popping_gift[1]][0], base_gifts[popping_gift[1]][1] - 18
                else:
                    gobj = dropped_gifts[popping_gift[1]]
                    gx, gy = gobj["x"], gobj["y"] - 18
                fox_hop_t = 0.55
                for _ in range(12):
                    gift_pop_sparks.append([
                        gx + rng.uniform(-6, 6), gy, rng.uniform(-42, 42), rng.uniform(-108, -54),
                        rng.uniform(0.7, 1.15), rng.choice([(255, 224, 92), (255, 96, 168), (112, 232, 255), (255, 255, 255)]),
                    ])
            if popping_gift[2] >= 1.65:
                popping_gift = None

        # Santa flyby drops uniquely shaped, compact gifts!
        santa_elapsed = t - SANTA_START
        santa_active = False
        santa_x, santa_y = -450.0, 172.0
        if santa_elapsed >= 0.0:
            loop_idx = int(santa_elapsed // SANTA_LOOP_PERIOD)
            cycle_t = santa_elapsed % SANTA_LOOP_PERIOD
            if loop_idx != last_loop_idx:
                last_loop_idx = loop_idx
                dropped_flags = [False] * len(drop_xs)
            if cycle_t <= SANTA_DUR:
                santa_active = True
                u = cycle_t / SANTA_DUR
                santa_x = lerp(-430.0, WIDTH + 240.0, u)
                santa_y = 178.0 - math.sin(u * math.pi) * 56.0
                for _ in range(3):
                    santa_dust.append([
                        santa_x - 62 + rng.uniform(-10, 6), santa_y + 18 + rng.uniform(-6, 6),
                        rng.uniform(-42, -10) - wind * 0.25, rng.uniform(-12, 22), rng.uniform(0.55, 1.15),
                    ])
                for idx, dx_target in enumerate(drop_xs):
                    if not dropped_flags[idx] and (santa_x - 24) >= dx_target:
                        if loop_idx == 0 or (idx % 3 == 0 and len(dropped_gifts) < 12):
                            shape = GIFT_SHAPES[(gift_spawn_seq * 3 + loop_idx) % len(GIFT_SHAPES)]
                            body_c, rib_c, acc_c = GIFT_PALETTES[(gift_spawn_seq + 6) % len(GIFT_PALETTES)]
                            gift_spawn_seq += 1
                            land_y = rng.uniform(648.0, 678.0)
                            falling_gifts.append({
                                "x": santa_x - 24, "y": santa_y + 16,
                                "target_x": dx_target + rng.uniform(-18, 18), "land_y": land_y,
                                "shape": shape, "body": body_c, "ribbon": rib_c, "accent": acc_c,
                                "phase": rng.uniform(0, math.tau), "vy": rng.uniform(118, 148),
                            })
                        dropped_flags[idx] = True

        shockwaves = [[w[0] - w[1] * dt, w[1], w[2] - dt * 0.85] for w in shockwaves if w[2] - dt * 0.85 > 0.02 and w[0] > TREE_BASE_Y - TREE_H - 60]
        parallax_yaw = ((mouse_pos[0] - WIDTH * 0.5) / WIDTH) * 0.30 if mouse_pos is not None else 0.0
        tree_yaw += dt * 0.30
        yaw = tree_yaw + parallax_yaw
        cos_y, sin_y = math.cos(yaw), math.sin(yaw)

        # ---- LAYER 1: Background & live glowing lights ----
        screen.blit(bg_ascii, (0, 0))
        blit_glow_scaled(screen, base_g, TREE_BASE_X, TREE_BASE_Y - 12, 1.0)

        hearth_1 = 0.78 + 0.22 * math.sin(t * 7.3) * math.cos(t * 4.1)
        hearth_2 = 0.84 + 0.16 * math.sin(t * 6.4 + 1.5) * math.cos(t * 3.8)
        blit_glow_scaled(screen, cabin_g, 164, 518, hearth_1)
        blit_glow_scaled(screen, cabin_g, 240, 518, hearth_1 * 0.96)
        blit_glow_scaled(screen, cabin_g, 1142, 516, hearth_2 * 1.1)
        blit_glow_scaled(screen, lamp_g, 920, 492, hearth_2 * 0.65)
        if door_blend > 0.05:
            blit_glow_scaled(screen, door_g, 204, 540, door_blend * 1.1)

        fire_flick = 0.78 + 0.22 * math.sin(t * 11.2) * math.cos(t * 6.7)
        blit_glow_scaled(screen, fire_g, CAMPFIRE_X, CAMPFIRE_Y - 8, fire_flick)
        blit_glow_scaled(screen, lantern_walk_g, v1_x + v1_dir * 18, v1_y - 16, 0.88 + 0.12 * math.sin(t * 8.5))

        for idx, (lx, ly) in enumerate(lampposts):
            sway_dx = math.sin(t * 2.2 + idx * 1.3) * (2.5 + wind * 0.08)
            blit_glow_scaled(screen, lamp_g, lx + sway_dx, ly + 8, 0.92 + 0.08 * math.sin(t * 5.0 + idx))

        for a_col in range(0, COLS, 2):
            ax = a_col * CELL_W
            wave_y = 92 + math.sin(ax * 0.0042 + t * 0.38) * 32 + math.cos(ax * 0.009 - t * 0.24) * 14
            curtain_h = int(5 + 3 * math.sin(ax * 0.011 + t * 0.55))
            base_r = int(wave_y // CELL_H)
            for k in range(curtain_h):
                rr = base_r - k
                if rr < 2 or rr > 36 or math.hypot(ax - MOON_CX, rr * CELL_H - MOON_CY) < MOON_R + 24:
                    continue
                frac = k / max(1.0, curtain_h)
                fade = (1.0 - frac) * (0.45 + 0.55 * math.sin(a_col * 0.16 - t * 0.75 + k * 0.4))
                if fade < 0.22:
                    continue
                c_a = lerp_rgb((42, 212, 152), (112, 92, 224), frac)
                ch = "~" if fade > 0.55 else (":" if fade > 0.35 else ".")
                screen.blit(get_glyph(ch, c_a[0] * fade * 0.72, c_a[1] * fade * 0.72, c_a[2] * fade * 0.72), (ax, rr * CELL_H))

        for sx, sy, phase, spd in twinkle_stars:
            if math.hypot(sx - MOON_CX, sy - MOON_CY) < MOON_R + 28:
                continue
            tw = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * spd + phase))
            v = 135 + 120 * tw
            ch = "*" if tw > 0.84 else ("+" if tw > 0.62 else ".")
            screen.blit(get_glyph(ch, v * 0.94, v, min(255, v * 1.1)), ((sx // CELL_W) * CELL_W, (sy // CELL_H) * CELL_H))

        # ---- LAYER 2: Moving clouds + moon + parting intro clouds ----
        for cl in drifting_clouds:
            if cl["layer"] == "back":
                screen.blit(cl["surf"], (int(cl["x"]), int(cl["y"] + math.sin(t * 0.4 + cl["bob_p"]) * 5.0)))

        screen.blit(moon_ascii, (MOON_CX - moon_ascii.get_width() // 2, MOON_CY - moon_ascii.get_height() // 2))

        for cl in drifting_clouds:
            if cl["layer"] == "front":
                screen.blit(cl["surf"], (int(cl["x"]), int(cl["y"] + math.sin(t * 0.48 + cl["bob_p"]) * 6.0)))

        back_shift = cloud_p * 590.0
        intro_bob = math.sin(t * 0.55) * 20.0
        screen.blit(cloud_left_back, (int(-120 - back_shift + intro_bob), -24))
        screen.blit(cloud_right_back, (int(500 + back_shift + intro_bob), -24))
        if cloud_p < 0.96:
            cloud_center_veil.set_alpha(clamp_byte(230 * (1.0 - cloud_p) ** 1.4))
            screen.blit(cloud_center_veil, (int(260 + math.sin(t * 0.4) * 18), int(-10 - cloud_p * 90)))

        # ---- LAYER 3: Polar Express train ----
        render_polar_express(train_surf, get_glyph, train_x, t, train_beam_glow)
        screen.blit(train_surf, (0, 0))

        # ---- LAYER 4: Santa & reindeer + framing breathing clouds ----
        if santa_active:
            render_santa_ascii(santa_raw, santa_surf, get_glyph, t, rudolph_glow, sleigh_glow)
            screen.blit(santa_surf, (int(santa_x - SANTA_OX), int(santa_y - SANTA_OY)))
        front_shift = cloud_p * 420.0
        f_bob = math.sin(t * 0.45) * 26.0
        screen.blit(cloud_left_front, (int(-140 - front_shift + f_bob), 36 + int(math.sin(t * 0.6) * 6)))
        screen.blit(cloud_right_front, (int(800 + front_shift - f_bob), 36 + int(math.cos(t * 0.5) * 6)))

        # ---- LAYER 5: Dark-spruce tree backing & star halo ----
        screen.blit(tree_core_surf, (0, 0))
        blit_glow_scaled(screen, star_halo, TREE_BASE_X, TREE_BASE_Y - TREE_H - 16, 1.0)

        # ---- LAYER 6: Dynamic bloomed ASCII scene + crisp full-sized people layer ----
        dyn_surf.fill((0, 0, 0, 0))
        people_surf.fill((0, 0, 0, 0))

        alive_shoot = []
        for st in shooting_stars:
            st[0] += st[2] * dt
            st[1] += st[3] * dt
            st[4] -= dt
            if st[4] > 0:
                alive_shoot.append(st)
                f = st[4] / 0.72
                for k in range(6):
                    tf = f * (1.0 - k / 6.0)
                    ch = "@" if k == 0 else ("*" if k == 1 else ("-" if k < 4 else "."))
                    put_cell(int((st[0] - st[2] * 0.018 * k) // CELL_W), int((st[1] - st[3] * 0.018 * k) // CELL_H), -320.0, ch, 255 * tf, 250 * tf, 224 * tf)
        shooting_stars = alive_shoot

        alive_rockets = []
        for rk in fw_rockets:
            rk[0] += rk[2] * dt
            rk[1] += rk[3] * dt
            rk[3] += 130.0 * dt
            put_cell(int(rk[0] // CELL_W), int(rk[1] // CELL_H), -310.0, "|", 255, 226, 138)
            put_cell(int(rk[0] // CELL_W), int((rk[1] + 8) // CELL_H), -312.0, ":", 255, 168, 72)
            if rk[1] <= rk[4] or rk[3] >= -20.0:
                for i in range(28):
                    ang = (i / 28.0) * math.tau + rng.uniform(-0.08, 0.08)
                    spd = rng.uniform(55, 128)
                    fw_sparks.append([rk[0], rk[1], math.cos(ang) * spd, math.sin(ang) * spd, rng.uniform(0.85, 1.35),
                                      rk[5] if i % 4 != 0 else (255, 250, 210)])
            else:
                alive_rockets.append(rk)
        fw_rockets = alive_rockets

        alive_fw = []
        for sp in fw_sparks:
            sp[0] += sp[2] * dt
            sp[1] += sp[3] * dt
            sp[2] *= math.exp(-1.5 * dt)
            sp[3] = sp[3] * math.exp(-1.5 * dt) + 54.0 * dt
            sp[4] -= dt
            if sp[4] > 0:
                alive_fw.append(sp)
                f = clamp(sp[4] / 1.1)
                put_cell(int(sp[0] // CELL_W), int(sp[1] // CELL_H), -305.0, "*" if f > 0.58 else ("+" if f > 0.28 else "."), sp[5][0] * f, sp[5][1] * f, sp[5][2] * f)
        fw_sparks = alive_fw

        alive_steam = []
        for st in train_steam:
            st[0] += (st[2] + wind * 0.25) * dt
            st[1] += st[3] * dt
            st[4] -= 0.34 * dt
            if st[4] > 0:
                alive_steam.append(st)
                v = 192 * st[4]
                put_cell(int(st[0] // CELL_W), int(st[1] // CELL_H), -295.0, "O" if st[4] > 0.7 else ("o" if st[4] > 0.4 else "."), v * 0.94, v * 0.98, v * 1.12)
        train_steam = alive_steam

        if rng.random() < 0.28:
            smoke_puffs.append([251.0, 424.0, 1.0])
        if rng.random() < 0.24:
            smoke_puffs.append([1177.0, 438.0, 0.94])
        if rng.random() < 0.14:
            smoke_puffs.append([936.0, 462.0, 0.76])
        alive_smoke = []
        for sp in smoke_puffs:
            sp[0] += (16.0 + wind * 0.45) * dt + math.sin(t * 2.0 + sp[1] * 0.05) * 6.0 * dt
            sp[1] -= 26.0 * dt
            sp[2] -= 0.23 * dt
            if sp[2] > 0:
                alive_smoke.append(sp)
                v = 195 * sp[2]
                ch = "O" if sp[2] > 0.72 else ("o" if sp[2] > 0.45 else (":" if sp[2] > 0.22 else "."))
                put_cell(int(sp[0] // CELL_W), int(sp[1] // CELL_H), -180.0, ch, v * 0.92, v * 0.96, v * 1.1)
        smoke_puffs = alive_smoke

        for px, py, ph in sway_pines:
            sw = math.sin(t * 1.9 + ph) * (1.2 + wind * 0.05)
            cc_p, rc_p = int((px + sw) // CELL_W), int(py // CELL_H)
            put_cell(cc_p, rc_p, -170.0, "^", 228, 242, 255)
            put_cell(int((px + sw * 0.5) // CELL_W) - 1, rc_p + 1, -170.0, "/", 168, 212, 204)
            put_cell(int((px + sw * 0.5) // CELL_W) + 1, rc_p + 1, -170.0, "\\", 168, 212, 204)
            if wind > 32.0 and rng.random() < 0.03:
                pine_shed_snow.append([px + rng.uniform(-12, 12), py + rng.uniform(6, 28), wind * 0.7, rng.uniform(22, 46), 1.0])

        alive_shed = []
        for sn in pine_shed_snow:
            sn[0] += sn[2] * dt
            sn[1] += sn[3] * dt
            sn[4] -= dt * 0.65
            if sn[4] > 0:
                alive_shed.append(sn)
                put_cell(int(sn[0] // CELL_W), int(sn[1] // CELL_H), -165.0, ".", 228, 240, 255)
        pine_shed_snow = alive_shed

        sail_angle = t * (0.85 + wind * 0.012)
        for s_i in range(4):
            a = sail_angle + s_i * (math.pi / 2.0)
            ca, sa = math.cos(a), math.sin(a)
            nx, ny = -sa, ca
            for d in range(1, 39, 5):
                sx_s, sy_s = WINDMILL_X + ca * d, WINDMILL_HUB_Y + sa * d
                ch_s = "/" if abs(ca * sa) > 0.35 and (ca * sa < 0) else ("\\" if abs(ca * sa) > 0.35 else ("-" if abs(ca) > abs(sa) else "|"))
                put_cell(int(sx_s // CELL_W), int(sy_s // CELL_H), -160.0, ch_s, 218, 192, 152)
                if d >= 11:
                    put_cell(int((sx_s + nx * 6.0) // CELL_W), int((sy_s + ny * 6.0) // CELL_H), -161.0, "#", 228, 232, 242)
        put_cell(WINDMILL_X // CELL_W, WINDMILL_HUB_Y // CELL_H, -158.0, "O", 255, 224, 148)

        sil_shift = math.sin(t * 0.8) * 1.4
        for wx_c, wy_c, has_sil in ((164, 518, True), (240, 518, False)):
            wc, wr = wx_c // CELL_W, wy_c // CELL_H
            if has_sil and abs(sil_shift) < 0.85:
                put_cell(wc, wr, -155.0, "o", 72, 42, 24)
                put_cell(wc, wr + 1, -155.0, "#", 72, 42, 24)
            else:
                put_cell(wc, wr, -155.0, "*" if math.sin(t * 9.0 + wx_c) > 0 else "+", 255, 224, 118)

        # Cabin 1 doorway swings open & full-sized 6-row host waves warmly!
        if door_blend > 0.08:
            dc0, dr0 = 192 // CELL_W, 504 // CELL_H
            for rr in range(dr0, dr0 + 6):
                for cc in range(dc0, dc0 + 4):
                    put_cell(cc, rr, -152.0, "#" if rr == dr0 else "=", 255, 214 * door_blend + 40, 108 * door_blend + 24)
            draw_villager_hd(people_surf, put_cell, get_glyph, 204, 552, (46, 142, 236), (232, 52, 66), (255, 226, 98), 0.0, 1, False, "wave", t)

        # Live Bakery & full-sized queuing shoppers standing cleanly below counter row 65
        baker_handing = 0.0
        for s_idx, sh in enumerate(shoppers):
            ct = (t + sh["offset"]) % SHOP_CYCLE
            if ct < 3.4:
                sx_c = lerp(1258.0, 1136.0, ct / 3.4)
                draw_villager_hd(people_surf, put_cell, get_glyph, sx_c, 570.0, sh["coat"], sh["hat"], sh["scarf"], t * 6.5 + s_idx, -1, True, "none", t)
            elif ct < 5.1:
                sx_c = 1136.0 + (s_idx * 28.0 if ct < 4.3 else 0.0)
                draw_villager_hd(people_surf, put_cell, get_glyph, sx_c, 570.0, sh["coat"], sh["hat"], sh["scarf"], 0.0, -1, False, "none", t)
            elif ct < 7.3:
                cycle_id = int((t + sh["offset"]) // SHOP_CYCLE)
                if ct > 6.0 and last_buy_pulse[s_idx] != cycle_id:
                    last_buy_pulse[s_idx] = cycle_id
                    for _ in range(8):
                        bakery_sparkles.append([
                            1134.0 + rng.uniform(-10, 10), 532.0,
                            rng.uniform(-26, 26), rng.uniform(-52, -24),
                            rng.uniform(0.55, 0.95),
                            (255, 228, 96) if rng.random() > 0.35 else (255, 168, 212),
                        ])
                baker_handing = 1.0
                draw_villager_hd(people_surf, put_cell, get_glyph, 1136.0, 570.0, sh["coat"], sh["hat"], sh["scarf"], 0.0, -1, False, "pay" if ct < 6.2 else "bag", t)
            elif ct < 11.4:
                u = (ct - 7.3) / 4.1
                sx_c = lerp(1136.0, 1262.0, u)
                draw_villager_hd(people_surf, put_cell, get_glyph, sx_c, 570.0 + math.sin(u * math.pi) * 6.0, sh["coat"], sh["hat"], sh["scarf"], t * 6.5 + s_idx, 1, True, "bag", t)

        draw_bakery_facade(put_cell, baker_handing, t)

        alive_bk = []
        for sp in bakery_sparkles:
            sp[0] += sp[2] * dt
            sp[1] += sp[3] * dt
            sp[4] -= dt
            if sp[4] > 0:
                alive_bk.append(sp)
                put_cell(int(sp[0] // CELL_W), int(sp[1] // CELL_H), -118.0, "*" if sp[4] > 0.4 else "+", sp[5][0] * sp[4], sp[5][1] * sp[4], sp[5][2] * sp[4])
        bakery_sparkles = alive_bk

        # Twinkling roof/fence lights, swaying lampposts & bunting
        for lx, ly, idx in cabin_lights:
            col = string_palette[idx % 4]
            wave = 0.45 + 0.55 * math.sin(t * 4.2 + idx * 0.9)
            put_cell(int(lx // CELL_W), int(ly // CELL_H), -150.0, "@" if wave > 0.72 else "*", col[0] * wave, col[1] * wave, col[2] * wave)
        for lx, ly, idx in fence_lights:
            col = string_palette[idx % 4]
            wave = 0.42 + 0.58 * math.sin(t * 3.8 + idx * 1.1)
            put_cell(int(lx // CELL_W), int(ly // CELL_H), -140.0, "*" if wave > 0.65 else "+", col[0] * wave, col[1] * wave, col[2] * wave)

        for idx, (lx, ly) in enumerate(lampposts):
            sway_dx = math.sin(t * 2.2 + idx * 1.3) * (2.5 + wind * 0.08)
            put_cell(int((lx + sway_dx * 0.5) // CELL_W), int(ly // CELL_H), -138.0, "|", 72, 76, 92)
            put_cell(int((lx + sway_dx) // CELL_W), int((ly + 8) // CELL_H), -136.0, "@", 255, 238, 138)

        for (x1, y1), (x2, y2) in ((lampposts[0], lampposts[1]), (lampposts[2], lampposts[3])):
            for k in range(1, 9):
                f = k / 9.0
                sag = math.sin(f * math.pi) * (10.0 + math.sin(t * 3.4 + k) * 2.2)
                put_cell(int(lerp(x1, x2, f) // CELL_W), int((lerp(y1, y2, f) + sag) // CELL_H), -135.0, "V" if k % 2 == 0 else "v", *string_palette[k % 4])

        # Campfire, embers & full-sized 6-row carolers
        fc, fr = CAMPFIRE_X // CELL_W, CAMPFIRE_Y // CELL_H
        for df in (-1, 0, 1):
            put_cell(fc + df, fr - 1, -125.0, "^" if (int(t * 10 + df) % 2 == 0) else "*", *((255, 212, 72) if df == 0 else (255, 118, 38)))
        put_cell(fc, fr - 2, -124.0, "^" if math.sin(t * 14) > 0 else "'", 255, 242, 148)
        if rng.random() < 0.35:
            fire_embers.append([CAMPFIRE_X + rng.uniform(-8, 8), CAMPFIRE_Y - 12.0, wind * 0.45 + rng.uniform(-12, 12), -rng.uniform(32, 66), rng.uniform(0.6, 1.15)])
        alive_emb = []
        for em in fire_embers:
            em[0] += em[2] * dt
            em[1] += em[3] * dt
            em[4] -= dt
            if em[4] > 0:
                alive_emb.append(em)
                put_cell(int(em[0] // CELL_W), int(em[1] // CELL_H), -122.0, "*" if em[4] > 0.5 else ".", 255 * em[4], 168 * em[4], 54 * em[4])
        fire_embers = alive_emb

        draw_villager_hd(people_surf, put_cell, get_glyph, CAMPFIRE_X - 40, 642, (206, 48, 62), (46, 178, 96), (255, 224, 96), 0.0, 1, False, "warm", t)
        draw_villager_hd(people_surf, put_cell, get_glyph, CAMPFIRE_X + 40, 642, (48, 138, 224), (242, 182, 56), (242, 64, 78), 0.0, -1, False, "warm", t)
        if math.sin(t * 1.4) > -0.2:
            n_ph = (t * 0.45) % 1.0
            nx = CAMPFIRE_X - 24 + math.sin(n_ph * 6.0) * 16.0
            ny = CAMPFIRE_Y - 48 - n_ph * 38.0
            fade = math.sin(n_ph * math.pi)
            put_cell(int(nx // CELL_W), int(ny // CELL_H), -118.0, "d" if int(t * 3) % 2 == 0 else "b", 255 * fade, 232 * fade, 138 * fade)

        # Snowball / ice-ball fight with full-sized 6-row fighters!
        for mx in (132, 240):
            mc, mr = mx // CELL_W, 644 // CELL_H
            for dc in (-1, 0, 1):
                put_cell(mc + dc, mr, 254.0, "=" if dc else "#", 214, 238, 255)
            put_cell(mc, mr - 1, 254.0, "~", 242, 250, 255)

        draw_thrower_hd(people_surf, get_glyph, f_left_x, f_left_y, 1, (232, 58, 72), (82, 214, 255), (255, 232, 118), left_throw_anim[0], duck_left_t)
        draw_thrower_hd(people_surf, get_glyph, f_right_x, f_right_y, -1, (54, 168, 242), (255, 202, 74), (242, 72, 86), right_throw_anim[0], duck_right_t)

        alive_balls = []
        for sb in snowballs:
            sb[5].append((sb[0], sb[1]))
            if len(sb[5]) > 5:
                sb[5].pop(0)
            sb[0] += sb[2] * dt
            sb[1] += sb[3] * dt
            sb[3] += 420.0 * dt
            hit = (sb[4] == 1 and sb[0] >= f_right_x - 10) or (sb[4] == 0 and sb[0] <= f_left_x + 10) or sb[1] >= 648.0
            if hit:
                if sb[4] == 1:
                    duck_right_t = 0.65
                else:
                    duck_left_t = 0.65
                for _ in range(10):
                    ang = rng.uniform(0, math.tau)
                    spd = rng.uniform(32, 88)
                    ice_splashes.append([sb[0], sb[1], math.cos(ang) * spd, math.sin(ang) * spd - 20, rng.uniform(0.35, 0.65)])
            else:
                alive_balls.append(sb)
                for k, (tx, ty) in enumerate(sb[5]):
                    put_cell(int(tx // CELL_W), int(ty // CELL_H), 270.0, "." if k < 3 else "+", 182, 228, 255)
                put_cell(int(sb[0] // CELL_W), int(sb[1] // CELL_H), 276.0, "o", 232, 250, 255)
        snowballs = alive_balls

        alive_ice = []
        for ic in ice_splashes:
            ic[0] += ic[2] * dt
            ic[1] += ic[3] * dt
            ic[3] += 180.0 * dt
            ic[4] -= dt
            if ic[4] > 0:
                alive_ice.append(ic)
                put_cell(int(ic[0] // CELL_W), int(ic[1] // CELL_H), 278.0, "*" if ic[4] > 0.35 else "'", 204, 242, 255)
        ice_splashes = alive_ice

        # Full-sized 5-row running & playing kids (two foreground tag pairs!)
        tag_u = 0.5 - 0.5 * math.cos(t * 0.55)
        tag_dir = 1 if math.sin(t * 0.55) >= 0 else -1
        k1_x = lerp(84.0, 496.0, tag_u)
        k2_x = k1_x - tag_dir * 48.0
        k1_y = 696.0 + math.sin(t * 2.2) * 2.5
        k2_y = 698.0 + math.cos(t * 2.1) * 2.5
        draw_running_kid_hd(people_surf, get_glyph, k1_x, k1_y, tag_dir, (255, 118, 178), (255, 224, 92), (248, 250, 255), t * 13.0, abs(math.sin(t * 6.5)) * 7.0, True)
        draw_running_kid_hd(people_surf, get_glyph, k2_x, k2_y, tag_dir, (78, 212, 134), (242, 62, 74), (255, 224, 96), t * 13.5 + 1.1, abs(math.sin(t * 7.2 + 0.8)) * 6.0, False)

        rk_u = 0.5 - 0.5 * math.cos(t * 0.62 + 1.2)
        rk_dir = 1 if math.sin(t * 0.62 + 1.2) >= 0 else -1
        k3_x = lerp(862.0, 1186.0, rk_u)
        k4_x = k3_x - rk_dir * 44.0
        k3_y = 696.0 + math.sin(rk_u * math.pi) * 6.0
        k4_y = 698.0 + math.sin(rk_u * math.pi) * 6.0
        draw_running_kid_hd(people_surf, get_glyph, k3_x, k3_y, rk_dir, (255, 198, 62), (72, 168, 255), (242, 62, 74), t * 12.6 + 0.5, abs(math.sin(t * 6.2)) * 7.0, True)
        draw_running_kid_hd(people_surf, get_glyph, k4_x, k4_y, rk_dir, (172, 108, 255), (255, 232, 118), (92, 232, 255), t * 13.2 + 1.8, abs(math.sin(t * 6.8 + 0.6)) * 6.0, False)

        if rng.random() < 0.48:
            for kx, ky, kd in ((k1_x, k1_y, tag_dir), (k2_x, k2_y, tag_dir), (k3_x, k3_y, rk_dir), (k4_x, k4_y, rk_dir)):
                if rng.random() < 0.42:
                    foot_dust.append([kx - kd * 12.0, ky - 2.0, -kd * rng.uniform(8, 22), -rng.uniform(10, 22), rng.uniform(0.32, 0.58)])
        alive_fd = []
        for fd in foot_dust:
            fd[0] += fd[2] * dt
            fd[1] += fd[3] * dt
            fd[4] -= dt
            if fd[4] > 0:
                alive_fd.append(fd)
                put_cell(int(fd[0] // CELL_W), int(fd[1] // CELL_H), 298.0, "." if fd[4] < 0.28 else ",", 228, 240, 255)
        foot_dust = alive_fd

        # Full-sized 6-row lantern bearer walking the upper-left lane
        draw_villager_hd(people_surf, put_cell, get_glyph, v1_x, v1_y, (226, 48, 64), (255, 218, 76), (248, 248, 255), t * 6.8, v1_dir, v1_walking, "lantern", t)

        # Animated snowman
        blink = (t % 4.4) > 4.25
        eye_ch = "-" if blink else "o"
        put_cell((SNOWMAN_X - 4) // CELL_W, (SNOWMAN_Y - 81) // CELL_H, -120.0, eye_ch, 18, 22, 32)
        put_cell((SNOWMAN_X + 4) // CELL_W, (SNOWMAN_Y - 81) // CELL_H, -120.0, eye_ch, 18, 22, 32)
        wave_a = -0.65 + math.sin(t * 4.2) * 0.42
        for k in range(1, 5):
            put_cell(int((SNOWMAN_X + 15 + math.cos(wave_a) * k * 6.0) // CELL_W), int((SNOWMAN_Y - 54 + math.sin(wave_a) * k * 6.0) // CELL_H), -118.0, "/" if wave_a < -0.5 else "-", 124, 78, 48)
        for k in range(1, 5):
            put_cell(int((SNOWMAN_X + 8 + k * 4.8 + (wind * 0.08) * k) // CELL_W), int((SNOWMAN_Y - 62 + k * 4.8 + math.sin(t * 5.2 - k * 0.9) * 3.0) // CELL_H), -115.0, "~" if k > 1 else "#", 238, 46, 56)

        alive_dust = []
        for d in santa_dust:
            d[0] += d[2] * dt
            d[1] += d[3] * dt
            d[4] -= dt
            if d[4] > 0:
                alive_dust.append(d)
                f = d[4] / 1.15
                put_cell(int(d[0] // CELL_W), int(d[1] // CELL_H), 260.0, "*" if f > 0.65 else ("+" if f > 0.35 else "."), 255 * f, 224 * f, 120 * f)
        santa_dust = alive_dust

        for sf in snowflakes:
            sf["y"] += sf["speed"] * dt
            sf["x"] += (math.sin(t * 0.9 + sf["phase"]) * sf["drift"] + wind) * dt
            if sf["y"] > HEIGHT + 6:
                sf["y"] = -6
                sf["x"] = rng.uniform(-30, WIDTH)
            if sf["x"] > WIDTH + 6:
                sf["x"] = -6
            put_cell(int(sf["x"] // CELL_W), int(sf["y"] // CELL_H), -240.0 if sf["far"] else 360.0, sf["ch"], 188 if sf["far"] else 238, 208 if sf["far"] else 246, 240 if sf["far"] else 255)

        trunk_c, trunk_r_bot = int(TREE_BASE_X // CELL_W), int(TREE_BASE_Y // CELL_H)
        for rr in range(trunk_r_bot - 5, trunk_r_bot + 1):
            for dc in range(-2, 3):
                put_cell(trunk_c + dc, rr, -80.0, "#" if abs(dc) < 2 else "|", 124, 76, 44)

        # 3D Interactive Particle Christmas Tree
        tree_min_x, tree_max_x = TREE_BASE_X - 245, TREE_BASE_X + 245
        tree_min_y, tree_max_y = TREE_BASE_Y - TREE_H - 35, TREE_BASE_Y + 35

        for p in tree_particles:
            hx, hy, hz, ox, oy, vx, vy, exc, kind, col, size, phase, freq, ang, t_norm = p
            rx = hx * cos_y + hz * sin_y
            rz = -hx * sin_y + hz * cos_y
            scale = CAM_Z / max(180.0, CAM_Z - rz)
            sx = TREE_BASE_X + rx * scale + ox
            sy = TREE_BASE_Y - hy * scale + rz * 0.14 * scale + oy

            wave_boost = 0.0
            for wy, _, wlife in shockwaves:
                dy_w = abs(sy - wy)
                if dy_w < 30.0:
                    wf = (1.0 - dy_w / 30.0) * wlife
                    wave_boost = max(wave_boost, wf)
                    if abs(rx) > 8:
                        vx += (1.0 if rx > 0 else -1.0) * wf * 340.0 * dt
                    exc = min(1.0, exc + wf * 0.65)

            if active_pointers and tree_min_x <= sx <= tree_max_x and tree_min_y <= sy <= tree_max_y:
                for px_p, py_p, rad, force in active_pointers:
                    dx, dy = sx - px_p, sy - py_p
                    d2 = dx * dx + dy * dy
                    if 0.01 < d2 < rad * rad:
                        d = math.sqrt(d2)
                        inv_d = 1.0 / d
                        falloff = 1.0 - d / rad
                        push = falloff * falloff * force
                        nx, ny = dx * inv_d, dy * inv_d
                        vx += (nx - ny * 0.42) * push * dt
                        vy += (ny + nx * 0.42) * push * dt
                        exc = min(1.0, exc + falloff * 0.94)

            if ox != 0.0 or oy != 0.0 or vx != 0.0 or vy != 0.0:
                vx += -ox * SPRING_K * dt
                vy += -oy * SPRING_K * dt
                damp = math.exp(-DAMPING * dt)
                vx *= damp
                vy *= damp
                ox += vx * dt
                oy += vy * dt
                if abs(ox) < 0.08 and abs(oy) < 0.08 and abs(vx) < 0.25 and abs(vy) < 0.25:
                    ox = oy = vx = vy = 0.0

            exc = max(0.0, exc - dt * 1.35)
            p[3], p[4], p[5], p[6], p[7] = ox, oy, vx, vy, exc
            cc, rc = int(sx // CELL_W), int(sy // CELL_H)
            moon_lit = clamp(0.62 + (rx * 0.55 + rz * 0.45) / 225.0)

            if kind == "pine":
                if exc > 0.14:
                    put_cell(cc, rc, rz + 2.0, "*" if exc > 0.48 else "+", *lerp_rgb(col, (255, 246, 188), exc * 0.88))
                else:
                    c = (col[0] * moon_lit, col[1] * moon_lit, col[2] * moon_lit)
                    if size >= 1.0:
                        ch = "*" if moon_lit > 0.72 else "+"
                    elif size >= 0.5:
                        ch = "/" if rx < -24 else ("\\" if rx > 24 else ("^" if phase > 3.1 else "#"))
                    else:
                        ch = "%" if moon_lit > 0.58 else "#"
                    put_cell(cc, rc, rz, ch, *c)
            elif kind == "garland":
                shimmer = 0.68 + 0.32 * math.sin(t * freq + phase)
                c = lerp_rgb(col, (255, 255, 242), exc * 0.85)
                b_f = clamp(moon_lit * shimmer + exc * 0.45)
                put_cell(cc, rc, rz + 3.5, "~" if shimmer < 0.80 else "*", c[0] * b_f, c[1] * b_f, c[2] * b_f)
            elif kind == "ribbon":
                lit = clamp(0.60 + 0.40 * moon_lit + exc * 0.45)
                c = lerp_rgb(col, (255, 232, 162), exc * 0.6)
                put_cell(cc, rc, rz + 4.5, "=" if phase > 3.1 else "#", c[0] * lit, c[1] * lit, c[2] * lit)
            elif kind == "icicle":
                glint = 0.55 + 0.45 * math.sin(t * freq + phase)
                put_cell(cc, rc, rz + 5.5, "|" if glint > 0.55 else ":", col[0] * glint, col[1] * glint, col[2] * glint)
            elif kind == "bauble":
                lit = 0.58 + 0.42 * moon_lit + exc * 0.3
                put_cell(cc, rc, rz + 6.5, "O" if moon_lit > 0.58 else "o", min(255, col[0] * lit), min(255, col[1] * lit), min(255, col[2] * lit))
            elif kind == "light":
                if light_mode == 0:
                    wave = 0.5 + 0.5 * math.sin(t * freq + phase)
                    spark_f = 0.45 if math.sin(t * freq * 1.7 + phase * 3.1) > 0.88 else 0.0
                    intensity = clamp(0.28 + 0.72 * (wave ** 1.6) + spark_f + exc * 0.55 + wave_boost * 0.7)
                    c_out = lerp_rgb(col, (255, 255, 255), 0.24 + 0.62 * intensity)
                elif light_mode == 1:
                    chase = math.sin(t_norm * 18.0 - t * 6.0 + ang * 2.0)
                    intensity = clamp(0.22 + 0.78 * max(0.0, chase) ** 1.4 + exc * 0.55 + wave_boost * 0.7)
                    c_out = lerp_rgb((255, 198, 72) if chase > 0.4 else col, (255, 255, 240), intensity * 0.62)
                elif light_mode == 2:
                    sh = 0.5 + 0.5 * math.sin(t_norm * 9.0 + t * 2.8 + ang)
                    intensity = clamp(0.32 + 0.68 * sh + exc * 0.55 + wave_boost * 0.7)
                    c_out = lerp_rgb(lerp_rgb((72, 238, 224), (178, 122, 255), sh), (255, 255, 255), 0.25 + 0.50 * intensity)
                else:
                    pulse = 0.5 + 0.5 * math.sin(t * 7.5 - t_norm * 11.0)
                    strobe = 0.5 if math.sin(t * 14.0 + phase * 2.5) > 0.90 else 0.0
                    intensity = clamp(0.22 + 0.78 * (pulse ** 2.0) + strobe + exc * 0.55 + wave_boost * 0.8)
                    c_out = lerp_rgb(col, (255, 244, 188), 0.28 + 0.65 * intensity)
                put_cell(cc, rc, rz + 10.5, "@" if intensity > 0.74 else ("*" if intensity > 0.46 else "+"), *c_out)

        draw_star_ascii(put_cell, TREE_BASE_X, TREE_BASE_Y - TREE_H - 16, t)

        # Compact, varied base gifts & dropped gifts
        for i_g, (gx, gy, shape, b_col, r_col, a_col) in enumerate(base_gifts):
            rdx, lpop = 0.0, 0.0
            if popping_gift and popping_gift[0] == 0 and popping_gift[1] == i_g:
                gt = popping_gift[2]
                rdx = math.sin(gt * 38.0) * 4.0 if gt < 0.75 else 0.0
                lpop = math.sin(clamp((gt - 0.75) / 0.90) * math.pi) if gt >= 0.75 else 0.0
            draw_gift_ascii(put_cell, gx, gy, shape, b_col, r_col, a_col, 250.0, rattle_dx=rdx, lid_pop=lpop)

        for i_g, g in enumerate(dropped_gifts):
            rdx, lpop = 0.0, 0.0
            if popping_gift and popping_gift[0] == 1 and popping_gift[1] == i_g:
                gt = popping_gift[2]
                rdx = math.sin(gt * 38.0) * 4.0 if gt < 0.75 else 0.0
                lpop = math.sin(clamp((gt - 0.75) / 0.90) * math.pi) if gt >= 0.75 else 0.0
            draw_gift_ascii(put_cell, g["x"], g["y"], g["shape"], g["body"], g["ribbon"], g["accent"], 252.0, rattle_dx=rdx, lid_pop=lpop)

        alive_gifts = []
        for g in falling_gifts:
            g["y"] += g["vy"] * dt
            sway = math.sin(t * 3.8 + g["phase"]) * 18.0
            g["x"] = lerp(g["x"], g["target_x"], dt * 1.6) + sway * dt * 1.5
            tilt = math.sin(t * 3.8 + g["phase"]) * 14.0
            if g["y"] >= g["land_y"]:
                dropped_gifts.append({
                    "x": g["x"], "y": g["land_y"], "shape": g["shape"],
                    "body": g["body"], "ribbon": g["ribbon"], "accent": g["accent"],
                })
                fox_hop_t = 0.55
                for _ in range(18):
                    ang = rng.uniform(0, math.tau)
                    spd = rng.uniform(45, 132)
                    landing_bursts.append([g["x"], g["land_y"] - 8, math.cos(ang) * spd, math.sin(ang) * spd - 35, rng.uniform(0.45, 0.95),
                                           rng.choice([(255, 224, 92), (255, 92, 102), (112, 232, 255), (255, 255, 255)])])
            else:
                alive_gifts.append(g)
                draw_gift_ascii(put_cell, g["x"], g["y"], g["shape"], g["body"], g["ribbon"], g["accent"], 285.0, parachute=True, tilt=tilt)
        falling_gifts = alive_gifts

        for lst, grav in ((landing_bursts, 180.0), (gift_pop_sparks, 120.0)):
            alive = []
            for b in lst:
                b[0] += b[2] * dt
                b[1] += b[3] * dt
                b[3] += grav * dt
                b[4] -= dt
                if b[4] > 0:
                    alive.append(b)
                    put_cell(int(b[0] // CELL_W), int(b[1] // CELL_H), 295.0, "*" if b[4] > 0.45 else "+", *b[5])
            lst[:] = alive

        for idx in dirty:
            row = idx // COLS
            col = idx - row * COLS
            r, g, b = cell_col[idx]
            dyn_surf.blit(get_glyph(cell_ch[idx], r, g, b), (col * CELL_W, row * CELL_H))
            zbuf[idx] = -9999.0
        dirty.clear()

        # ---- LAYER 7: Two-pass optical neon bloom + crisp ASCII + sharp people & fox ----
        bloom_src.fill((0, 0, 0))
        bloom_src.blit(train_surf, (0, 0))
        if santa_active:
            bloom_src.blit(santa_surf, (int(santa_x - SANTA_OX), int(santa_y - SANTA_OY)))
        bloom_src.blit(dyn_surf, (0, 0))

        small_1 = pygame.transform.smoothscale(bloom_src, (WIDTH // 4, HEIGHT // 4))
        small_2 = pygame.transform.smoothscale(small_1, (WIDTH // 10, HEIGHT // 10))
        bloom_1 = pygame.transform.smoothscale(small_1, (WIDTH, HEIGHT))
        bloom_2 = pygame.transform.smoothscale(small_2, (WIDTH, HEIGHT))

        screen.blit(bloom_2, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        screen.blit(bloom_1, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        screen.blit(dyn_surf, (0, 0))

        # Drawn crisp & un-bloomed with soft cell backings so people & fox never wash out on snow
        render_big_fox(fox_surf, get_glyph, fox_x, fox_y, fox_dir, t * 8.6, fox_moving, fox_hop_y, t)
        screen.blit(fox_surf, (0, 0))
        screen.blit(people_surf, (0, 0))

        for px_p, py_p, _, _ in active_pointers:
            if tree_min_x <= px_p <= tree_max_x and tree_min_y <= py_p <= tree_max_y:
                blit_glow_scaled(screen, cursor_glow, px_p, py_p, 1.0)

        if mode_banner_t > 0:
            mode_banner_t -= dt
            lbl = hint_font.render(f"Tree Lights: {LIGHT_MODES[light_mode]}", True, (255, 232, 148))
            lbl.set_alpha(clamp_byte(215 * clamp(mode_banner_t / 0.8)))
            screen.blit(lbl, (18, 16))

        if t < 11.0:
            hint = hint_font.render(
                "Hover/Drag Tree: Swirl   •   Click/Space: Shockwave   •   L: Light Mode   •   F: Fireworks   •   R: Replay   •   Esc: Quit",
                True,
                (218, 226, 244),
            )
            hint.set_alpha(clamp_byte(195 * clamp((11.0 - t) / 1.8)))
            screen.blit(hint, (18, HEIGHT - 28))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
