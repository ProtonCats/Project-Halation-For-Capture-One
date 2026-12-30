# SPDX-FileCopyrightText: 2026 ProtonCats and contributors
# SPDX-License-Identifier: MIT
import unittest
from unittest.mock import patch

from core import vulkan

ALL = sorted(vulkan.REQUIRED)
AMD = 0x1002


def driver(major):
    return major << 22


class Renderer(unittest.TestCase):
    def test_what_keeps_dxvk_off_a_card(self):
        self.assertIsNone(vulkan.lacking(AMD, driver(25), ALL))
        self.assertIn("VK_KHR_load_store_op_none",
                      vulkan.lacking(AMD, driver(25), [n for n in ALL if n != "VK_KHR_load_store_op_none"]))
        self.assertIn("NVIDIA driver 550", vulkan.lacking(vulkan.NVIDIA, driver(550), ALL))
        self.assertIsNone(vulkan.lacking(vulkan.NVIDIA, driver(575), ALL))
        self.assertIsNone(vulkan.lacking(vulkan.NVIDIA, driver(25), ALL))  # NVK

    def test_one_able_card_is_enough_and_doubt_changes_nothing(self):
        bad, good = (AMD, driver(25), []), (AMD, driver(25), ALL)
        for found, unsupported in ([bad], True), ([bad, good], False), ([], False):
            with self.subTest(found=found), patch.object(vulkan, "cards", return_value=found):
                self.assertEqual(vulkan.dxvk_unsupported() is not None, unsupported)
        with patch.object(vulkan, "cards", side_effect=OSError):
            self.assertIsNone(vulkan.dxvk_unsupported())
