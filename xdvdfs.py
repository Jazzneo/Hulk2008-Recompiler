"""XDVDFS reader and extractor for Xbox 360 game discs (stdlib only).

An Xbox 360 XGD2 image carries the game in an XDVDFS volume.  On the retail
discs this port targets, the game data origin is 0xFD90000 and the XDVDFS
volume descriptor is 64 KiB later at 0xFDA0000; sector numbers are relative
to the data origin, not to the descriptor.  The reader also accepts a plain
XDVDFS image (descriptor and data at offset 0) and falls back to a scan, so it
is not tied to one pressing.

Layout used here:

* volume descriptor (2048 bytes at the descriptor offset)
    -  0: ``MICROSOFT*XBOX*MEDIA``
    - 20: root directory start sector (u32 LE, relative to the data origin)
    - 24: root directory size in bytes (u32 LE)
* directory entry
    -  0: left child offset / 4 (u16 LE; 0 or 0xFFFF = none)
    -  2: right child offset / 4 (u16 LE; 0 or 0xFFFF = none)
    -  4: file start sector (u32 LE, relative to the partition)
    -  8: file size in bytes (u32 LE)
    - 12: attributes (0x10 = directory)
    - 13: name length
    - 14: name (not NUL terminated)

Entries form a binary tree inside one directory extent.  This module walks
the tree instead of assuming the entries are contiguous, which also makes a
corrupt image fail with a named error rather than a wrong tree.

The reader is deliberately read-only and never writes outside the
destination passed to :meth:`XdvdfsVolume.extract`.
"""

from __future__ import annotations

import argparse
import os
import struct
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Iterator, Optional

SECTOR_SIZE = 2048
MAGIC = b"MICROSOFT*XBOX*MEDIA"
NO_CHILD = (0, 0xFFFF)
MAX_DIRECTORY_BYTES = 32 * 1024 * 1024
COPY_CHUNK = 4 * 1024 * 1024

# (volume descriptor offset, game-data origin) pairs to try first.  XGD2
# puts the game partition at 0xFD90000 and its descriptor 64 KiB later; a
# plain XDVDFS image has both at 0.
KNOWN_VOLUME_OFFSETS = (
    (0xFDA0000, 0xFD90000),
    (0xFD90000, 0xFD90000),
    (0xFDA0000, 0xFDA0000),
    (0, 0),
)
DESCRIPTOR_LEAD = 0x10000


class XdvdfsError(Exception):
    """The image is not an XDVDFS volume this reader can trust."""


class ExtractionCancelled(Exception):
    """The caller asked to stop extraction."""


@dataclass(frozen=True)
class FileEntry:
    path: str
    sector: int
    size: int


@dataclass(frozen=True)
class _RawEntry:
    name: str
    sector: int
    size: int
    attributes: int

    @property
    def is_directory(self) -> bool:
        return bool(self.attributes & 0x10)


class XdvdfsVolume:
    """A read-only XDVDFS volume inside an ISO image."""

    def __init__(self, image: os.PathLike[str] | str, require_default_xex: bool = True):
        self.image = Path(image)
        try:
            self.image_size = self.image.stat().st_size
        except OSError as exc:
            raise XdvdfsError(f"cannot read {self.image}: {exc}") from exc
        if self.image_size < SECTOR_SIZE:
            raise XdvdfsError(f"{self.image} is too small to be a disc image")

        self._handle = open(self.image, "rb", buffering=0)
        try:
            self.descriptor_offset, self.partition_offset = self._find_volume()
            descriptor = self._read_at(self.descriptor_offset, SECTOR_SIZE)
            if descriptor[: len(MAGIC)] != MAGIC:
                raise XdvdfsError("volume descriptor is missing its magic")
            self.root_sector, self.root_size = struct.unpack_from("<II", descriptor, 20)
            if not 0 < self.root_size <= MAX_DIRECTORY_BYTES:
                raise XdvdfsError(f"implausible root directory size: {self.root_size}")
            if self.root_size % 4:
                raise XdvdfsError(f"root directory size is not 4-byte aligned: {self.root_size}")
            self._read_directory(self.root_sector, self.root_size)
            if require_default_xex and not any(
                entry.name.lower() == "default.xex" and not entry.is_directory
                for entry in self._read_directory(self.root_sector, self.root_size)
            ):
                raise XdvdfsError("the volume has no default.xex at its root")
        except Exception:
            self._handle.close()
            raise

    def close(self) -> None:
        self._handle.close()

    def __enter__(self) -> "XdvdfsVolume":
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    # -- locating the volume -------------------------------------------------

    def _plausible_volume(self, descriptor_offset: int, data_origin: int) -> bool:
        if descriptor_offset < 0 or descriptor_offset + SECTOR_SIZE > self.image_size:
            return False
        if data_origin < 0 or data_origin >= self.image_size:
            return False
        try:
            descriptor = self._read_at(descriptor_offset, SECTOR_SIZE)
        except XdvdfsError:
            return False
        if descriptor[: len(MAGIC)] != MAGIC:
            return False
        root_sector, root_size = struct.unpack_from("<II", descriptor, 20)
        if not 0 < root_size <= MAX_DIRECTORY_BYTES or root_size % 4:
            return False
        root_offset = data_origin + root_sector * SECTOR_SIZE
        if root_offset + root_size > self.image_size:
            return False
        try:
            entries = self._read_raw_directory(
                data_origin, root_sector, root_size, require_default_xex=True
            )
        except XdvdfsError:
            return False
        return any(
            entry.name.lower() == "default.xex" and not entry.is_directory
            for entry in entries
        )

    def _find_volume(self) -> tuple[int, int]:
        for descriptor_offset, data_origin in KNOWN_VOLUME_OFFSETS:
            if self._plausible_volume(descriptor_offset, data_origin):
                return descriptor_offset, data_origin

        overlap = len(MAGIC) - 1
        stream = open(self.image, "rb", buffering=0)
        try:
            position = 0
            tail = b""
            while True:
                chunk = stream.read(16 * 1024 * 1024)
                if not chunk:
                    break
                data = tail + chunk
                start = 0
                while True:
                    found = data.find(MAGIC, start)
                    if found < 0:
                        break
                    descriptor_offset = position - len(tail) + found
                    for data_origin in (
                        descriptor_offset - DESCRIPTOR_LEAD,
                        descriptor_offset,
                    ):
                        if self._plausible_volume(descriptor_offset, data_origin):
                            return descriptor_offset, data_origin
                    start = found + 1
                tail = data[-overlap:]
                position += len(chunk)
        finally:
            stream.close()
        raise XdvdfsError(
            "no XDVDFS game partition found; this is not an Xbox 360 game image"
        )

    # -- reading -------------------------------------------------------------

    def _read_at(self, offset: int, size: int) -> bytes:
        if offset < 0 or size < 0 or offset + size > self.image_size:
            raise XdvdfsError(
                f"read outside the image: offset {offset}, size {size}, "
                f"image {self.image_size}"
            )
        self._handle.seek(offset)
        data = self._handle.read(size)
        if len(data) != size:
            raise XdvdfsError(f"short read at offset {offset}: {len(data)} of {size}")
        return data

    def _read_extent(self, start_sector: int, size: int) -> bytes:
        return self._read_at(self.partition_offset + start_sector * SECTOR_SIZE, size)

    def _read_raw_directory(
        self, partition_offset: int, start_sector: int, size: int, require_default_xex: bool = False
    ) -> list[_RawEntry]:
        if not 0 < size <= MAX_DIRECTORY_BYTES:
            raise XdvdfsError(f"implausible directory size: {size}")
        if size % 4:
            raise XdvdfsError(f"directory size is not 4-byte aligned: {size}")
        data = self._read_at(partition_offset + start_sector * SECTOR_SIZE, size)
        if require_default_xex and len(data) < 14:
            raise XdvdfsError("directory extent is too small")

        entries: list[_RawEntry] = []
        pending = [0]
        seen_offsets: set[int] = set()
        while pending:
            offset = pending.pop()
            if offset in seen_offsets:
                raise XdvdfsError(f"directory tree cycle at offset {offset}")
            seen_offsets.add(offset)
            if offset % 4:
                raise XdvdfsError(f"un-aligned directory entry at offset {offset}")
            if offset + 14 > len(data):
                raise XdvdfsError(f"directory entry at {offset} runs past the extent")
            left, right, sector, file_size, attributes, name_length = struct.unpack_from(
                "<HHIIBB", data, offset
            )
            if name_length == 0 or offset + 14 + name_length > len(data):
                raise XdvdfsError(f"bad name length {name_length} at offset {offset}")
            raw_name = data[offset + 14 : offset + 14 + name_length]
            try:
                name = raw_name.decode("utf-8")
            except UnicodeDecodeError:
                name = raw_name.decode("latin-1")
            if (
                not name
                or name in (".", "..")
                or "/" in name
                or "\\" in name
                or "\0" in name
            ):
                raise XdvdfsError(f"unsafe file name in directory at offset {offset}")
            entries.append(_RawEntry(name, sector, file_size, attributes))
            for child in (left, right):
                if child in NO_CHILD:
                    continue
                child_offset = child * 4
                if child_offset >= len(data):
                    raise XdvdfsError(
                        f"child offset {child_offset} is outside a {len(data)}-byte directory"
                    )
                pending.append(child_offset)
        return entries

    def _read_directory(self, start_sector: int, size: int) -> list[_RawEntry]:
        return self._read_raw_directory(
            self.partition_offset, start_sector, size
        )

    # -- public listing ------------------------------------------------------

    def walk(self) -> Iterator[FileEntry]:
        """Yield every file, depth first, with a forward-slash relative path."""
        pending: list[tuple[str, int, int]] = [("", self.root_sector, self.root_size)]
        seen_directories: set[tuple[int, int]] = set()
        while pending:
            prefix, sector, size = pending.pop()
            key = (sector, size)
            if key in seen_directories:
                raise XdvdfsError(f"directory loop at {prefix or '/'}")
            seen_directories.add(key)
            entries = self._read_directory(sector, size)
            subdirectories: list[tuple[str, int, int]] = []
            for entry in entries:
                relative = prefix + entry.name
                if entry.is_directory:
                    subdirectories.append((relative + "/", entry.sector, entry.size))
                else:
                    yield FileEntry(relative, entry.sector, entry.size)
            # Push in reverse so the traversal reads in name order.
            subdirectories.sort(key=lambda item: item[0], reverse=True)
            pending.extend(subdirectories)

    def files(self) -> list[FileEntry]:
        return sorted(self.walk(), key=lambda entry: entry.path)

    # -- extraction ----------------------------------------------------------

    def extract(
        self,
        destination: os.PathLike[str] | str,
        progress: Optional[Callable[[int, int, int, int, str], None]] = None,
        cancelled: Optional[Callable[[], bool]] = None,
    ) -> tuple[int, int]:
        """Write the volume into *destination*; return (files, logical bytes).

        ``progress(done_files, total_files, done_bytes, total_bytes, path)``
        is called after every file.  Hard links are used when two entries
        point at the same sector and size, so a disc with duplicate payloads
        does not consume a second copy.
        """
        destination = Path(destination)
        if destination.exists() and any(destination.iterdir()):
            raise XdvdfsError(f"destination is not empty: {destination}")
        destination.mkdir(parents=True, exist_ok=True)

        entries = self.files()
        total_bytes = sum(entry.size for entry in entries)
        done_bytes = 0
        links: dict[tuple[int, int], Path] = {}

        for index, entry in enumerate(entries, 1):
            if cancelled is not None and cancelled():
                raise ExtractionCancelled("extraction cancelled")
            target = destination.joinpath(*entry.path.split("/"))
            target.parent.mkdir(parents=True, exist_ok=True)
            key = (entry.sector, entry.size)
            if entry.size > 0 and key in links:
                os.link(links[key], target)
            else:
                self._copy_file(entry, target, cancelled)
                if entry.size > 0:
                    links[key] = target
            done_bytes += entry.size
            if progress is not None:
                progress(index, len(entries), done_bytes, total_bytes, entry.path)
        return len(entries), total_bytes

    def _copy_file(
        self,
        entry: FileEntry,
        target: Path,
        cancelled: Optional[Callable[[], bool]],
    ) -> None:
        if entry.size == 0:
            target.write_bytes(b"")
            return
        source_offset = self.partition_offset + entry.sector * SECTOR_SIZE
        if source_offset + entry.size > self.image_size:
            raise XdvdfsError(
                f"{entry.path}: data runs past the end of the image "
                f"({source_offset + entry.size} > {self.image_size})"
            )
        self._handle.seek(source_offset)
        remaining = entry.size
        with open(target, "wb") as output:
            while remaining:
                if cancelled is not None and cancelled():
                    raise ExtractionCancelled("extraction cancelled")
                chunk = self._handle.read(min(COPY_CHUNK, remaining))
                if not chunk:
                    raise XdvdfsError(f"{entry.path}: image ended while reading")
                output.write(chunk)
                remaining -= len(chunk)
        written = target.stat().st_size
        if written != entry.size:
            raise XdvdfsError(f"{entry.path}: wrote {written} of {entry.size} bytes")


def _print_progress(done: int, total: int, done_bytes: int, total_bytes: int, path: str) -> None:
    percent = (done_bytes * 100 // total_bytes) if total_bytes else 100
    print(f"\r{percent:3d}%  {done}/{total} files  {path[:60]:<60}", end="", file=sys.stderr, flush=True)


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    subparsers = parser.add_subparsers(dest="command", required=True)
    list_parser = subparsers.add_parser("list", help="list the files in the volume")
    list_parser.add_argument("image")
    extract_parser = subparsers.add_parser("extract", help="extract the volume")
    extract_parser.add_argument("image")
    extract_parser.add_argument("destination")
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        with XdvdfsVolume(args.image) as volume:
            if args.command == "list":
                files = volume.files()
                for entry in files:
                    print(f"{entry.size:>12}  {entry.path}")
                print(
                    f"{len(files)} files, {sum(entry.size for entry in files)} bytes, "
                    f"descriptor at 0x{volume.descriptor_offset:X}, "
                    f"data at 0x{volume.partition_offset:X}",
                    file=sys.stderr,
                )
            else:
                count, size = volume.extract(args.destination, progress=_print_progress)
                print(
                    f"\nextracted {count} files, {size} bytes to {args.destination}",
                    file=sys.stderr,
                )
    except (XdvdfsError, ExtractionCancelled) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
