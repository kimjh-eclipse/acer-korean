#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract full PS3 disc from ISO to folder (multi-extent aware) for RPCS3 folder boot."""
import struct, os, sys

ISO = r"C:/Emul/Switch/패치유틸.xdeltaUI/Another Centurys Episode R (Japan)/Another Century's Episode R (Japan).iso"
DEST = r"C:/Emul/PS3/Roms/ACER_KR_dev"
S = 2048

def read_sector(f, lba, count=1):
    f.seek(lba * S)
    return f.read(S * count)

def parse_dir(f, extent_lba, data_len, path, out, depth=0):
    data = read_sector(f, extent_lba, (data_len + S - 1) // S)
    pos = 0
    entries = []
    while pos < data_len:
        rec_len = data[pos]
        if rec_len == 0:
            pos = ((pos // S) + 1) * S
            if pos >= data_len:
                break
            continue
        ext_lba = struct.unpack('<I', data[pos+2:pos+6])[0]
        ext_len = struct.unpack('<I', data[pos+10:pos+14])[0]
        flags = data[pos+25]
        name_len = data[pos+32]
        name = data[pos+33:pos+33+name_len]
        pos += rec_len
        if name_len == 1 and name in (b'\x00', b'\x01'):
            continue
        nm = name.split(b';')[0].decode('latin-1', 'replace')
        is_dir = bool(flags & 0x02)
        multi = bool(flags & 0x80)  # multi-extent: more extents follow
        entries.append((nm, is_dir, ext_lba, ext_len, multi))
    # merge multi-extent files (same name consecutive)
    merged = []
    for nm, is_dir, lba, length, multi in entries:
        if merged and merged[-1][0] == nm and not is_dir and merged[-1][4]:
            merged[-1][3].append((lba, length))
            merged[-1][4] = multi
        else:
            merged.append([nm, is_dir, lba, [(lba, length)], multi])
    for nm, is_dir, lba, extents, _ in merged:
        full = path + '/' + nm
        if is_dir:
            out.append((full, True, extents))
            parse_dir(f, extents[0][0], extents[0][1], full, out, depth+1)
        else:
            out.append((full, False, extents))

def main():
    with open(ISO, 'rb') as f:
        pvd = read_sector(f, 16)
        root_rec = pvd[156:156+34]
        root_lba = struct.unpack('<I', root_rec[2:6])[0]
        root_len = struct.unpack('<I', root_rec[10:14])[0]
        out = []
        parse_dir(f, root_lba, root_len, '', out)
        total = sum(sum(l for _, l in ext) for _, isd, ext in out if not isd)
        print(f'files={sum(1 for _,isd,_ in out if not isd)} total={total/1e9:.2f} GB')
        done = 0
        for full, is_dir, extents in out:
            dest = DEST + full
            if is_dir:
                os.makedirs(dest, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, 'wb') as o:
                for lba, length in extents:
                    f.seek(lba * S)
                    remaining = length
                    while remaining > 0:
                        chunk = f.read(min(remaining, 32 * 1024 * 1024))
                        o.write(chunk)
                        remaining -= len(chunk)
            done += sum(l for _, l in extents)
            if done % (500 * 1024 * 1024) < 40 * 1024 * 1024:
                print(f'{done/1e9:.1f} / {total/1e9:.1f} GB', flush=True)
        print('DONE')

if __name__ == '__main__':
    main()
