"""RLESprite16 (ILB image type 17) codec for any shape, and the half-size twin of a sprite.

ilb_rle16.py reads hex tiles, which have one literal span per row.  Structure sprites have many, so
this module reads the general form (2026-12-10).  The pixel data covers the clip rectangle, one
record per row, top to bottom:

    u32 reclen                ; bytes in this record, including itself
    then u16 values:          ; a value equal to the image's transparent colour is followed by a
                              ; u16 byte count of transparent pixels; any other value is one pixel
    padding to 4 bytes        ; the transparent colour again (vanilla's files pad with it, not 0)

encode(decode(x)) == x for all 7152 type-17 images in the vanilla and AoWx 1.37.434 Images trees.

halve() makes the `_` twin (07-ui.md section 7.1): canvas ceil(w/2) x ceil(h/2), each pixel opaque
when at least two of its four source pixels are, coloured by their mean; the clip becomes the
opaque bounding box.  Against vanilla's own Str_bldg/Str_tele/Str_cave/Str_aren/Str_elvc twins the
opacity agrees on 95.5 % of pixels (vanilla's resampler is unknown).
"""
import struct


def decode(data, clipw, cliph, key):
    """-> (rows, bytes used); a row is a list of RGB565 values, None where transparent"""
    rows, p = [], 0
    for _ in range(cliph):
        reclen = struct.unpack_from("<I", data, p)[0]
        q, end, row = p + 4, p + reclen, []
        while q < end:
            v = struct.unpack_from("<H", data, q)[0]
            q += 2
            if v == key:
                n = struct.unpack_from("<H", data, q)[0]
                q += 2
                assert n % 2 == 0, "odd transparent run"
                row += [None] * (n // 2)
            else:
                row.append(v)
        assert len(row) == clipw, (len(row), clipw)
        rows.append(row)
        p = (p + reclen + 3) & ~3
    return rows, p


def encode(rows, key):
    out = bytearray()
    for row in rows:
        body, i, n = bytearray(), 0, len(row)
        while i < n:
            if row[i] is None:
                j = i
                while j < n and row[j] is None:
                    j += 1
                body += struct.pack("<HH", key, 2 * (j - i))
                i = j
            else:
                body += struct.pack("<H", row[i])
                i += 1
        rec = struct.pack("<I", 4 + len(body)) + body
        out += rec + (struct.pack("<H", key) if len(rec) % 4 else b"")
    return bytes(out)


def c565(v):
    return ((v >> 11) & 31) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31


def p565(r, g, b):
    return ((r * 31 + 127) // 255) << 11 | ((g * 63 + 127) // 255) << 5 | ((b * 31 + 127) // 255)


def halve(rows, w, h, clipx, clipy, key, need=2):
    """full-size sprite -> (w2, h2, clipx2, clipy2, rows2); no pixel equals key"""
    w2, h2 = (w + 1) // 2, (h + 1) // 2
    cw, ch = len(rows[0]), len(rows)

    def px(x, y):
        return rows[y - clipy][x - clipx] if clipx <= x < clipx + cw and clipy <= y < clipy + ch else None

    grid = [[None] * w2 for _ in range(h2)]
    for Y in range(h2):
        for X in range(w2):
            op = [c565(v) for v in (px(x, y) for y in (2 * Y, 2 * Y + 1) for x in (2 * X, 2 * X + 1))
                  if v is not None]
            if len(op) >= need:
                v = p565(*(sum(c[k] for c in op) // len(op) for k in range(3)))
                grid[Y][X] = v if v != key else v ^ 0x20     # nudge green off the transparent key
    ys = [y for y in range(h2) if any(v is not None for v in grid[y])]
    xs = [x for x in range(w2) if any(grid[y][x] is not None for y in range(h2))]
    if not ys:
        return w2, h2, 0, 0, [[None]]
    x0, x1, y0, y1 = min(xs), max(xs) + 1, min(ys), max(ys) + 1
    return w2, h2, x0, y0, [row[x0:x1] for row in grid[y0:y1]]
