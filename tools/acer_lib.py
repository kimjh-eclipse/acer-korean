#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared helpers for ACE R (PS3) localization: binder parse, DCX EDGE, FMG."""
import struct, zlib, os

ISO = r"C:/Emul/Switch/패치유틸.xdeltaUI/Another Centurys Episode R (Japan)/Another Century's Episode R (Japan).iso"
S = 2048
GAMEDATA_BHD = (4099391, 758461)
GAMEDATA_BDT_BASE = 4099762 * S

def cstr(buf, off, enc='shift_jis'):
    end = buf.index(b'\x00', off)
    return buf[off:end].decode(enc, 'replace')

def parse_binder(data):
    """Parse BND4/BHF4 (big-endian PS3). Returns (meta, entries).
    entry = dict(flags, size, size2(unc, BHF only), off, id, name, entry_pos)"""
    magic = data[0:4].decode()
    count = struct.unpack('>I', data[0x0C:0x10])[0]
    entry_size = struct.unpack('>Q', data[0x20:0x28])[0]
    entries = []
    pos = 0x40
    for i in range(count):
        e = data[pos:pos+entry_size]
        flags = e[0]
        size = struct.unpack('>Q', e[8:16])[0]
        size2 = struct.unpack('>Q', e[16:24])[0]
        if entry_size == 0x28:
            off = struct.unpack('>Q', e[24:32])[0]
            fid = struct.unpack('>I', e[32:36])[0]
            nameoff = struct.unpack('>I', e[36:40])[0]
        elif entry_size == 0x24:
            off = struct.unpack('>I', e[24:28])[0]
            fid = struct.unpack('>I', e[28:32])[0]
            nameoff = struct.unpack('>I', e[32:36])[0]
        else:
            raise ValueError(f'entry size {entry_size:#x}')
        name = cstr(data, nameoff) if 0 < nameoff < len(data) else ''
        entries.append(dict(flags=flags, size=size, size2=size2, off=off,
                            id=fid, name=name, entry_pos=pos))
        pos += entry_size
    return dict(magic=magic, count=count, entry_size=entry_size), entries

def dcx_decompress(data):
    assert data[0:4] == b'DCX\x00', f'not DCX: {data[0:8].hex()}'
    fmt = data[0x28:0x2C]
    unc = struct.unpack('>I', data[0x1C:0x20])[0]
    cmp_ = struct.unpack('>I', data[0x20:0x24])[0]
    dca = data.index(b'DCA\x00')
    dca_size = struct.unpack('>I', data[dca+4:dca+8])[0]
    if fmt == b'DFLT':
        payload = data[dca+dca_size:dca+dca_size+cmp_]
        out = zlib.decompress(payload)
    elif fmt == b'EDGE':
        egdt = dca + 8
        assert data[egdt:egdt+4] == b'EgdT'
        chunk_count = struct.unpack('>I', data[egdt+0x1C:egdt+0x20])[0]
        chunks = []
        p = egdt + 0x24
        for i in range(chunk_count):
            coff, csize, comp = struct.unpack('>III', data[p+4:p+16])
            chunks.append((coff, csize, comp))
            p += 16
        data_start = dca + dca_size
        out = bytearray()
        for coff, csize, comp in chunks:
            raw = data[data_start+coff:data_start+coff+csize]
            out += zlib.decompress(raw, -15) if comp else raw
        out = bytes(out)
    else:
        raise ValueError(f'unsupported DCX {fmt}')
    assert len(out) == unc
    return out

def dcx_compress_edge(data):
    """Rebuild a DCX EDGE container (chunked raw deflate, 0x10000 chunks)."""
    CH = 0x10000
    chunks = []
    for i in range(0, max(len(data), 1), CH):
        raw = data[i:i+CH]
        co = zlib.compressobj(9, zlib.DEFLATED, -15)
        comp = co.compress(raw) + co.flush()
        if len(comp) < len(raw):
            chunks.append((comp, 1))
        else:
            chunks.append((raw, 0))
    n = len(chunks)
    egdt_size = 0x24 + 16 * n
    # data blob with 16-byte alignment per chunk
    blob = bytearray()
    recs = []
    for comp, flag in chunks:
        off = len(blob)
        blob += comp
        while len(blob) % 16:
            blob += b'\x00'
        recs.append((off, len(comp), flag))
    total_comp = len(blob)
    last_unc = len(data) % CH if len(data) % CH else (CH if len(data) else 0)
    out = bytearray()
    # byte-exact mirror of original ACE R DCX-EDGE headers
    out += b'DCX\x00' + struct.pack('>I', 0x10000)
    # field @0x14 = offset where compressed data begins = 0x2C + EgdT size.
    # It scales with chunk count; hardcoding it corrupts any file with != 11 chunks.
    out += struct.pack('>IIII', 0x18, 0x24, 0x24, 0x2C + egdt_size)
    out += b'DCS\x00' + struct.pack('>II', len(data), total_comp)
    out += b'DCP\x00' + b'EDGE'
    out += struct.pack('>IIIIII', 0x20, 0x09000000, 0x10000, 0, 0, 0x00100100)
    out += b'DCA\x00' + struct.pack('>I', 8 + egdt_size)
    out += b'EgdT' + struct.pack('>I', 0x00010100)
    out += struct.pack('>IIII', 0x24, 0x10, 0x10000, last_unc)
    out += struct.pack('>III', egdt_size, n, 0x00100000)
    for off, csize, flag in recs:
        out += struct.pack('>IIII', 0, off, csize, flag)
    out += blob
    return bytes(out)

def parse_fmg(data):
    """FMG v1 big-endian (ACE R). Ranges at 0x1C: (firstIndex, firstId, lastId)*12B.
    Returns list of (id, text_or_None) in string-table order."""
    be = '>'
    size = struct.unpack(be+'I', data[4:8])[0]
    assert size == len(data), 'not BE FMG'
    rng_count = struct.unpack(be+'I', data[0xC:0x10])[0]
    str_count = struct.unpack(be+'I', data[0x10:0x14])[0]
    str_off = struct.unpack(be+'I', data[0x14:0x18])[0]
    ids = {}
    p = 0x1C
    for i in range(rng_count):
        idx, first, last = struct.unpack(be+'III', data[p:p+12])
        for mid in range(first, last+1):
            ids[idx] = mid
            idx += 1
        p += 12
    assert p == str_off, (p, str_off)
    res = []
    for i in range(str_count):
        off = struct.unpack(be+'I', data[str_off+4*i:str_off+4*i+4])[0]
        if off == 0:
            res.append((ids.get(i, i), None))
            continue
        end = off
        while data[end:end+2] != b'\x00\x00':
            end += 2
        res.append((ids.get(i, i), data[off:end].decode('utf-16-be', 'replace')))
    return res

def build_fmg(items):
    """Rebuild FMG v1 BE from [(id, text_or_None)] preserving order.
    Contiguous id runs become ranges; None entries get offset 0 within their run."""
    # build ranges from consecutive ids
    ranges = []  # (firstIndex, firstId, lastId)
    for i, (mid, _) in enumerate(items):
        if ranges and mid == ranges[-1][2] + 1:
            ranges[-1][2] = mid
        else:
            ranges.append([i, mid, mid])
    str_off = 0x1C + 12 * len(ranges)
    table_size = 4 * len(items)
    text_start = str_off + table_size
    blob = bytearray()
    offsets = []
    for mid, txt in items:
        if txt is None:
            offsets.append(0)
        else:
            offsets.append(text_start + len(blob))
            blob += txt.encode('utf-16-be') + b'\x00\x00'
    total = text_start + len(blob)
    total = (total + 31) & ~31  # pad to 32
    out = bytearray()
    out += struct.pack('>I', 0x00010000)
    out += struct.pack('>I', total)
    out += struct.pack('>I', 0x01ff0000)
    out += struct.pack('>III', len(ranges), len(items), str_off)
    out += struct.pack('>I', 0)
    for a, b, c in ranges:
        out += struct.pack('>III', a, b, c)
    for o in offsets:
        out += struct.pack('>I', o)
    out += blob
    out += b'\x00' * (total - len(out))
    return bytes(out)

def load_gamedata_entries():
    with open(ISO, 'rb') as f:
        f.seek(GAMEDATA_BHD[0] * S)
        bhd = f.read(GAMEDATA_BHD[1])
    _, entries = parse_binder(bhd)
    return {e['name']: e for e in entries}

def read_gamedata(entry_or_name, entries=None):
    e = entry_or_name
    if isinstance(e, str):
        entries = entries or load_gamedata_entries()
        e = entries[e]
    with open(ISO, 'rb') as f:
        f.seek(GAMEDATA_BDT_BASE + e['off'])
        data = f.read(e['size'])
    if e['flags'] & 0x01:
        data = dcx_decompress(data)
    return data


# ---------------- .hmg (runtime message format, UTF-8) ----------------
# Layout (big-endian): 0x00 version(0x3e8), 0x04 magic b'\x00gmh', 0x08 file size,
# 0x0C header size(0x40), 0x10 flags, 0x14 range count, 0x18 string count,
# 0x1C tail record count, 0x20 string-offset table off, 0x24 tail off,
# 0x28 range rec size(0xC), 0x2C ?, 0x30 tail rec size(0x1C).
# Ranges at 0x40: (startIndex, firstId, lastId) x 12B. Strings: UTF-8, NUL-terminated.

def parse_hmg(data):
    assert data[4:8] == b'\x00gmh', data[:8].hex()
    u = lambda o: struct.unpack('>I', data[o:o+4])[0]
    assert u(8) == len(data), (u(8), len(data))
    nr, ns, stab = u(0x14), u(0x18), u(0x20)
    ids = {}
    p = 0x40
    for _ in range(nr):
        idx, a, b = struct.unpack('>III', data[p:p+12])
        p += 12
        for mid in range(a, b + 1):
            ids[idx] = mid
            idx += 1
    assert p == stab, (p, stab)
    out = []
    for i in range(ns):
        off = u(stab + 4 * i)
        if off == 0:
            out.append((ids.get(i, i), None))
            continue
        end = data.index(b'\x00', off)
        out.append((ids.get(i, i), data[off:end].decode('utf-8')))
    return out

def build_hmg(orig, items):
    """Rebuild .hmg keeping header, ranges and the tail region byte-identical.
    Only the string pool is rewritten, padded so the tail offset never moves."""
    u = lambda o: struct.unpack('>I', orig[o:o+4])[0]
    ns, stab, tail_cnt, tail_off = u(0x18), u(0x20), u(0x1C), u(0x24)
    assert len(items) == ns, (len(items), ns)
    pool_start = stab + 4 * ns
    # No tail region (tail_cnt == 0, tail_off == 0): the pool runs to end of file.
    capacity = (tail_off - pool_start) if tail_cnt else (len(orig) - pool_start)
    blob = bytearray()
    offsets = []
    for _mid, txt in items:
        if txt is None:
            offsets.append(0)
            continue
        offsets.append(pool_start + len(blob))
        blob += txt.encode('utf-8') + b'\x00'
    if len(blob) > capacity:
        raise ValueError(f'string pool {len(blob)} > capacity {capacity}')
    out = bytearray(orig)
    for i, o in enumerate(offsets):
        struct.pack_into('>I', out, stab + 4 * i, o)
    pool_end = pool_start + capacity
    out[pool_start:pool_end] = bytes(blob) + b'\x00' * (capacity - len(blob))
    assert len(out) == len(orig)
    return bytes(out)
