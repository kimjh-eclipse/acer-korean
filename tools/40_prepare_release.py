#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build per-file xdelta patches for every changed USRDIR file, following the
same method as the OGMD release (work_ogmd/install_xdelta.ps1): diff each
current file against its preserved .orig with `xdelta.exe -e -9 -f -s`,
verify the patch round-trips before trusting it, and record source/target
SHA-256 + size + mtime for the installer's pre-flight check.

Unlike OGMD (4 fixed PSARC targets), ACE:R's build touches a variable set of
MISSION archives plus GAMEDATA/LAUNCHDATA, so the target list is discovered
by walking USRDIR for "*.orig" siblings that differ from the live file,
rather than being hardcoded.
"""
import hashlib
import json
import os
import subprocess
import sys
import time

GAME = r"C:/Emul/PS3/Roms/ACER_KR_dev/PS3_GAME/USRDIR"
XDELTA = r"C:/Emul/Switch/패치유틸.xdeltaUI/xdelta.exe"
OUT_DIR = os.path.join(os.path.dirname(__file__), 'release_build')
PATCH_DIR = os.path.join(OUT_DIR, 'patches')


def sha256(path, chunk=8 * 1024 * 1024):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest().upper()


def discover_targets():
    """Return [(relative_path, orig_abs, cur_abs)] for every file that
    differs from its .orig, walking GAMEDATA/LAUNCHDATA plus all of MISSION."""
    candidates = ['GAMEDATA.BHD', 'GAMEDATA.BDT', 'LAUNCHDATA.BND']
    mission_dir = os.path.join(GAME, 'MISSION')
    for fn in sorted(os.listdir(mission_dir)):
        if fn.endswith('.orig'):
            continue
        if fn.endswith('.BHD') or fn.endswith('.BDT'):
            candidates.append('MISSION/' + fn)

    out = []
    for rel in candidates:
        cur = os.path.join(GAME, rel.replace('/', os.sep))
        orig = cur + '.orig'
        if not (os.path.exists(cur) and os.path.exists(orig)):
            print('  skip (no .orig): %s' % rel)
            continue
        if os.path.getsize(cur) == os.path.getsize(orig) and open(cur, 'rb').read() == open(orig, 'rb').read():
            continue
        out.append((rel, orig, cur))
    return out


def make_patch(rel, orig, cur, cur_hash):
    """cur_hash is passed in so the (possibly multi-GB) target is hashed once."""
    patch_path = os.path.join(PATCH_DIR, rel.replace('/', os.sep) + '.xdelta')
    os.makedirs(os.path.dirname(patch_path), exist_ok=True)
    t0 = time.time()
    r = subprocess.run([XDELTA, '-e', '-9', '-f', '-s', orig, cur, patch_path],
                        capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('xdelta encode failed for %s: %s' % (rel, r.stderr))
    dt = time.time() - t0

    # Round-trip verify: decode the patch against .orig and compare to cur.
    check_path = patch_path + '.check'
    r = subprocess.run([XDELTA, '-d', '-f', '-s', orig, patch_path, check_path],
                        capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('xdelta decode failed for %s: %s' % (rel, r.stderr))
    ok = (os.path.getsize(check_path) == os.path.getsize(cur) and
          sha256(check_path) == cur_hash)
    os.remove(check_path)
    if not ok:
        raise RuntimeError('round-trip mismatch for %s' % rel)

    return patch_path, dt


def main():
    os.makedirs(PATCH_DIR, exist_ok=True)
    targets = discover_targets()
    print('changed files: %d' % len(targets))

    manifest = []
    total_patch_size = 0
    for rel, orig, cur in targets:
        size_orig = os.path.getsize(orig)
        size_cur = os.path.getsize(cur)
        print('  %-40s %12d -> %12d bytes' % (rel, size_orig, size_cur))
        print('    hashing source ...', end=' ', flush=True)
        orig_hash = sha256(orig)
        print('done')
        print('    hashing target ...', end=' ', flush=True)
        cur_hash = sha256(cur)
        print('done')
        print('    encoding xdelta ...', end=' ', flush=True)
        patch_path, dt = make_patch(rel, orig, cur, cur_hash)
        patch_size = os.path.getsize(patch_path)
        total_patch_size += patch_size
        print('patch %d bytes (%.1fs)' % (patch_size, dt))

        mtime = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(os.path.getmtime(cur)))
        manifest.append({
            'path': rel,
            'source_size': size_orig,
            'source_sha256': orig_hash,
            'target_size': size_cur,
            'target_sha256': cur_hash,
            'target_mtime_utc': mtime,
            'patch_size': patch_size,
        })

    manifest_path = os.path.join(OUT_DIR, 'manifest.json')
    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print()
    print('files patched: %d' % len(manifest))
    print('total patch size: %d bytes (%.1f MB)' % (total_patch_size, total_patch_size / 1e6))
    print('manifest: %s' % manifest_path)


if __name__ == '__main__':
    main()
