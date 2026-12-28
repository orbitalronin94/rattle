#!/usr/bin/env python3
"""Create, verify, and restore checksummed backups of regular disk-image files only."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import tempfile
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCHEMA = "rattle-ronin-image-backup-v1"
CHUNK = 8 * 1024 * 1024


class BackupError(Exception):
    pass


def require_non_symlink_directory_chain(path: Path) -> None:
    """Require every existing component of a directory path to be a real directory."""
    absolute = Path(os.path.abspath(path))
    current = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current = current / part
        try:
            info = current.lstat()
        except OSError as exc:
            raise BackupError(f"cannot inspect directory path component {current}: {exc}") from exc
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise BackupError(f"directory path contains a symlink or non-directory component: {current}")


def require_no_symlink_ancestors(path: Path) -> None:
    """Reject symlinked ancestors even when the final file itself is regular."""
    require_non_symlink_directory_chain(path.parent)


def regular_file(path: Path) -> os.stat_result:
    require_no_symlink_ancestors(path)
    try:
        info = path.lstat()
    except OSError as exc:
        raise BackupError(f"cannot stat path: {path}: {exc}") from exc
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        raise BackupError(f"refusing non-regular file or symlink: {path}")
    return info


def digest_file(path: Path) -> tuple[str, int]:
    info_before = regular_file(path)
    digest = hashlib.sha256()
    total = 0
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise BackupError(f"cannot open file safely: {path}: {exc}") from exc
    try:
        opened = os.fstat(fd)
        if not stat.S_ISREG(opened.st_mode) or (opened.st_dev, opened.st_ino) != (info_before.st_dev, info_before.st_ino):
            raise BackupError("file identity changed while opening")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            while True:
                block = stream.read(CHUNK)
                if not block:
                    break
                digest.update(block)
                total += len(block)
        after = os.fstat(fd)
        if (opened.st_size, opened.st_mtime_ns, opened.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
            raise BackupError("source changed while hashing")
        if total != after.st_size:
            raise BackupError("file size changed while hashing")
    finally:
        os.close(fd)
    return digest.hexdigest(), total


def copy_and_hash(source: Path, destination: Path, destination_fd: int | None = None) -> tuple[str, int]:
    before = regular_file(source)
    digest = hashlib.sha256()
    total = 0
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        src_fd = os.open(source, flags)
    except OSError as exc:
        raise BackupError(f"cannot open source safely: {exc}") from exc
    owns_destination_fd = destination_fd is None
    dst_fd = destination_fd
    try:
        opened = os.fstat(src_fd)
        if not stat.S_ISREG(opened.st_mode) or (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino):
            raise BackupError("source identity changed while opening")
        if dst_fd is None:
            dst_flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
            try:
                dst_fd = os.open(destination, dst_flags, 0o600)
            except OSError as exc:
                raise BackupError(f"cannot create destination safely: {exc}") from exc
        dst_info = os.fstat(dst_fd)
        if not stat.S_ISREG(dst_info.st_mode):
            raise BackupError("destination descriptor is not a regular file")
        os.fchmod(dst_fd, 0o600)
        os.lseek(dst_fd, 0, os.SEEK_SET)
        os.ftruncate(dst_fd, 0)
        with os.fdopen(src_fd, "rb", closefd=False) as src, os.fdopen(dst_fd, "wb", closefd=False) as dst:
            while True:
                block = src.read(CHUNK)
                if not block:
                    break
                dst.write(block)
                digest.update(block)
                total += len(block)
            dst.flush()
            os.fsync(dst.fileno())
        after = os.fstat(src_fd)
        if (opened.st_size, opened.st_mtime_ns, opened.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
            raise BackupError("source changed during backup")
        if total != after.st_size:
            raise BackupError("source size changed during backup")
    finally:
        os.close(src_fd)
        if owns_destination_fd and dst_fd is not None:
            os.close(dst_fd)
    return digest.hexdigest(), total


def load_manifest(directory: Path) -> dict:
    regular_file(directory / "manifest.json")
    try:
        data = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise BackupError(f"invalid backup manifest: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise BackupError("unsupported backup manifest schema")
    if data.get("image") != "disk.img":
        raise BackupError("unexpected backup payload name")
    size, sha = data.get("size_bytes"), data.get("sha256")
    if type(size) is not int or size < 0 or not isinstance(sha, str) or len(sha) != 64:
        raise BackupError("invalid size or SHA-256 in manifest")
    try:
        int(sha, 16)
    except ValueError as exc:
        raise BackupError("manifest SHA-256 is not hexadecimal") from exc
    return data


def verify_backup(directory: Path) -> dict:
    require_non_symlink_directory_chain(directory)
    info = directory.lstat()
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise BackupError("backup path must be a non-symlink directory")
    manifest = load_manifest(directory)
    actual_sha, actual_size = digest_file(directory / "disk.img")
    if actual_size != manifest["size_bytes"] or actual_sha != manifest["sha256"]:
        raise BackupError("backup payload does not match manifest")
    return manifest


def backup(source: Path, destination: Path) -> dict:
    regular_file(source)
    if destination.exists() or destination.is_symlink():
        raise BackupError(f"refusing to overwrite backup destination: {destination}")
    parent = destination.parent
    require_non_symlink_directory_chain(parent)
    try:
        destination.mkdir(mode=0o700)
    except FileExistsError as exc:
        raise BackupError("backup destination appeared during creation") from exc
    try:
        sha, size = copy_and_hash(source, destination / "disk.img")
        manifest = {
            "schema": SCHEMA,
            "image": "disk.img",
            "size_bytes": size,
            "sha256": sha,
            "source_name": source.name,
            "verification": "sha256",
        }
        manifest_path = destination / "manifest.json"
        with manifest_path.open("x", encoding="utf-8") as stream:
            json.dump(manifest, stream, sort_keys=True, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        verify_backup(destination)
        return manifest
    except Exception:
        import shutil
        shutil.rmtree(destination, ignore_errors=True)
        raise


def restore(directory: Path, destination: Path) -> dict:
    manifest = verify_backup(directory)
    parent = destination.parent
    require_non_symlink_directory_chain(parent)
    if destination.exists() or destination.is_symlink():
        raise BackupError(f"refusing to overwrite restore destination: {destination}")
    fd, temp_name = tempfile.mkstemp(prefix=".rattle-restore-", dir=parent)
    temp = Path(temp_name)
    try:
        try:
            sha, size = copy_and_hash(directory / "disk.img", temp, destination_fd=fd)
        finally:
            os.close(fd)
        if size != manifest["size_bytes"] or sha != manifest["sha256"]:
            raise BackupError("restored copy failed SHA-256 verification")
        # Hard-link publication is atomic and fails rather than replacing an existing path.
        try:
            os.link(temp, destination, follow_symlinks=False)
        except FileExistsError as exc:
            raise BackupError(f"restore destination appeared during copy: {destination}") from exc
        return {"destination": str(destination), "size_bytes": size, "sha256": sha, "verified": True}
    finally:
        try:
            temp.unlink()
        except FileNotFoundError:
            pass


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_backup = sub.add_parser("backup", help="back up a regular image file into a new directory")
    p_backup.add_argument("source", type=Path)
    p_backup.add_argument("backup_dir", type=Path)
    p_verify = sub.add_parser("verify", help="verify backup payload against manifest")
    p_verify.add_argument("backup_dir", type=Path)
    p_restore = sub.add_parser("restore", help="restore to a new regular file; never overwrite")
    p_restore.add_argument("backup_dir", type=Path)
    p_restore.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "backup":
            result = backup(args.source, args.backup_dir)
        elif args.command == "verify":
            result = verify_backup(args.backup_dir)
        else:
            result = restore(args.backup_dir, args.destination)
    except BackupError as exc:
        parser.exit(2, f"backup error: {exc}\n")
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
