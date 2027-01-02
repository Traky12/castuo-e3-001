"""Synthetic archives only; no real keys or secret values."""
import hashlib
import importlib.util
import io
import stat
import tarfile
import zipfile
from pathlib import Path

import pytest

MODULE = Path(__file__).parents[1] / "scripts" / "stage_package_scan.py"
SPEC = importlib.util.spec_from_file_location("stage_package_scan", MODULE)
scan = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scan)


def fixture(root, wheel_name="package.py", tar_name="pkg/module.py", symlink=False, duplicate=False):
    root.mkdir()
    # zipfile on Windows normalizes a backslash at write time. Use a
    # same-length marker and rewrite both raw filename records for that case.
    raw_backslash = "\\" in wheel_name
    raw_name = wheel_name.replace("\\", "@") if raw_backslash else wheel_name
    with zipfile.ZipFile(root / "package.whl", "w") as w:
        w.writestr(raw_name, b"synthetic module")
        if duplicate:
            w.writestr("PACKAGE.PY", b"duplicate case")
        if symlink:
            entry = zipfile.ZipInfo("link")
            entry.create_system = 3
            entry.external_attr = (stat.S_IFLNK | 0o777) << 16
            w.writestr(entry, "package.py")
    if raw_backslash:
        wheel = root / "package.whl"
        blob = wheel.read_bytes()
        assert blob.count(raw_name.encode()) == 2
        wheel.write_bytes(blob.replace(raw_name.encode(), wheel_name.encode()))
        with zipfile.ZipFile(wheel) as z:
            assert z.infolist()[0].orig_filename == wheel_name
    with tarfile.open(root / "package.tar.gz", "w:gz") as t:
        b = b"synthetic source"
        i = tarfile.TarInfo(tar_name)
        i.size = len(b)
        t.addfile(i, io.BytesIO(b))
    (root / "runtime.cdx.json").write_text("{}")
    (root / "source.json").write_text("{}")
    seal(root)


def seal(root):
    (root / "SHA256SUMS").write_text(
        "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
                for p in sorted(root.iterdir()) if p.name != "SHA256SUMS")
    )


def test_stages_all_regular_package_files(tmp_path):
    dist, stage = tmp_path / "dist", tmp_path / "stage"
    fixture(dist)
    report = scan.stage_dist(dist, stage)
    assert report["wheel_files"] == report["sdist_files"] == 1
    assert report["metadata_files"] == 3
    assert (stage / "wheel/package.py").read_bytes() == b"synthetic module"
    assert (stage / "sdist/pkg/module.py").read_bytes() == b"synthetic source"
    assert (stage / "metadata/SHA256SUMS").is_file()
    assert len(list(p for p in stage.rglob("*") if p.is_file())) == 5


@pytest.mark.parametrize("name", ["../outside", "/absolute", "dir/../inside", "dir\\escape", "C:/bad",
                                  "NUL.txt", "dir/COM1", "dir/file.", "dir/file ", "dir/q?"])
def test_wheel_paths_rejected(tmp_path, name):
    dist, stage = tmp_path / "dist", tmp_path / "stage"
    fixture(dist, wheel_name=name)
    with pytest.raises(ValueError):
        scan.stage_dist(dist, stage)
    assert not stage.exists()


def test_tar_traversal_rejected(tmp_path):
    dist, stage = tmp_path / "dist", tmp_path / "stage"
    fixture(dist, tar_name="../outside")
    with pytest.raises(ValueError):
        scan.stage_dist(dist, stage)
    assert not stage.exists()


def test_wheel_symlink_rejected(tmp_path):
    dist, stage = tmp_path / "dist", tmp_path / "stage"
    fixture(dist, symlink=True)
    with pytest.raises(ValueError):
        scan.stage_dist(dist, stage)
    assert not stage.exists()


def test_tar_symlink_rejected(tmp_path):
    dist, stage = tmp_path / "dist", tmp_path / "stage"
    fixture(dist)
    with tarfile.open(dist / "package.tar.gz", "w:gz") as t:
        obj = tarfile.TarInfo("link")
        obj.type = tarfile.SYMTYPE
        obj.linkname = "outside"
        t.addfile(obj)
    seal(dist)
    with pytest.raises(ValueError):
        scan.stage_dist(dist, stage)
    assert not stage.exists()


def test_duplicate_case_path_rejected(tmp_path):
    dist, stage = tmp_path / "dist", tmp_path / "stage"
    fixture(dist, duplicate=True)
    with pytest.raises(ValueError):
        scan.stage_dist(dist, stage)
    assert not stage.exists()


def test_hash_mismatch_rejected(tmp_path):
    dist, stage = tmp_path / "dist", tmp_path / "stage"
    fixture(dist)
    (dist / "source.json").write_text("changed")
    with pytest.raises(ValueError):
        scan.stage_dist(dist, stage)
    assert not stage.exists()


def test_unlisted_file_rejected(tmp_path):
    dist, stage = tmp_path / "dist", tmp_path / "stage"
    fixture(dist)
    (dist / "unexpected.txt").write_text("synthetic")
    with pytest.raises(ValueError):
        scan.stage_dist(dist, stage)
    assert not stage.exists()


def test_missing_manifest_entry_rejected(tmp_path):
    dist, stage = tmp_path / "dist", tmp_path / "stage"
    fixture(dist)
    lines = (dist / "SHA256SUMS").read_text().splitlines()
    (dist / "SHA256SUMS").write_text("\n".join(lines[:-1]) + "\n")
    with pytest.raises(ValueError):
        scan.stage_dist(dist, stage)
    assert not stage.exists()


def test_size_bound_rejected(tmp_path, monkeypatch):
    dist, stage = tmp_path / "dist", tmp_path / "stage"
    fixture(dist)
    monkeypatch.setattr(scan, "MAX_TOTAL", 4)
    with pytest.raises(ValueError):
        scan.stage_dist(dist, stage)
    assert not stage.exists()


def test_existing_destination_rejected(tmp_path):
    dist, stage = tmp_path / "dist", tmp_path / "stage"
    fixture(dist)
    stage.mkdir()
    with pytest.raises(ValueError):
        scan.stage_dist(dist, stage)


def test_nested_archive_rejected(tmp_path):
    dist, stage = tmp_path / "dist", tmp_path / "stage"
    fixture(dist)
    nested = io.BytesIO()
    with zipfile.ZipFile(nested, "w") as z:
        z.writestr("payload.txt", "synthetic nested payload")
    with zipfile.ZipFile(dist / "package.whl", "w") as w:
        w.writestr("nested.bin", nested.getvalue())
    seal(dist)
    with pytest.raises(ValueError):
        scan.stage_dist(dist, stage)
    assert not stage.exists()
