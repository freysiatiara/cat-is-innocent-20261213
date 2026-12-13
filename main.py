#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

A small orange cat sits primly with its eyes closed, the picture of
innocence.  Behind it, its own giant shadow on the wall tells the
truth: the shadow-cat is mid-pounce with a goldfish clamped in its
jaws.  Flat vector style, drawn with a tiny stdlib rasterizer
(supersampled 2x, PNG encoded with zlib).  No text anywhere.
"""
import math
import os
import struct
import sys
import zlib

SIZE = 1024
SS = 2
W = SIZE * SS
H = SIZE * SS

# palette
WALL_TOP = (250, 238, 214)
WALL_BOT = (243, 222, 190)
FLOOR = (196, 144, 96)
FLOOR_DARK = (176, 124, 78)
FLOOR_LINE = (158, 108, 64)
SHADOW = (80, 70, 100)
CAT = (238, 140, 52)
CAT_DARK = (205, 104, 34)
CAT_CREAM = (252, 231, 199)
CAT_PINK = (240, 150, 150)
INK = (70, 44, 30)
FISH = (250, 176, 32)
FISH_DARK = (232, 138, 20)
WHITE = (255, 252, 246)

buf = bytearray(W * H * 3)


def put(x, y, color, alpha=1.0):
    if x < 0 or y < 0 or x >= W or y >= H:
        return
    i = (y * W + x) * 3
    if alpha >= 1.0:
        buf[i] = color[0]
        buf[i + 1] = color[1]
        buf[i + 2] = color[2]
    else:
        buf[i] = int(buf[i] * (1 - alpha) + color[0] * alpha)
        buf[i + 1] = int(buf[i + 1] * (1 - alpha) + color[1] * alpha)
        buf[i + 2] = int(buf[i + 2] * (1 - alpha) + color[2] * alpha)


def S(v):
    return v * SS


def fill_rect(x0, y0, x1, y1, color, alpha=1.0):
    xa, xb = max(0, S(x0)), min(W, S(x1))
    if alpha >= 1.0:
        row = bytes(color) * (xb - xa)
        for y in range(max(0, S(y0)), min(H, S(y1))):
            i = (y * W + xa) * 3
            buf[i:i + len(row)] = row
    else:
        for y in range(max(0, S(y0)), min(H, S(y1))):
            for x in range(xa, xb):
                put(x, y, color, alpha)


def fill_poly(pts, color, alpha=1.0):
    p = [(S(x), S(y)) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)))
    n = len(p)
    for y in range(y0, y1 + 1):
        nodes = []
        for i in range(n):
            x1, yy1 = p[i]
            x2, yy2 = p[(i + 1) % n]
            if yy1 == yy2:
                continue
            if min(yy1, yy2) <= y < max(yy1, yy2):
                nodes.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            xa = max(0, int(math.ceil(nodes[i])))
            xb = min(W - 1, int(math.floor(nodes[i + 1])))
            for x in range(xa, xb + 1):
                put(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
    cx, cy, rx, ry = S(cx), S(cy), S(rx), S(ry)
    ca, sa = math.cos(rot), math.sin(rot)
    # quadratic in dx for each row: A dx^2 + B dx + C <= 1
    A = (ca / rx) ** 2 + (sa / ry) ** 2
    yext = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
    for y in range(max(0, int(cy - yext)), min(H, int(cy + yext) + 1)):
        dy = y - cy
        B = 2 * dy * (ca * sa / rx ** 2 - sa * ca / ry ** 2)
        C = (dy * sa / rx) ** 2 + (dy * ca / ry) ** 2 - 1.0
        disc = B * B - 4 * A * C
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        xa = max(0, int(math.ceil(cx + (-B - sq) / (2 * A))))
        xb = min(W - 1, int(math.floor(cx + (-B + sq) / (2 * A))))
        if alpha >= 1.0:
            i = (y * W + xa) * 3
            buf[i:i + (xb - xa + 1) * 3] = bytes(color) * (xb - xa + 1)
        else:
            for x in range(xa, xb + 1):
                put(x, y, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def thick_line(p1, p2, width, color, alpha=1.0):
    x1, y1 = S(p1[0]), S(p1[1])
    x2, y2 = S(p2[0]), S(p2[1])
    hw = S(width) / 2.0
    dx, dy = x2 - x1, y2 - y1
    length2 = dx * dx + dy * dy or 1.0
    for y in range(max(0, int(min(y1, y2) - hw)), min(H, int(max(y1, y2) + hw) + 1)):
        for x in range(max(0, int(min(x1, x2) - hw)), min(W, int(max(x1, x2) + hw) + 1)):
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length2))
            px, py = x1 + t * dx, y1 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= hw * hw:
                put(x, y, color, alpha)


def thick_path(pts, width, color, alpha=1.0):
    for a, b in zip(pts, pts[1:]):
        thick_line(a, b, width, color, alpha)


def bez(p0, p1, p2, steps=28):
    out = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        out.append((x, y))
    return out


def arc(cx, cy, rx, ry, a0, a1, steps=36):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
             cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
            for i in range(steps + 1)]


def lerp(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def draw():
    horizon = 712
    # wall gradient
    for y in range(0, horizon, 4):
        fill_rect(0, y, SIZE, y + 4, lerp(WALL_TOP, WALL_BOT, y / horizon))
    # warm light glow from the left
    for r in range(560, 0, -80):
        ellipse(-60, 300, r, r * 0.85, (255, 244, 200), alpha=0.06)
    # skirting board
    fill_rect(0, horizon - 14, SIZE, horizon, (232, 205, 168))
    fill_rect(0, horizon - 14, SIZE, horizon - 10, (214, 184, 142))
    # wooden floor with plank seams
    fill_rect(0, horizon, SIZE, SIZE, FLOOR)
    for i, y in enumerate(range(horizon + 46, SIZE, 62)):
        fill_rect(0, y, SIZE, y + 3, FLOOR_LINE)
        fill_rect(0, y + 3, SIZE, y + 30, FLOOR_DARK, alpha=0.18)
    for x in range(120, SIZE, 260):
        thick_line((x, horizon), (x - 90, SIZE), 3, FLOOR_LINE, alpha=0.55)

    # ---------- the guilty shadow on the wall ----------
    a = 1.0
    # huge curled tail sweeping up at the left of the shadow
    tail = bez((478, 330), (330, 300), (352, 128)) + bez((352, 128), (362, 62), (448, 66))[1:]
    thick_path(tail, 56, SHADOW, a)
    # hind leg trailing down-left, paw splayed
    thick_path(bez((520, 420), (452, 512), (408, 596)), 62, SHADOW, a)
    ellipse(398, 606, 46, 30, SHADOW, a, rot=0.5)
    # arched body, mid-pounce, tilted down toward the head
    ellipse(648, 332, 238, 128, SHADOW, a, rot=0.30)
    # belly/chest mass
    ellipse(742, 392, 150, 104, SHADOW, a, rot=0.30)
    # front leg reaching down, paw open
    thick_path(bez((726, 446), (716, 540), (742, 622)), 56, SHADOW, a)
    ellipse(750, 632, 44, 30, SHADOW, a, rot=-0.3)
    # head
    circle(852, 300, 102, SHADOW, a)
    # pointed ears, flattened back in the pounce
    fill_poly([(786, 238), (768, 128), (852, 196)], SHADOW, a)
    fill_poly([(862, 204), (902, 108), (934, 222)], SHADOW, a)
    # muzzle jutting right-down, jaws around the fish
    ellipse(930, 352, 66, 52, SHADOW, a, rot=0.45)
    # raised clawing foreleg beside the head
    thick_path(bez((806, 420), (902, 470), (962, 452)), 52, SHADOW, a)
    circle(968, 450, 34, SHADOW, a)
    for dx, dy in ((-6, -34), (16, -30), (32, -16)):
        thick_line((968, 450), (968 + dx, 450 + dy), 11, SHADOW, a)

    # the goldfish clamped in the shadow's jaws: the one bright thing
    # in the silhouette.  Body hangs down-right from the muzzle.
    fish_body = bez((918, 392), (1004, 420), (986, 512)) + \
        bez((986, 512), (936, 540), (896, 470))[1:] + \
        bez((896, 470), (884, 424), (918, 392))[1:]
    fill_poly(fish_body, FISH)
    # forked tail fin at the bottom
    fill_poly([(946, 516), (896, 600), (946, 574), (992, 606), (978, 520)], FISH_DARK)
    # side fin
    fill_poly([(934, 458), (896, 484), (938, 494)], FISH_DARK)
    # gill curve + scales hint
    thick_path(arc(938, 446, 34, 44, -1.2, 1.2), 6, FISH_DARK)
    thick_path(arc(962, 492, 26, 32, -1.1, 1.1), 5, FISH_DARK, alpha=0.7)
    # round startled eye near the jaws
    circle(930, 420, 13, WHITE)
    circle(932, 422, 6.5, INK)
    # little mouth O at the top of the fish
    circle(916, 398, 7, FISH_DARK)

    # ---------- the innocent cat ----------
    cx, base = 308, 906
    # soft contact shadow on the floor
    ellipse(cx + 16, base + 8, 196, 34, (120, 76, 44), alpha=0.35)
    # tail curled neatly around the feet
    tail_pts = arc(cx, base - 66, 168, 74, math.radians(168), math.radians(392))
    thick_path(tail_pts, 44, CAT)
    # tail tip stripes
    for ang in (352, 368, 384):
        px = cx + 168 * math.cos(math.radians(ang))
        py = base - 66 + 74 * math.sin(math.radians(ang))
        circle(px, py, 15, CAT_DARK, alpha=0.85)
    # sitting body: a prim pear
    ellipse(cx, base - 196, 148, 196, CAT)
    ellipse(cx, base - 120, 158, 128, CAT)
    # cream belly bib
    ellipse(cx, base - 168, 88, 140, CAT_CREAM)
    # haunch curves
    ellipse(cx - 118, base - 92, 62, 96, CAT, rot=0.25)
    ellipse(cx + 118, base - 92, 62, 96, CAT, rot=-0.25)
    # short stripes tucked inside each haunch
    for sgn in (-1, 1):
        for dy in (-150, -116):
            thick_path(arc(cx + sgn * 116, base + dy, 30, 40,
                           math.radians(210), math.radians(330)), 11,
                       CAT_DARK, alpha=0.75)
    # two front legs, perfectly parallel, paws together
    for sgn in (-1, 1):
        lx = cx + sgn * 40
        thick_line((lx, base - 218), (lx, base - 26), 52, CAT)
        ellipse(lx, base - 18, 34, 22, CAT_CREAM)
        thick_line((lx - 10, base - 34), (lx - 10, base - 12), 4, CAT_DARK, alpha=0.6)
        thick_line((lx + 10, base - 34), (lx + 10, base - 12), 4, CAT_DARK, alpha=0.6)
    # tail wrapped neatly around the front of the feet, tip striped
    wrap = arc(cx, base - 58, 152, 56, math.radians(24), math.radians(156))
    thick_path(wrap, 42, (222, 120, 42))
    for ang in (36, 52):
        px = cx + 152 * math.cos(math.radians(ang))
        py = base - 58 + 56 * math.sin(math.radians(ang))
        circle(px, py, 11, CAT_DARK, alpha=0.85)
    # paws back on top of the tail wrap
    for sgn in (-1, 1):
        lx = cx + sgn * 40
        ellipse(lx, base - 18, 34, 22, CAT_CREAM)
        thick_line((lx - 10, base - 34), (lx - 10, base - 12), 4, CAT_DARK, alpha=0.6)
        thick_line((lx + 10, base - 34), (lx + 10, base - 12), 4, CAT_DARK, alpha=0.6)
    # head, chin lifted
    hy = base - 448
    # ears
    fill_poly([(cx - 104, hy - 62), (cx - 122, hy - 168), (cx - 28, hy - 104)], CAT)
    fill_poly([(cx + 104, hy - 62), (cx + 122, hy - 168), (cx + 28, hy - 104)], CAT)
    fill_poly([(cx - 96, hy - 82), (cx - 106, hy - 140), (cx - 48, hy - 100)], CAT_PINK)
    fill_poly([(cx + 96, hy - 82), (cx + 106, hy - 140), (cx + 48, hy - 100)], CAT_PINK)
    circle(cx, hy, 128, CAT)
    ellipse(cx, hy + 58, 92, 74, CAT_CREAM)  # muzzle/chin cream
    # forehead stripes
    for dx in (-44, 0, 44):
        thick_line((cx + dx, hy - 122), (cx + dx, hy - 82), 12, CAT_DARK, alpha=0.85)
    # cheek stripes
    for sgn in (-1, 1):
        thick_line((cx + sgn * 122, hy + 6), (cx + sgn * 88, hy + 16), 10, CAT_DARK, alpha=0.8)
        thick_line((cx + sgn * 116, hy + 38), (cx + sgn * 86, hy + 44), 10, CAT_DARK, alpha=0.8)
    # serenely closed eyes: satisfied downward arcs
    for sgn in (-1, 1):
        ex = cx + sgn * 52
        thick_path(arc(ex, hy - 18, 30, 22, math.radians(15), math.radians(165)),
                   8, INK)
    # tiny nose and small prim mouth
    fill_poly([(cx - 11, hy + 34), (cx + 11, hy + 34), (cx, hy + 48)], CAT_PINK)
    thick_path(arc(cx - 13, hy + 48, 13, 10, math.radians(0), math.radians(150)), 5, INK)
    thick_path(arc(cx + 13, hy + 48, 13, 10, math.radians(30), math.radians(180)), 5, INK)
    # whiskers
    for sgn in (-1, 1):
        for i, dy in enumerate((-6, 8, 22)):
            thick_line((cx + sgn * 56, hy + 38 + dy),
                       (cx + sgn * 168, hy + 26 + dy * 2), 4, WHITE, alpha=0.9)


def downsample():
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        for x in range(SIZE):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            o = (y * SIZE + x) * 3
            n = SS * SS
            out[o] = r // n
            out[o + 1] = g // n
            out[o + 2] = b // n
    return bytes(out)


def encode_png(rgb):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    draw()
    data = encode_png(downsample())
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(data)
    os.chmod(out_path, 0o644)


if __name__ == "__main__":
    main()
