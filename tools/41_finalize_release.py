#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Assemble the ACE:R v20260826 release package (patches + manifest + scripts
+ docs), generate SHA256SUMS.txt, zip it, and verify the zip readback
byte-for-byte against the source folder. Mirrors work_ogmd/166_finalize_v20260826_release.py.
"""
import hashlib
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "release_build"
ASSETS = ROOT / "release_assets"
PACKAGE_NAME = "ACER_KR_v20260826"
RELEASE_ROOT = BUILD
PACKAGE = RELEASE_ROOT / PACKAGE_NAME
SUMS = PACKAGE / "SHA256SUMS.txt"
ZIP = RELEASE_ROOT / f"{PACKAGE_NAME}.zip"
VERIFY = RELEASE_ROOT / "zip_verify"
XDELTA_EXE = ROOT.parent / "xdelta.exe"


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest().upper()


def assemble() -> None:
    if PACKAGE.exists():
        shutil.rmtree(PACKAGE)
    PACKAGE.mkdir(parents=True)

    shutil.copytree(BUILD / "patches", PACKAGE / "patches")
    shutil.copy2(BUILD / "manifest.json", PACKAGE / "manifest.json")
    shutil.copy2(XDELTA_EXE, PACKAGE / "xdelta.exe")

    for name in ("install_xdelta.ps1", "restore_xdelta_backup.ps1",
                 "verify_xdelta.ps1", "README_사용법.txt", "CHANGELOG.txt"):
        shutil.copy2(ASSETS / name, PACKAGE / name)


def main() -> None:
    assemble()

    files = sorted(
        (path for path in PACKAGE.rglob("*") if path.is_file() and path != SUMS),
        key=lambda path: path.relative_to(PACKAGE).as_posix(),
    )
    SUMS.write_text(
        "\n".join(f"{digest(path)}  {path.relative_to(PACKAGE).as_posix()}" for path in files) + "\n",
        encoding="utf-8",
    )

    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(PACKAGE.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(RELEASE_ROOT))

    if VERIFY.exists():
        shutil.rmtree(VERIFY)
    VERIFY.mkdir()
    with zipfile.ZipFile(ZIP) as archive:
        archive.extractall(VERIFY)
    extracted = VERIFY / PACKAGE.name
    package_files = sorted(path for path in PACKAGE.rglob("*") if path.is_file())
    for path in package_files:
        relative = path.relative_to(PACKAGE)
        other = extracted / relative
        if not other.is_file() or digest(other) != digest(path):
            raise AssertionError(f"ZIP readback mismatch: {relative}")

    print(f"files={len(package_files)}")
    print(f"zip={ZIP}")
    print(f"zip_size={ZIP.stat().st_size}")
    print(f"zip_sha256={digest(ZIP)}")
    print(f"sums_sha256={digest(SUMS)}")


if __name__ == "__main__":
    main()
