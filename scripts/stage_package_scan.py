"""Stage exact unsigned review distributions for a fail-closed secret scan.

No archive member is executed; reject unsafe paths, link/special entries,
duplicates, oversized payloads, unlisted review files and hash mismatches.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import stat
import tarfile
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

MAX_FILES = 2000
MAX_MEMBER = 16 * 1024 * 1024
MAX_TOTAL = 64 * 1024 * 1024
META = {"runtime.cdx.json", "source.json", "SHA256SUMS"}
HEX = re.compile(r"[0-9a-f]{64}")


def sha(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def safe_name(raw: str) -> str:
    name = raw.rstrip("/")
    parts = name.split("/")
    if not name or any(x in ("", ".", "..") for x in parts) or any(
        c in name for c in ("\\", "\x00", ":")
    ) or PurePosixPath(name).is_absolute():
        raise ValueError("unsafe archive path")
    if any(ord(c) < 32 or ord(c) == 127 for c in name):
        raise ValueError("control character in archive path")
    # Enforce portable names even when preparing on POSIX. Windows can
    # resolve device names/trailing dots and spaces differently from the manifest.
    reserved = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"} | {
        f"{prefix}{number}" for prefix in ("COM", "LPT") for number in "123456789¹²³"
    }
    if any(part.endswith((".", " ")) or part.split(".", 1)[0].upper() in reserved
           or any(c in part for c in '<>"|?*') for part in parts):
        raise ValueError("nonportable archive path")
    return name


class Stager:
    def __init__(self, root: Path):
        self.root = root
        self.names: set[str] = set()
        self.files = 0
        self.bytes = 0

    def add(self, name: str, size: int, stream) -> None:
        clean = safe_name(name)
        key = clean.casefold()
        if key in self.names:
            raise ValueError("duplicate archive member")
        self.names.add(key)
        if len(self.names) > MAX_FILES or size < 0 or size > MAX_MEMBER:
            raise ValueError("archive member limit exceeded")
        dest = self.root / clean
        if stream is None:
            if size != 0:
                raise ValueError("invalid directory size")
            dest.mkdir(parents=True, exist_ok=True)
            return
        self.files += 1
        self.bytes += size
        if self.bytes > MAX_TOTAL:
            raise ValueError("archive total limit exceeded")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as f:
            remaining = size
            while remaining:
                chunk = stream.read(min(remaining, 65536))
                if not chunk:
                    raise ValueError("truncated archive member")
                f.write(chunk)
                remaining -= len(chunk)
            if stream.read(1):
                raise ValueError("archive member exceeds declared size")
        # Refuse nested recognized archive/compression formats; they would need their
        # own reviewed extraction scope. Check magic, not user-controlled extensions.
        with dest.open("rb") as staged:
            header = staged.read(512)
        if header.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08", b"\x1f\x8b", b"BZh",
                              b"\xfd7zXZ\x00", b"7z\xbc\xaf\x27\x1c", b"Rar!\x1a\x07")) or header[257:262] == b"ustar":
            raise ValueError("nested archive requires separate scan scope")


def expand_wheel(path: Path, out: Path) -> Stager:
    result = Stager(out)
    with zipfile.ZipFile(path) as archive:
        for i in archive.infolist():
            # ZipInfo can normalize slash characters on Windows. Validate the
            # original member name before relying on its normalized filename.
            if safe_name(i.orig_filename) != safe_name(i.filename):
                raise ValueError("archive path normalized by platform")
            mode = stat.S_IFMT(i.external_attr >> 16)
            if mode not in (0, stat.S_IFDIR if i.is_dir() else stat.S_IFREG):
                raise ValueError("unsupported wheel member type")
            if i.is_dir():
                result.add(i.filename, i.file_size, None)
            else:
                with archive.open(i) as stream:
                    result.add(i.filename, i.file_size, stream)
    if not result.files:
        raise ValueError("empty wheel")
    return result


def expand_sdist(path: Path, out: Path) -> Stager:
    result = Stager(out)
    with tarfile.open(path, "r:gz") as archive:
        for i in archive:
            if not (i.isdir() or i.isfile()):
                raise ValueError("unsupported sdist member type")
            if i.isdir():
                result.add(i.name, i.size, None)
            else:
                stream = archive.extractfile(i)
                if stream is None:
                    raise ValueError("unreadable sdist member")
                with stream:
                    result.add(i.name, i.size, stream)
    if not result.files:
        raise ValueError("empty sdist")
    return result


def stage_dist(dist: Path, out: Path) -> dict:
    if not dist.is_dir() or dist.is_symlink() or out.exists() or out.is_symlink():
        raise ValueError("expected existing dist directory and new staging directory")
    items = {x.name: x for x in dist.iterdir()}
    wheel = [x for x in items if x.endswith(".whl")]
    sdist = [x for x in items if x.endswith(".tar.gz")]
    if len(wheel) != 1 or len(sdist) != 1 or set(items) != META | set(wheel + sdist):
        raise ValueError("unexpected review package inventory")
    for x in items.values():
        if x.is_symlink() or not x.is_file() or x.stat().st_size > MAX_MEMBER:
            raise ValueError("unsupported review file or size")
    expected = {}
    for line in items["SHA256SUMS"].read_text(encoding="utf-8").splitlines():
        fields = line.split("  ", 1)
        if len(fields) != 2 or not HEX.fullmatch(fields[0]) or fields[1] in expected:
            raise ValueError("invalid or duplicate SHA256SUMS entry")
        expected[fields[1]] = fields[0]
    if set(expected) != set(items) - {"SHA256SUMS"}:
        raise ValueError("manifest coverage mismatch")
    if any(sha(items[name]) != digest for name, digest in expected.items()):
        raise ValueError("review package hash mismatch")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir()
        (stage / "metadata").mkdir()
        for name in sorted(META):
            shutil.copyfile(items[name], stage / "metadata" / name)
        w = expand_wheel(items[wheel[0]], stage / "wheel")
        s = expand_sdist(items[sdist[0]], stage / "sdist")
        if w.bytes + s.bytes > MAX_TOTAL:
            raise ValueError("combined extracted payload limit exceeded")
        stage.rename(out)
    return {
        "scope": "all regular extracted wheel/sdist members plus review metadata",
        "sha256": expected,
        "wheel_files": w.files,
        "sdist_files": s.files,
        "metadata_files": len(META),
        "extracted_bytes": w.bytes + s.bytes,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    try:
        report = stage_dist(args.dist, args.out)
    except Exception as exc:
        # Never print archive contents or member names.
        raise SystemExit("Package staging rejected: " + type(exc).__name__) from None
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
