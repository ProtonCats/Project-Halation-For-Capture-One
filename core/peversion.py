# SPDX-FileCopyrightText: 2026 ProtonCats and contributors
# SPDX-License-Identifier: MIT
"""The file version a Windows program carries in its version resource."""
import hashlib
import os
from pathlib import Path
import stat
import struct

SIGNATURE, VERSION_RESOURCE = 0xFEEF04BD, 16
RESOURCES = 2  # the entry of the resource directory among the header's data directories
FIXED = 40  # where the fixed block starts in a version resource: three sizes, "VS_VERSION_INFO" and padding


def version_in(data):
    """The four-part version from the fixed block of a PE file's version resource, or None.

    The resource directory is walked down to that resource: the same bytes in an icon or a text are no version.
    """
    try:
        pe = struct.unpack_from("<I", data, 0x3C)[0]
        if data[:2] != b"MZ" or data[pe:pe + 4] != b"PE\0\0":
            return None
        count, optional = struct.unpack_from("<H", data, pe + 6)[0], struct.unpack_from("<H", data, pe + 20)[0]
        directories = {0x10B: 96, 0x20B: 112}.get(struct.unpack_from("<H", data, pe + 24)[0])
        if directories is None or optional < directories + (RESOURCES + 1) * 8 \
                or struct.unpack_from("<I", data, pe + 24 + directories - 4)[0] <= RESOURCES:
            return None
        sections = [struct.unpack_from("<IIII", data, pe + 24 + optional + number * 40 + 8) for number in range(count)]

        def offset(address):
            for _, start, size, raw in sections:
                if start <= address < start + size:
                    return address - start + raw
            raise ValueError(f"{address:#x} is outside every section")

        root = offset(struct.unpack_from("<I", data, pe + 24 + directories + RESOURCES * 8)[0])

        def entries(directory):
            named, numbered = struct.unpack_from("<HH", data, directory + 12)
            return (struct.unpack_from("<II", data, directory + 16 + number * 8) for number in range(named + numbered))

        at = next((place for kind, place in entries(root) if kind == VERSION_RESOURCE), None)
        if at is None or not at & 0x80000000:
            return None
        # Prefer standard VS_VERSION_INFO resource ID 1, then fall back to any other name/language entry.
        name_entries = list(entries(root + (at & 0x7FFFFFFF)))
        name_entries.sort(key=lambda item: item[0] != 1)
        for _, name_place in name_entries:
            if not name_place & 0x80000000:
                continue
            for _, lang_place in entries(root + (name_place & 0x7FFFFFFF)):
                if lang_place & 0x80000000:
                    continue
                try:
                    block = offset(struct.unpack_from("<I", data, root + lang_place)[0])
                    if data[block + 6:block + 38] != "VS_VERSION_INFO\0".encode("utf-16-le"):
                        continue
                    signature, structure, high, low = struct.unpack_from("<IIII", data, block + FIXED)
                    if (signature, structure) == (SIGNATURE, 0x10000):
                        return f"{high >> 16}.{high & 0xFFFF}.{low >> 16}.{low & 0xFFFF}"
                except (struct.error, ValueError):
                    continue
        return None
    except (struct.error, ValueError):
        return None


def parts(version):
    """A version as numbers, so 1.10 is higher than 1.9."""
    return tuple(int(part) for part in version.split("."))


def program_version(folder, relative):
    """(version, SHA-256) of a program, both from one read; (None, None) unless it is a regular file inside folder."""
    path = Path(folder) / relative
    try:
        if not stat.S_ISREG(os.lstat(path).st_mode) or not path.resolve().is_relative_to(Path(folder).resolve()):
            return None, None
        data = path.read_bytes()
    except OSError:
        return None, None
    return version_in(data), hashlib.sha256(data).hexdigest()
