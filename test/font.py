"""Stand-in character ROMs, built from the project's own font."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from asm.core import read_font  # noqa: E402

FONT = bytes(read_font(ROOT / "src" / "font.txt"))


def glyphs(font, count):
    """`count` glyphs in ASCII order, 8 bytes each."""
    out = bytearray(count * 8)
    out[0x100:0x300] = font
    for code, picture in (ord("\\"), "!"), (ord("="), '"'):
        at = (ord(picture) - 0x20) * 8
        out[code * 8:code * 8 + 8] = font[at:at + 8]
    return bytes(out)


def bits_reversed(data):
    return bytes(int(f"{b:08b}"[::-1], 2) for b in data)


def apple2e_font(font):
    """Rows are bit reversed and inverted, and codes from $80 are normal."""
    ascii_set = glyphs(font, 128)
    out = bytearray(b"\xff" * 4096)
    for code in range(256):
        char = code & 0x7F
        if code < 0x80:
            char = code & 0x3F | (0 if code & 0x20 else 0x40)
        rows = bits_reversed(ascii_set[char * 8:char * 8 + 8])
        flip = 0xFF if code >= 0x80 else 0
        out[code * 8:code * 8 + 8] = bytes(b ^ flip for b in rows)
    return bytes(out)


def cga_font(font):
    """The CGA's 8x8 set is the ROM's last 2KB. The MDA reads the top eight
    rows of its glyphs from the first 2KB. Codes the image uses beyond ASCII
    are drawn like the PC's own."""
    out = bytearray(glyphs(font, 256))
    for code, rows in {
            0x04: "10387cfe7c381000", 0x0F: "995a3ce7e73c5a99",
            0x5C: "c06030180c060200", 0x2F: "060c183060c08000",
            0xB1: "55aa55aa55aa55aa", 0xB2: "dbeedb77dbeedb77",
            0xDC: "00000000ffffffff", 0xFA: "0000001818000000"}.items():
        out[code * 8:code * 8 + 8] = bytes.fromhex(rows)
    return bytes(out + bytearray(0x1000) + out)


def apple2p_font(font):
    """64 glyphs in the order @ A-Z [ \\ ] ^ _ space ! ... ?, four times."""
    ascii_set = glyphs(font, 128)
    rows = ascii_set[0x200:0x300] + ascii_set[0x100:0x200]
    return bytes(b >> 1 for b in rows) * 4


def cd2650_font(font):
    """64 glyphs, with the character code's bits wired 2, 1, 0, 3, 4, 5."""
    ascii_set = glyphs(font, 128)
    out = bytearray(512)
    for char in range(0x20, 0x60):
        code = sum((char >> bit & 1) << 5 - at
                   for at, bit in enumerate((2, 1, 0, 3, 4, 5)))
        out[code * 8:code * 8 + 8] = ascii_set[char * 8:char * 8 + 8]
    return bytes(out)


def narrow(rows):
    """Squeeze the font's letters into six columns by dropping the third."""
    return bytes((b & 0xC0 | b << 1 & 0x3C) >> 2 for b in rows)


def vt102_font(font):
    """Sixteen rows a glyph, with the DEC graphics the image uses."""
    ascii_set = bytearray(glyphs(font, 128))
    ascii_set[0x08:0x10] = bytes.fromhex("10387cfe7c381000")
    ascii_set[0x10:0x18] = bytes.fromhex("55aa55aa55aa55aa")
    return b"".join(ascii_set[c * 8:c * 8 + 8] + bytes(8)
                    for c in range(128))
