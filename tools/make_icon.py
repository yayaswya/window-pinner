# -*- coding: utf-8 -*-
"""生成 app.ico：深色圆角底 + 蓝色双窗口图形（16/32/48/64/128）。"""

import os
import struct

BG = (0x12, 0x16, 0x1d)
BORDER = (0x2b, 0x34, 0x44)
ACCENT = (0x4c, 0x8d, 0xff)
LIGHT = (0xe8, 0xf0, 0xff)


def in_rr(nx, ny, x0, y0, x1, y1, r):
    if not (x0 <= nx <= x1 and y0 <= ny <= y1):
        return False
    cx = min(max(nx, x0 + r), x1 - r)
    cy = min(max(ny, y0 + r), y1 - r)
    dx = nx - cx
    dy = ny - cy
    return dx * dx + dy * dy <= r * r


def color_at(nx, ny, px):
    border_w = 1.4 / px
    if not in_rr(nx, ny, 0.03, 0.03, 0.97, 0.97, 0.22):
        return None
    if not in_rr(nx, ny, 0.03 + border_w, 0.03 + border_w,
                 0.97 - border_w, 0.97 - border_w, 0.22):
        return BORDER
    # 后窗口（描边）
    w = 1.8 / px
    if in_rr(nx, ny, 0.16, 0.34, 0.62, 0.84, 0.07):
        if not in_rr(nx, ny, 0.16 + w, 0.34 + w, 0.62 - w, 0.84 - w, 0.07 - w):
            return ACCENT
    # 前窗口（填充，带标题条）
    if in_rr(nx, ny, 0.38, 0.16, 0.86, 0.66, 0.07):
        if ny <= 0.16 + 0.085:
            return LIGHT
        return ACCENT
    return BG


def render(size, ss=4):
    px = size
    rows = []
    for y in range(px):
        row = []
        for x in range(px):
            acc = [0.0, 0.0, 0.0, 0.0]
            for sy in range(ss):
                for sx in range(ss):
                    nx = (x + (sx + 0.5) / ss) / px
                    ny = (y + (sy + 0.5) / ss) / px
                    c = color_at(nx, ny, px)
                    if c is not None:
                        acc[0] += c[0]
                        acc[1] += c[1]
                        acc[2] += c[2]
                        acc[3] += 1.0
            n = float(ss * ss)
            a = acc[3] / n
            if a <= 0:
                row.append((0, 0, 0, 0))
            else:
                row.append((int(acc[0] / acc[3] + 0.5),
                            int(acc[1] / acc[3] + 0.5),
                            int(acc[2] / acc[3] + 0.5),
                            int(a * 255 + 0.5)))
        rows.append(row)
    return rows


def bmp_dib(rows):
    h = len(rows)
    w = len(rows[0])
    header = struct.pack('<IiiHHIIiiII', 40, w, h * 2, 1, 32, 0,
                         w * h * 4 + ((w + 31) // 32) * 4 * h, 0, 0, 0, 0)
    pixels = bytearray()
    for y in range(h - 1, -1, -1):
        for (r, g, b, a) in rows[y]:
            pixels += bytes((b, g, r, a))
    mask_row = ((w + 31) // 32) * 4
    mask = b'\x00' * (mask_row * h)
    return header + bytes(pixels) + mask


def main():
    sizes = [16, 32, 48, 64, 128]
    images = []
    for s in sizes:
        images.append((s, bmp_dib(render(s))))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app.ico')
    out = os.path.abspath(out)
    parts = []
    offset = 6 + 16 * len(images)
    for (s, data) in images:
        parts.append(struct.pack('<BBBBHHII', s % 256, s % 256, 0, 0, 1, 32,
                                 len(data), offset))
        offset += len(data)
    with open(out, 'wb') as f:
        f.write(struct.pack('<HHH', 0, 1, len(images)))
        for p in parts:
            f.write(p)
        for (s, data) in images:
            f.write(data)
    print('wrote', out, os.path.getsize(out), 'bytes')


if __name__ == '__main__':
    main()
