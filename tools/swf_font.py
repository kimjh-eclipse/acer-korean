#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SWF DefineFont3 / DefineFontAlignZones parse + rebuild, for injecting Hangul
into the Scaleform font library (menu\\commonAhead.bnd > font001.swf).

Glyph shapes are kept as opaque byte slices, so we never have to understand the
SHAPE format to reorder or extend the font - only to synthesize NEW glyphs.

DefineFont3 body layout (SWF spec):
    u16 fontID
    u8  flags        (0x01 bold, 0x02 italic, 0x04 wideCodes, 0x08 wideOffsets,
                      0x10 ansi, 0x20 smallText, 0x40 shiftJIS, 0x80 hasLayout)
    u8  langCode
    u8  nameLen, name[nameLen]
    u16 numGlyphs
    offsetTable[numGlyphs]   (u32 if wideOffsets else u16, relative to table start)
    codeTableOffset          (same width)
    shapes...                (opaque)
    codeTable[numGlyphs]     (u16 if wideCodes else u8)
    if hasLayout:
        s16 ascent, s16 descent, s16 leading
        s16 advance[numGlyphs]
        RECT bounds[numGlyphs]      (byte aligned each)
        u16 kerningCount
        kerning pairs
"""
import struct


class Bits:
    """Bit reader/writer for SWF RECT fields."""

    def __init__(self, data=b''):
        self.data = bytearray(data)
        self.pos = 0          # bit position

    def read(self, n, signed=False):
        v = 0
        for _ in range(n):
            byte = self.data[self.pos >> 3]
            bit = (byte >> (7 - (self.pos & 7))) & 1
            v = (v << 1) | bit
            self.pos += 1
        if signed and n and (v >> (n - 1)):
            v -= 1 << n
        return v

    def align(self):
        self.pos = (self.pos + 7) & ~7

    def write(self, v, n):
        for i in range(n - 1, -1, -1):
            bit = (v >> i) & 1
            byte_i = self.pos >> 3
            while len(self.data) <= byte_i:
                self.data.append(0)
            if bit:
                self.data[byte_i] |= 1 << (7 - (self.pos & 7))
            self.pos += 1

    def flush(self):
        self.align()
        while len(self.data) < (self.pos >> 3):
            self.data.append(0)
        return bytes(self.data)


def rect_len(data, off):
    nbits = data[off] >> 3
    return (5 + 4 * nbits + 7) // 8


def pack_rect(xmin, xmax, ymin, ymax):
    vals = (xmin, xmax, ymin, ymax)
    nbits = 1
    for v in vals:
        n = 1
        while not (-(1 << (n - 1)) <= v < (1 << (n - 1))):
            n += 1
        nbits = max(nbits, n)
    b = Bits()
    b.write(nbits, 5)
    for v in vals:
        b.write(v & ((1 << nbits) - 1), nbits)
    return b.flush()


class Font3:
    def __init__(self, body):
        self.raw = body
        p = 0
        self.font_id = struct.unpack('<H', body[p:p + 2])[0]; p += 2
        self.flags = body[p]; p += 1
        self.lang = body[p]; p += 1
        nlen = body[p]; p += 1
        self.name = body[p:p + nlen]; p += nlen
        self.num = struct.unpack('<H', body[p:p + 2])[0]; p += 2
        self.wide_off = bool(self.flags & 0x08)
        self.wide_codes = bool(self.flags & 0x04)
        self.has_layout = bool(self.flags & 0x80)
        w = 4 if self.wide_off else 2
        fmt = '<I' if self.wide_off else '<H'
        tbl = p
        offs = [struct.unpack(fmt, body[p + w * i:p + w * i + w])[0] for i in range(self.num)]
        code_off = struct.unpack(fmt, body[p + w * self.num:p + w * self.num + w])[0]
        # glyph shapes are [tbl+offs[i], next boundary)
        bounds = offs + [code_off]
        self.shapes = [body[tbl + bounds[i]:tbl + bounds[i + 1]] for i in range(self.num)]
        p = tbl + code_off
        cw = 2 if self.wide_codes else 1
        cfmt = '<H' if self.wide_codes else '<B'
        self.codes = [struct.unpack(cfmt, body[p + cw * i:p + cw * i + cw])[0]
                      for i in range(self.num)]
        p += cw * self.num
        self.advance, self.bounds, self.kerning = [], [], b''
        if self.has_layout:
            self.ascent, self.descent, self.leading = struct.unpack('<hhh', body[p:p + 6])
            p += 6
            self.advance = list(struct.unpack('<%dh' % self.num, body[p:p + 2 * self.num]))
            p += 2 * self.num
            for _ in range(self.num):
                ln = rect_len(body, p)
                self.bounds.append(body[p:p + ln])
                p += ln
            self.kerning = body[p:]
        else:
            self.ascent = self.descent = self.leading = 0
            self.kerning = body[p:]

    def build(self):
        n = len(self.shapes)
        assert n == len(self.codes) == len(self.advance) == len(self.bounds) or not self.has_layout
        w = 4 if self.wide_off else 2
        fmt = '<I' if self.wide_off else '<H'
        head = bytearray()
        head += struct.pack('<H', self.font_id)
        head += bytes([self.flags, self.lang, len(self.name)]) + self.name
        head += struct.pack('<H', n)
        base = (n + 1) * w
        offs, cur = [], base
        for s in self.shapes:
            offs.append(cur)
            cur += len(s)
        tbl = bytearray()
        for o in offs:
            tbl += struct.pack(fmt, o)
        tbl += struct.pack(fmt, cur)     # codeTableOffset
        body = bytes(head) + bytes(tbl) + b''.join(self.shapes)
        cw = '<H' if self.wide_codes else '<B'
        body += b''.join(struct.pack(cw, c) for c in self.codes)
        if self.has_layout:
            body += struct.pack('<hhh', self.ascent, self.descent, self.leading)
            body += b''.join(struct.pack('<h', a) for a in self.advance)
            body += b''.join(self.bounds)
        body += self.kerning
        return body

    def sort_by_code(self):
        """SWF requires the code table in ascending order (the player binary-searches)."""
        idx = sorted(range(len(self.codes)), key=lambda i: self.codes[i])
        self.shapes = [self.shapes[i] for i in idx]
        self.codes = [self.codes[i] for i in idx]
        if self.has_layout:
            self.advance = [self.advance[i] for i in idx]
            self.bounds = [self.bounds[i] for i in idx]
        return idx


class AlignZones:
    """DefineFontAlignZones (tag 73): fontID, u8 csmHint, then 10 bytes per glyph."""

    REC = 10

    def __init__(self, body):
        self.font_id = struct.unpack('<H', body[:2])[0]
        self.hint = body[2]
        rest = body[3:]
        self.recs = [rest[i:i + self.REC] for i in range(0, len(rest), self.REC)]

    def build(self):
        return struct.pack('<H', self.font_id) + bytes([self.hint]) + b''.join(self.recs)

    def reorder(self, idx):
        self.recs = [self.recs[i] for i in idx]

    @staticmethod
    def blank():
        # 2 zone data pairs of zero + zone mask 0 (no alignment hints)
        return b'\x02' + b'\x00' * 8 + b'\x00'
