"""Read MAME's snapshots and write contact sheets."""
import struct
import zlib


def read(path):
    """Return width, height and rows of RGB bytes."""
    data, pos, idat, palette = path.read_bytes(), 8, b"", None
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            w, h, depth, colour = struct.unpack(">IIBB", body[:10])
        elif kind == b"PLTE":
            palette = body
        elif kind == b"IDAT":
            idat += body
        pos += 12 + n
    assert depth == 8, f"{path}: {depth} bits per channel"
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colour]
    raw, stride, prev, rows = zlib.decompress(idat), w * bpp, None, []
    prev = bytearray(stride)
    for y in range(h):
        start = y * (stride + 1)
        kind, line = raw[start], bytearray(raw[start + 1:start + 1 + stride])
        for i in range(stride if kind else 0):
            left = line[i - bpp] if i >= bpp else 0
            up, corner = prev[i], prev[i - bpp] if i >= bpp else 0
            if kind == 1:
                add = left
            elif kind == 2:
                add = up
            elif kind == 3:
                add = left + up >> 1
            else:
                p = left + up - corner
                add = min((left, up, corner), key=lambda v: abs(p - v))
            line[i] = line[i] + add & 255
        prev = line
        if colour == 3:
            line = b"".join(palette[v * 3:v * 3 + 3] for v in line)
        elif bpp == 4:
            line = b"".join(line[i:i + 3] for i in range(0, stride, 4))
        elif bpp < 3:
            line = b"".join(line[i:i + 1] * 3 for i in range(0, stride, bpp))
        rows.append(bytes(line))
    return w, h, rows


def write(path, w, h, rows):
    def chunk(kind, body):
        crc = zlib.crc32(kind + body)
        return struct.pack(">I", len(body)) + kind + body + struct.pack(
            ">I", crc)
    raw = b"".join(b"\0" + bytes(r) for r in rows)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(
        b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(
        b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def scale(picture, w, h):
    """Resize by averaging source pixels."""
    sw, sh, rows = picture
    xs = [(x * sw // w, max(x * sw // w + 1, (x + 1) * sw // w))
          for x in range(w)]
    out = []
    for y in range(h):
        y0 = y * sh // h
        y1 = max(y0 + 1, (y + 1) * sh // h)
        line = bytearray()
        for x0, x1 in xs:
            n = (y1 - y0) * (x1 - x0)
            for c in range(3):
                line.append(sum(rows[j][i * 3 + c] for j in range(y0, y1)
                                for i in range(x0, x1)) // n)
        out.append(line)
    return w, h, out
