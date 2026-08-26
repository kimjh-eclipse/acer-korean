#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Minimal BC3/DXT5 encode+decode for font atlas patching (numpy)."""
import numpy as np, struct

def _c565(c):
    r, g, b = int(c[0]), int(c[1]), int(c[2])
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)

def _from565(v):
    r = (v >> 11) & 0x1f; g = (v >> 5) & 0x3f; b = v & 0x1f
    return np.array([r * 255 // 31, g * 255 // 63, b * 255 // 31], np.float64)

def decode_block(b):
    """-> (4,4,4) uint8 RGBA"""
    a0, a1 = b[0], b[1]
    bits = int.from_bytes(b[2:8], 'little')
    if a0 > a1:
        at = [a0, a1] + [((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)]
    else:
        at = [a0, a1] + [((5 - i) * a0 + i * a1) // 5 for i in range(1, 5)] + [0, 255]
    c0, c1 = struct.unpack('<HH', b[8:12])
    idx = int.from_bytes(b[12:16], 'little')
    e0, e1 = _from565(c0), _from565(c1)
    if c0 > c1:
        ct = [e0, e1, (2 * e0 + e1) / 3, (e0 + 2 * e1) / 3]
    else:
        ct = [e0, e1, (e0 + e1) / 2, np.zeros(3)]
    out = np.zeros((4, 4, 4), np.uint8)
    for i in range(16):
        y, x = divmod(i, 4)
        out[y, x, :3] = ct[(idx >> (2 * i)) & 3].astype(np.uint8)
        out[y, x, 3] = at[(bits >> (3 * i)) & 7]
    return out

def encode_block(px):
    """px: (4,4,4) uint8 RGBA -> 16 bytes BC3"""
    a = px[..., 3].astype(np.int32).ravel()
    amax, amin = int(a.max()), int(a.min())
    if amax == amin:
        alpha = bytes([amax, amax]) + b'\x00' * 6
    else:
        at = np.array([amax, amin] + [((7 - i) * amax + i * amin) // 7 for i in range(1, 7)])
        sel = np.abs(a[:, None] - at[None, :]).argmin(axis=1)
        bits = 0
        for i, s in enumerate(sel):
            bits |= int(s) << (3 * i)
        alpha = bytes([amax, amin]) + bits.to_bytes(6, 'little')
    rgb = px[..., :3].astype(np.float64).reshape(16, 3)
    lum = rgb @ np.array([0.299, 0.587, 0.114])
    hi, lo = rgb[lum.argmax()], rgb[lum.argmin()]
    c0, c1 = _c565(hi), _c565(lo)
    if c0 == c1:
        return alpha + struct.pack('<HH', c0, c1) + b'\x00' * 4
    if c0 < c1:
        c0, c1 = c1, c0
    e0, e1 = _from565(c0), _from565(c1)
    ct = np.array([e0, e1, (2 * e0 + e1) / 3, (e0 + 2 * e1) / 3])
    sel = ((rgb[:, None, :] - ct[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
    idx = 0
    for i, s in enumerate(sel):
        idx |= int(s) << (2 * i)
    return alpha + struct.pack('<HH', c0, c1) + idx.to_bytes(4, 'little')

def blocks_per_row(w):
    return (w + 3) // 4

def block_offset(w, bx, by):
    return (by * blocks_per_row(w) + bx) * 16

def decode_image(data, w, h):
    img = np.zeros((h, w, 4), np.uint8)
    bw, bh = blocks_per_row(w), (h + 3) // 4
    for by in range(bh):
        for bx in range(bw):
            o = (by * bw + bx) * 16
            img[by*4:by*4+4, bx*4:bx*4+4] = decode_block(data[o:o+16])
    return img

def encode_region(data, w, img, x0, y0, x1, y1):
    """Re-encode only the 4x4 blocks fully inside [x0,x1)x[y0,y1). Returns new data."""
    assert x0 % 4 == y0 % 4 == 0 and x1 % 4 == y1 % 4 == 0
    out = bytearray(data)
    bw = blocks_per_row(w)
    for by in range(y0 // 4, y1 // 4):
        for bx in range(x0 // 4, x1 // 4):
            o = (by * bw + bx) * 16
            out[o:o+16] = encode_block(img[by*4:by*4+4, bx*4:bx*4+4])
    return bytes(out)
