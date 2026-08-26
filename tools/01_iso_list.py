#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ACE R PS3 ISO listing + encryption check."""
import struct, sys

ISO = r"C:/Emul/Switch/패치유틸.xdeltaUI/Another Century's Episode R (Japan).iso"
SECTOR = 2048

def read_sector(f, lba, count=1):
    f.seek(lba * SECTOR)
    return f.read(SECTOR * count)

def parse_dir(f, extent_lba, data_len, path, out, depth=0):
    data = read_sector(f, extent_lba, (data_len + SECTOR - 1) // SECTOR)
    pos = 0
    entries = []
    while pos < data_len:
        rec_len = data[pos]
        if rec_len == 0:
            pos = ((pos // SECTOR) + 1) * SECTOR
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
        entries.append((nm, is_dir, ext_lba, ext_len))
    for nm, is_dir, lba, length in entries:
        full = path + '/' + nm
        out.append((full, is_dir, lba, length))
        if is_dir and depth < 8:
            parse_dir(f, lba, length, full, out, depth+1)

def main():
    with open(ISO, 'rb') as f:
        # sector 0: region table (encrypted redump check)
        s0 = read_sector(f, 0)
        nregions = struct.unpack('>I', s0[0:4])[0]
        print(f"[sector0] region count field = {nregions}")
        pvd = read_sector(f, 16)
        assert pvd[1:6] == b'CD001', "not ISO9660"
        root_rec = pvd[156:156+34]
        root_lba = struct.unpack('<I', root_rec[2:6])[0]
        root_len = struct.unpack('<I', root_rec[10:14])[0]
        out = []
        parse_dir(f, root_lba, root_len, '', out)
        files = [e for e in out if not e[1]]
        dirs = [e for e in out if e[1]]
        print(f"dirs={len(dirs)} files={len(files)}\n")
        with open(r"C:/Emul/Switch/패치유틸.xdeltaUI/work_acer/iso_filelist.txt", 'w', encoding='utf-8') as o:
            for full, is_dir, lba, length in out:
                kind = 'DIR ' if is_dir else '    '
                sz = '' if is_dir else f"{length:>14,} B"
                o.write(f"{kind}{full}  lba={lba}  {sz}\n")
        # encryption sniff: read first bytes of a few files
        for full, is_dir, lba, length in out:
            if is_dir:
                continue
            if full.endswith(('EBOOT.BIN', 'PARAM.SFO')) or full.count('/') <= 2:
                f.seek(lba * SECTOR)
                head = f.read(16)
                print(f"{full[:60]:60s} {head.hex()}")

if __name__ == '__main__':
    main()
