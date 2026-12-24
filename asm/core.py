"""An assembler for several CPUs sharing one ROM image."""
import re
from importlib import import_module

SIZE = 0x2000


class AsmError(Exception):
    pass


def split_operands(text):
    out, depth, quote, cur = [], 0, None, ""
    for ch in text:
        if quote:
            quote = None if ch == quote else quote
        elif ch in "\"'":
            quote = ch
        elif ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == "," and not depth and not quote:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def strip_comment(line):
    quote = None
    for i, ch in enumerate(line):
        if quote:
            quote = None if ch == quote else quote
        elif ch in "\"'":
            quote = ch
        elif ch == ";":
            return line[:i]
    return line


TOKEN = re.compile(
    r"'(?P<chr>.)'|\$(?P<hex>[0-9A-Fa-f]+)|%(?P<bin>[01]+)|"
    r"(?P<num>\d\w*)|(?P<local>\.[A-Za-z_]\w*)|(?P<name>[A-Za-z_]\w*)|"
    r"(?P<pc>\*(?=\s*(?:$|[-+])))|(?P<op><<|>>|[-+*/&|^~()%])|(?P<ws>\s+)")

FUNCS = {"lo": lambda v: v & 0xFF, "hi": lambda v: v >> 8 & 0xFF,
         "hi16": lambda v: v >> 16}

# Keeps every picture character in $20-$2F.
PICTURE = str.maketrans("\\=", "!\"")


def read_font(path):
    """64 glyphs drawn eight across, each band headed by its characters."""
    lines = path.read_text().splitlines()
    return [int(lines[band * 9 + 1 + y][x * 11:x * 11 + 8]
                .replace(".", "0").replace("#", "1"), 2)
            for band in range(8) for x in range(8) for y in range(8)]


class Assembler:
    def __init__(self):
        self.symbols = {}
        self.exported = set()
        self.passno = 0

    # -- symbols -----------------------------------------------------------

    def key(self, name):
        if name.startswith("."):
            return f"{self.file}:{self.parent}{name}"
        return name if name in self.exported else f"{self.file}:{name}"

    def lookup(self, name):
        sym = self.symbols.get(self.key(name), self.symbols.get(name))
        if sym is None:
            if self.final:
                raise AsmError(f"undefined symbol {name}")
            return self.base + SIZE - 1
        kind, value = sym
        return value + self.base if kind == "label" else value

    def define(self, name, kind, value, export=False):
        if export:
            self.exported.add(name)
        key = self.key(name)
        if key in self.seen:
            raise AsmError(f"{name} defined twice")
        self.seen.add(key)
        if self.symbols.get(key) != (kind, value):
            self.changed = True
        self.symbols[key] = (kind, value)

    def ev(self, text):
        out, pos, text = [], 0, text.strip()
        while pos < len(text):
            m = TOKEN.match(text, pos)
            if not m:
                raise AsmError(f"bad expression: {text}")
            pos, kind, tok = m.end(), m.lastgroup, m.group(m.lastgroup)
            if kind == "chr":
                out.append(str(ord(tok)))
            elif kind == "hex":
                out.append(str(int(tok, 16)))
            elif kind == "bin":
                out.append(str(int(tok, 2)))
            elif kind == "num":
                out.append(str(int(tok, 0)))
            elif kind == "pc":
                out.append(str(self.pc))
            elif kind == "name" and tok in FUNCS:
                out.append(tok)
            elif kind in ("name", "local"):
                out.append(str(self.lookup(tok)))
            else:
                out.append("//" if tok == "/" else tok)
        if not out:
            raise AsmError("missing operand")
        try:
            return eval(" ".join(out), {"__builtins__": {}}, FUNCS)
        except SyntaxError:
            raise AsmError(f"bad expression: {text}") from None

    # -- helpers for the CPU encoders ---------------------------------------

    def byte(self, text):
        v = self.ev(text)
        if self.final and not -128 <= v <= 255:
            raise AsmError(f"{text} = {v} doesn't fit in a byte")
        return v & 0xFF

    def word(self, text):
        v = self.ev(text)
        if self.final and not -32768 <= v <= 65535:
            raise AsmError(f"{text} = {v} doesn't fit in 16 bits")
        return v & 0xFFFF

    def rel(self, text, after, bits=8, scale=1):
        """Branch displacement from the address `after` bytes past this one."""
        d = self.ev(text) - (self.pc + after)
        if self.final and d % scale:
            raise AsmError(f"misaligned branch to {text}")
        d //= scale
        lim = 1 << bits - 1
        if not -lim <= d < lim:
            if self.final:
                raise AsmError(f"branch to {text} out of range by {d}")
            d = 0
        return d & (1 << bits) - 1

    def be(self, v):
        return [v >> 8 & 0xFF, v & 0xFF]

    def le(self, v):
        return [v & 0xFF, v >> 8 & 0xFF]

    # -- output -------------------------------------------------------------

    def emit(self, data, text=None):
        for i, b in enumerate(data):
            at = self.offset + i
            if not 0 <= at < SIZE:
                raise AsmError(f"offset {at:#x} is outside the ROM")
            old = self.image[at]
            if (self.final and old is not None
                    and (not self.shared or old != b)):
                raise AsmError(f"offset {at:#06x} already holds {old:02X}, "
                               f"new value {b:02X}")
            self.image[at] = b
        if data:
            self.listing.append(
                (self.offset, len(data), self.section, self.pc, text))
        self.offset += len(data)

    @property
    def pc(self):
        return self.base + self.offset

    # -- source -------------------------------------------------------------

    def directive(self, op, args):
        ops = split_operands(args)
        if op == ".cpu":
            self.section = ops[0]
            self.cpu = import_module(f"asm.{ops[0]}")
            self.base = self.ev(ops[1]) if len(ops) > 1 else 0
        elif op == ".base":
            self.base = self.ev(ops[0])
        elif op == ".section":
            self.section = ops[0]
        elif op == ".org":
            self.offset = self.ev(ops[0])
        elif op == ".at":
            self.offset = self.ev(ops[0]) - self.base
        elif op == ".shared":
            self.shared = ops[0] == "on"
        elif op == ".byte":
            data = []
            for o in ops:
                if o[0] == '"':
                    data += o[1:-1].encode("ascii")
                else:
                    data.append(self.byte(o))
            self.emit(data, f"{op} {args}")
        elif op == ".word":
            order = self.be if self.cpu.BIG_ENDIAN else self.le
            self.emit([b for o in ops for b in order(self.word(o))],
                      f"{op} {args}")
        elif op == ".picture":
            row = ops[0][1:-1].translate(PICTURE)
            self.emit(row.encode("ascii"), f"{op} {args}")
        elif op == ".font":
            self.emit(read_font(self.path.with_name(ops[0].strip('"'))),
                      f"{op} {args}")
        else:
            raise AsmError(f"unknown directive {op}")

    def line(self, text):
        text = strip_comment(text).strip()
        m = re.match(r"(\.?[A-Za-z_]\w*)(::?)\s*", text)
        if m:
            name = m.group(1)
            if not name.startswith("."):
                self.parent = name
            self.define(name, "label", self.offset, m.group(2) == "::")
            text = text[m.end():]
        if not text:
            return
        m = re.match(r"([A-Za-z_]\w*)\s*(==?)\s*(.+)", text)
        if m:
            self.define(m.group(1), "const", self.ev(m.group(3)),
                        m.group(2) == "==")
            return
        op, _, args = text.partition(" ")
        args = args.strip()
        if op.startswith("."):
            self.directive(op, args)
        else:
            data = self.cpu.encode(self, op.lower(), split_operands(args))
            self.emit(data, text)

    def assemble(self, files):
        self.final = False
        for self.passno in range(1, 12):
            self.image, self.seen = [None] * SIZE, set()
            self.changed = False
            self.listing = []
            for path in files:
                self.path, self.file, self.parent = path, path.stem, ""
                self.base = self.offset = 0
                self.cpu, self.section, self.shared = None, "data", False
                for n, text in enumerate(path.read_text().splitlines(), 1):
                    try:
                        self.line(text)
                    except AsmError as e:
                        raise SystemExit(f"{path}:{n}: {e}\n    {text}")
                    except Exception:
                        print(f"{path}:{n}: {text}")
                        raise
            if self.final and self.changed:
                break
            if self.final:
                return self.image
            self.final = not self.changed
        raise SystemExit("symbols did not settle")
