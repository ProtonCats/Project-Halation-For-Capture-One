# SPDX-FileCopyrightText: 2026 ProtonCats and contributors
# SPDX-License-Identifier: MIT
import hashlib
import struct
import tempfile
import unittest
from pathlib import Path

from core import peversion

SIGNATURE = 0xFEEF04BD


def resource_level(number, place):
    """A resource directory with one numbered entry."""
    return struct.pack("<IIHHHHII", 0, 0, 0, 0, 0, 1, number, place)


def pe(version=(1, 2, 3, 4), section=b".rsrc", structure=0x10000, extra=b"", stray=b"", kind=16, narrow=False):
    """A minimal PE file with one version resource: stray stands before it, extra after it; narrow makes a 32-bit one."""
    a, b, c, d = version
    block = struct.pack("<HHH", 92, 52, 0) + "VS_VERSION_INFO\0".encode("utf-16-le") + bytes(2) \
        + struct.pack("<IIII", SIGNATURE, structure, a << 16 | b, c << 16 | d) + bytes(36)
    stray += bytes(-len(stray) % 4)
    body = resource_level(kind, 0x80000018) + resource_level(1, 0x80000030) + resource_level(1033, 0x48) \
        + struct.pack("<IIII", 0x1000 + 0x58 + len(stray), len(block), 0, 0) + stray + block + extra
    head = bytearray(0x200)
    head[:2] = b"MZ"
    struct.pack_into("<I", head, 0x3C, 0x80)
    head[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<HH", head, 0x84, 0x14C if narrow else 0x8664, 1)
    struct.pack_into("<HHH", head, 0x94, 0xF0, 0, 0x10B if narrow else 0x20B)
    directories = 0x98 + (96 if narrow else 112)
    struct.pack_into("<I", head, directories - 4, 16)
    if section == b".rsrc":
        struct.pack_into("<II", head, directories + 16, 0x1000, len(body))
    struct.pack_into("<8sIIII", head, 0x98 + 0xF0, section, len(body), 0x1000, len(body), 0x200)
    return bytes(head) + body


class Version(unittest.TestCase):
    def test_the_four_parts_are_read_in_order(self):
        self.assertEqual(peversion.version_in(pe((16, 9, 0, 3894))), "16.9.0.3894")
        self.assertEqual(peversion.version_in(pe((1, 65535, 2, 65535))), "1.65535.2.65535")

    def test_a_signature_outside_the_resource_section_does_not_count(self):
        self.assertIsNone(peversion.version_in(pe(section=b".text")))
        self.assertIsNone(peversion.version_in(pe(section=b".data") + struct.pack("<IIII", SIGNATURE, 0x10000, 1, 1)))

    def test_a_version_block_of_another_structure_does_not_count(self):
        self.assertIsNone(peversion.version_in(pe(structure=0x20000)))

    def test_the_same_bytes_in_another_resource_are_no_version(self):
        stray = struct.pack("<IIII", SIGNATURE, 0x10000, 9 << 16 | 9, 9 << 16 | 9)
        self.assertEqual(peversion.version_in(pe((16, 5, 2, 1), stray=stray)), "16.5.2.1")
        self.assertIsNone(peversion.version_in(pe(kind=3, stray=stray)))

    def test_a_32_bit_program_has_a_version_too(self):
        self.assertEqual(peversion.version_in(pe((5, 6, 7, 8), narrow=True)), "5.6.7.8")

    def test_a_file_cut_anywhere_never_raises(self):
        whole = pe()
        for size in range(len(whole) - 36):
            self.assertIsNone(peversion.version_in(whole[:size]), size)

    def test_damaged_or_foreign_files_have_no_version(self):
        whole = pe()
        for data in (b"", b"program", b"MZ", whole[:0x90], whole[:0x200], pe(structure=0x20000),
                     whole.replace(b"PE\0\0", b"NE\0\0")):
            with self.subTest(size=len(data)):
                self.assertIsNone(peversion.version_in(data))

    def test_versions_compare_as_numbers(self):
        self.assertGreater(peversion.parts("1.10.0.0"), peversion.parts("1.9.99.99"))
        self.assertEqual(peversion.parts("16.9.0.3894"), (16, 9, 0, 3894))

    def test_id_1_and_second_language_are_found_past_earlier_entries(self):
        # Build a PE whose RT_VERSION directory has a named entry before ID 1, and two languages under ID 1
        # where the first language points to garbage and the second holds the real VS_VERSION_INFO block.
        good = struct.pack("<HHH", 92, 52, 0) + "VS_VERSION_INFO\0".encode("utf-16-le") + bytes(2) \
            + struct.pack("<IIII", SIGNATURE, 0x10000, 3 << 16 | 4, 5 << 16 | 6) + bytes(36)
        bad = b"\x00" * 92
        # Offsets within .rsrc (VA 0x1000):
        # 0x00: root (1 entry -> 0x18)
        # 0x18: name dir (1 named + 1 numbered -> 0x38, 0x50)
        # 0x38: named's lang dir (1 entry -> data at 0x70)
        # 0x50: ID 1's lang dir (2 entries -> bad at 0x70, good at 0x80)
        # 0x70: bad data entry -> 0x90; 0x80: good data entry -> 0x90 + len(bad)
        root = resource_level(16, 0x80000018)
        name_dir = struct.pack("<IIHHHHIIII", 0, 0, 0, 0, 1, 1, 0x80000000, 0x80000038, 1, 0x80000050)
        named_lang = resource_level(1033, 0x70)
        id1_lang = struct.pack("<IIHHHHIIII", 0, 0, 0, 0, 0, 2, 1031, 0x70, 1033, 0x80)
        bad_entry = struct.pack("<IIII", 0x1000 + 0x90, len(bad), 0, 0)
        good_entry = struct.pack("<IIII", 0x1000 + 0x90 + len(bad), len(good), 0, 0)
        body = root + name_dir + named_lang + id1_lang + bad_entry + good_entry + bad + good
        head = bytearray(0x200)
        head[:2] = b"MZ"
        struct.pack_into("<I", head, 0x3C, 0x80)
        head[0x80:0x84] = b"PE\0\0"
        struct.pack_into("<HH", head, 0x84, 0x8664, 1)
        struct.pack_into("<HHH", head, 0x94, 0xF0, 0, 0x20B)
        directories = 0x98 + 112
        struct.pack_into("<I", head, directories - 4, 16)
        struct.pack_into("<II", head, directories + 16, 0x1000, len(body))
        struct.pack_into("<8sIIII", head, 0x98 + 0xF0, b".rsrc", len(body), 0x1000, len(body), 0x200)
        self.assertEqual(peversion.version_in(bytes(head) + body), "3.4.5.6")


class ProgramVersion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name) / "app"
        (self.folder / "bin").mkdir(parents=True)

    def test_version_and_hash_come_from_the_same_bytes(self):
        data = pe((2, 0, 0, 1))
        (self.folder / "bin/app.exe").write_bytes(data)
        self.assertEqual(peversion.program_version(self.folder, "bin/app.exe"), ("2.0.0.1", hashlib.sha256(data).hexdigest()))
        (self.folder / "bin/app.exe").write_bytes(b"no program")
        self.assertEqual(peversion.program_version(self.folder, "bin/app.exe"), (None, hashlib.sha256(b"no program").hexdigest()))

    def test_only_a_regular_file_inside_the_folder_is_read(self):
        outside = self.folder.parent / "outside"
        outside.mkdir()
        (outside / "app.exe").write_bytes(pe())
        (self.folder / "link.exe").symlink_to(outside / "app.exe")
        (self.folder / "inner.exe").write_bytes(pe())
        (self.folder / "inner-link.exe").symlink_to("inner.exe")
        (self.folder / "linked").symlink_to(outside)
        for relative in ("absent.exe", "bin", "link.exe", "inner-link.exe", "linked/app.exe", "../outside/app.exe",
                         str(outside / "app.exe")):
            with self.subTest(relative=relative):
                self.assertEqual(peversion.program_version(self.folder, relative), (None, None))
