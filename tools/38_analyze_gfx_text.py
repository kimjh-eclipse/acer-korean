#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inventory Scaleform DefineEditText fields used by ACE:R menu screens.

This is a read-only diagnostic.  It compares font class, nominal height, layout,
and outline/grid-fitting related flags across the select/story GFX files so an
artifact that only occurs on some screens can be tied to a rendering path.
"""
from __future__ import annotations

import collections
import os
import struct

from acer_lib import dcx_decompress, parse_binder
from importlib import import_module

gfx = import_module("26_gfx")

GAME = r"C:/Emul/PS3/Roms/ACER_KR_dev/PS3_GAME/USRDIR"


def cstring(data: bytes, pos: int) -> tuple[str, int]:
    end = data.index(b"\0", pos)
    raw = data[pos:end]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("shift_jis", "replace")
    return text, end + 1


def parse_import_assets2(body: bytes) -> dict[int, str]:
    """Return local character ID -> ``url :: exported symbol``."""
    url, pos = cstring(body, 0)
    # ImportAssets2 has two reserved bytes (1, 0), then a UI16 count.
    pos += 2
    count = struct.unpack_from("<H", body, pos)[0]
    pos += 2
    out = {}
    for _ in range(count):
        char_id = struct.unpack_from("<H", body, pos)[0]
        pos += 2
        symbol, pos = cstring(body, pos)
        out[char_id] = f"{url} :: {symbol}"
    return out


def parse_edit_text(body: bytes) -> dict:
    """Decode the fields relevant to font rasterization in SWF tag 37."""
    char_id = struct.unpack_from("<H", body, 0)[0]
    pos = gfx.rect_bits(body, 2)
    f0, f1 = body[pos:pos + 2]
    pos += 2

    # SWF stores these bit flags from bit 15 down to bit 0.
    has_text = bool(f0 & 0x80)
    word_wrap = bool(f0 & 0x40)
    multiline = bool(f0 & 0x20)
    has_text_color = bool(f0 & 0x04)
    has_max_length = bool(f0 & 0x02)
    has_font = bool(f0 & 0x01)
    has_font_class = bool(f1 & 0x80)
    auto_size = bool(f1 & 0x40)
    has_layout = bool(f1 & 0x20)
    no_select = bool(f1 & 0x10)
    border = bool(f1 & 0x08)
    html = bool(f1 & 0x02)
    use_outlines = bool(f1 & 0x01)

    font_id = None
    font_class = None
    if has_font:
        font_id = struct.unpack_from("<H", body, pos)[0]
        pos += 2
    if has_font_class:
        font_class, pos = cstring(body, pos)

    font_height = None
    if has_font or has_font_class:
        font_height = struct.unpack_from("<H", body, pos)[0]
        pos += 2
    if has_text_color:
        pos += 4
    if has_max_length:
        pos += 2

    layout = None
    if has_layout:
        align = body[pos]
        left, right, indent, leading = struct.unpack_from("<HHHh", body, pos + 1)
        pos += 9
        layout = (align, left, right, indent, leading)

    variable, pos = cstring(body, pos)
    initial = None
    if has_text:
        initial, pos = cstring(body, pos)

    return {
        "id": char_id,
        "var": variable,
        "font_class": font_class,
        "font_id": font_id,
        "height": font_height,
        "outlines": use_outlines,
        "wrap": word_wrap,
        "multiline": multiline,
        "autosize": auto_size,
        "noselect": no_select,
        "border": border,
        "html": html,
        "layout": layout,
        "initial": initial,
        "flags": (f0, f1),
    }


def load_entry(src, entry):
    src.seek(entry["off"])
    data = src.read(entry["size"])
    return dcx_decompress(data) if entry["flags"] & 1 else data


def fields_in_gfx(label: str, data: bytes) -> list[tuple[str, dict]]:
    try:
        tags = gfx.walk(data)
    except (AssertionError, IndexError, struct.error) as exc:
        print(f"SKIP {label}: {exc}")
        return []
    imported = {}
    for code, pos, length in tags:
        if code == 71:
            try:
                imported.update(parse_import_assets2(data[pos:pos + length]))
            except (ValueError, IndexError, struct.error) as exc:
                print(f"BAD  {label} tag71@{pos:#x}: {exc}")
    out = []
    for code, pos, length in tags:
        if code != 37:
            continue
        try:
            row = parse_edit_text(data[pos:pos + length])
            row["font_import"] = imported.get(row["font_id"])
            out.append((label, row))
        except (ValueError, IndexError, struct.error) as exc:
            print(f"BAD  {label} tag37@{pos:#x}: {exc}")
    return out


def main():
    bhd = open(GAME + "/GAMEDATA.BHD.orig", "rb").read()
    _, entries = parse_binder(bhd)
    by_name = {entry["name"]: entry for entry in entries}
    rows: list[tuple[str, dict]] = []

    with open(GAME + "/GAMEDATA.BDT.orig", "rb") as src:
        for name in sorted(n for n in by_name if n.startswith("menu\\select\\se") and n.endswith(".bnd")):
            container = load_entry(src, by_name[name])
            _, inner = parse_binder(container)
            for item in inner:
                if not item["name"].lower().endswith((".gfx", ".swf")):
                    continue
                blob = container[item["off"]:item["off"] + item["size"]]
                rows += fields_in_gfx(name + " > " + item["name"], blob)

        for name in sorted(n for n in by_name if n.startswith("menu\\story\\gfx\\") and n.endswith(".gfx")):
            rows += fields_in_gfx(name, load_entry(src, by_name[name]))

    print(f"\nDefineEditText fields: {len(rows)}")
    groups = collections.Counter(
        (r["font_import"], r["height"], r["outlines"],
         r["wrap"], r["multiline"], r["html"], r["flags"])
        for _, r in rows
    )
    print("\n=== rendering-setting groups ===")
    for key, count in groups.most_common():
        print(f"{count:3}  {key}")

    print("\n=== fields ===")
    for label, row in rows:
        print(
            f"{label}: id={row['id']} var={row['var']!r} "
            f"font={row['font_import']!r} fid={row['font_id']} h={row['height']} "
            f"outline={int(row['outlines'])} wrap={int(row['wrap'])} "
            f"multi={int(row['multiline'])} auto={int(row['autosize'])} "
            f"html={int(row['html'])} flags={row['flags'][0]:02x}{row['flags'][1]:02x}"
        )


if __name__ == "__main__":
    main()
