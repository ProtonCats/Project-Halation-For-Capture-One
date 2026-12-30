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

    def test_enumeration_errors_raise_instead_of_reading_unfilled_buffers(self):
        class FakeVk:
            def __init__(self, fail_at):
                self.fail_at = fail_at
                self.destroyed = False
                self.props_called = False

            def vkCreateInstance(self, info, alloc, out):
                out._obj.value = 1
                return 0

            def vkDestroyInstance(self, inst, alloc):
                self.destroyed = True

            def vkEnumeratePhysicalDevices(self, inst, count, devs):
                if devs is None:
                    count._obj.value = 1
                    return 0
                if self.fail_at == "devices":
                    return -1
                devs[0] = 0x1234
                return 0

            def vkGetPhysicalDeviceProperties(self, dev, head):
                self.props_called = True
                if not dev.value:
                    raise AssertionError("NULL device passed to vkGetPhysicalDeviceProperties")
                head[2], head[1], head[4] = AMD, driver(25), 2

            def vkEnumerateDeviceExtensionProperties(self, dev, layer, number, names):
                if names is None:
                    if self.fail_at == "ext-count":
                        return -1
                    number._obj.value = 1
                    return 0
                if self.fail_at == "ext-list":
                    return -1
                names[0].name = b"VK_EXT_robustness2"
                return 0

        for stage in ("devices", "ext-count", "ext-list"):
            with self.subTest(stage=stage):
                fake = FakeVk(stage)
                with patch.object(vulkan.ctypes, "CDLL", return_value=fake):
                    with self.assertRaises(OSError):
                        vulkan.cards()
                    self.assertTrue(fake.destroyed)
                    if stage == "devices":
                        self.assertFalse(fake.props_called)
                    self.assertIsNone(vulkan.dxvk_unsupported())
