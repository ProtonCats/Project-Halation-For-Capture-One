# SPDX-FileCopyrightText: 2026 ProtonCats and contributors
# SPDX-License-Identifier: MIT
"""Each command as a process of its own, from another folder: imports, arguments and exit codes as a user meets them."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Commands(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)

    def command(self, name, *args):
        return subprocess.run([sys.executable, str(ROOT / name), *map(str, args)], cwd=self.folder, capture_output=True,
                              text=True, timeout=30)

    def test_every_command_explains_itself(self):
        for name in ("setup", "run", "core/setup.py", "core/prefix.py", "core/runner.py", "core/display_profile.py"):
            with self.subTest(name=name):
                result = self.command(name, "--help")
                self.assertEqual((result.returncode, result.stderr), (0, ""))
                self.assertIn("usage:", result.stdout)

    def test_a_folder_that_is_no_prefix_ends_in_one_line_or_a_status(self):
        result = self.command("core/prefix.py", "status", "--prefix", self.folder)
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertIn("ready   False", result.stdout)
        cases = (("core/prefix.py", "run", "--runner", self.folder, "--prefix", self.folder, "--", "a.exe"),
                 ("core/display_profile.py", "show", "--prefix", self.folder),
                 ("run", "--data", self.folder))
        for case in cases:
            with self.subTest(command=case[0]):
                result = self.command(*case)
                self.assertEqual((result.returncode, result.stderr.count("\n")), (2, 1), result.stderr)

    def test_the_tree_check_tells_changes_from_errors(self):
        tree, manifest = self.folder / "tree", self.folder / "manifest"
        tree.mkdir()
        (tree / "file").write_text("one")
        self.assertEqual(self.command("core/treehash.py", "snapshot", tree, manifest).returncode, 0)
        self.assertEqual(self.command("core/treehash.py", "compare", tree, manifest).returncode, 0)
        (tree / "file").write_text("two")
        self.assertEqual(self.command("core/treehash.py", "compare", tree, manifest).returncode, 1)
        self.assertEqual(self.command("core/treehash.py", "compare", self.folder / "absent", manifest).returncode, 2)


if __name__ == "__main__":
    unittest.main()
