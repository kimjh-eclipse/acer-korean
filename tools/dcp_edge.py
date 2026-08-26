#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DCP-EDGE texture payload codec (the compression used inside TPF).

Verified byte-exact against every original font page. Layout:
  0x00  'DCP\0' 'EDGE' + 6 u32 header fields
  0x20  'DCS\0' + uncSize + compSize
  0x2c  4 zero bytes
  0x30  region: raw-deflate chunks of 0x10000, each 16-byte aligned
        compSize == align16(len(region))
  end   'DCA\0' + size + EgdT chunk table (offset/size/flag per chunk)
Total payload length == 0x30 + compSize + DCA size.
"""
import struct, zlib

CH = 0x10000
REGION = 0x30
HDR = (b'DCP\x00EDGE' + struct.pack('>IIIIII', 0x20, 0x09000000, 0x00010000, 0, 0, 0x00100100))

def _egdt(chunks_meta):
    n = len(chunks_meta)
    egdt_size = 0x20 + 0x10 * n
    out = bytearray(b'DCA\x00' + struct.pack('>I', 8 + egdt_size))
    # last field is a constant 1MB work-buffer size, NOT the uncompressed total
    out += b'EgdT' + struct.pack('>IIIIIII', 0x00010000, 0x20, 0x10, CH, egdt_size, n, 0x00100000)
    for off, size in chunks_meta:
        out += struct.pack('>IIII', 0, off, size, 1)
    return bytes(out)

def split_chunks(buf):
    """-> (uncSize, [(compressed_bytes, unc_len), ...]) using the EgdT table."""
    i = buf.index(b'DCS\x00')
    unc = struct.unpack('>I', buf[i+4:i+8])[0]
    d = buf.index(b'DCA\x00')
    e = d + 8
    hdr_sz, rec_sz = struct.unpack('>II', buf[e+8:e+16])
    n = struct.unpack('>I', buf[e+24:e+28])[0]
    out = []
    for k in range(n):
        r = buf[e+hdr_sz+rec_sz*k: e+hdr_sz+rec_sz*(k+1)]
        _, off, size, _flag = struct.unpack('>IIII', r)
        c = buf[REGION+off: REGION+off+size]
        out.append((c, len(zlib.decompress(c, -15))))
    return unc, out

def decompress(buf):
    unc, chunks = split_chunks(buf)
    out = b''.join(zlib.decompress(c, -15) for c, _ in chunks)
    assert len(out) == unc, (len(out), unc)
    return out

def build(unc_total, chunks):
    region = bytearray()
    meta = []
    for c in chunks:
        while len(region) % 16:
            region.append(0)
        meta.append((len(region), len(c)))
        region += c
    comp = (len(region) + 15) & ~0xF
    region += b'\x00' * (comp - len(region))
    out = bytearray(HDR)
    out += b'DCS\x00' + struct.pack('>II', unc_total, comp)
    out += b'\x00\x00\x00\x00'
    out += region
    out += _egdt(meta)
    return bytes(out)

def deflate(raw):
    co = zlib.compressobj(9, zlib.DEFLATED, -15)
    return co.compress(raw) + co.flush()

def recompress(orig_payload, new_raw, first_dirty_chunk):
    """Reuse the original compressed bytes for chunks < first_dirty_chunk so those
    stay byte-identical; re-deflate from first_dirty_chunk onward."""
    unc, old = split_chunks(orig_payload)
    assert unc == len(new_raw), (unc, len(new_raw))
    chunks = [old[k][0] if k < first_dirty_chunk else deflate(new_raw[k*CH:(k+1)*CH])
              for k in range(len(old))]
    return build(unc, chunks)
