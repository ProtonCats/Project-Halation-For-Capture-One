# SPDX-FileCopyrightText: 2026 ProtonCats and contributors
# SPDX-License-Identifier: MIT
"""Whether any graphics card here can run DXVK, the runner's Direct3D. Where none can, the app dies at its start."""
import ctypes

# DXVK 3's required extensions and NVIDIA's lowest driver: github.com/doitsujin/dxvk/wiki/Driver-support
REQUIRED = {"VK_EXT_depth_clip_enable", "VK_EXT_robustness2", "VK_EXT_transform_feedback",
            "VK_KHR_load_store_op_none", "VK_KHR_maintenance5", "VK_KHR_maintenance6"}
NVIDIA, NVIDIA_OLDEST, CPU = 0x10DE, 575, 4


def lacking(vendor, driver, extensions):
    """What keeps DXVK off one card, or None."""
    major = driver >> 22
    # NVIDIA's own driver numbers itself from 100 up; Mesa's NVK carries Mesa's version, far below.
    if vendor == NVIDIA and 100 <= major < NVIDIA_OLDEST:
        return f"NVIDIA driver {major}, DXVK needs {NVIDIA_OLDEST} or newer"
    missing = sorted(REQUIRED - set(extensions))
    return f"the driver lacks {', '.join(missing)}" if missing else None


class Created(ctypes.Structure):  # VkInstanceCreateInfo
    _fields_ = [("type", ctypes.c_int), ("next", ctypes.c_void_p), ("flags", ctypes.c_uint32),
                ("app", ctypes.c_void_p), ("layers", ctypes.c_uint32), ("layer_names", ctypes.c_void_p),
                ("extensions", ctypes.c_uint32), ("extension_names", ctypes.c_void_p)]


class Extension(ctypes.Structure):  # VkExtensionProperties
    _fields_ = [("name", ctypes.c_char * 256), ("version", ctypes.c_uint32)]


def cards():
    """(vendor, driver version, extension names) of each graphics card; software renderers are left out."""
    vk = ctypes.CDLL("libvulkan.so.1")
    instance, pointer = ctypes.c_void_p(), ctypes.c_void_p
    count = ctypes.c_uint32()
    if vk.vkCreateInstance(ctypes.byref(Created(type=1)), None, ctypes.byref(instance)):
        raise OSError("no Vulkan instance")
    try:
        if vk.vkEnumeratePhysicalDevices(instance, ctypes.byref(count), None) < 0:
            raise OSError("no Vulkan devices")
        devices = (pointer * count.value)()
        vk.vkEnumeratePhysicalDevices(instance, ctypes.byref(count), devices)
        found = []
        for device in map(pointer, devices[:count.value]):
            # VkPhysicalDeviceProperties: api, driver, vendor, device and type, then far less than this buffer.
            head = (ctypes.c_uint32 * 1024)()
            vk.vkGetPhysicalDeviceProperties(device, head)
            if head[4] == CPU:
                continue
            number = ctypes.c_uint32()
            vk.vkEnumerateDeviceExtensionProperties(device, None, ctypes.byref(number), None)
            names = (Extension * number.value)()
            vk.vkEnumerateDeviceExtensionProperties(device, None, ctypes.byref(number), names)
            found.append((head[2], head[1], [e.name.decode() for e in names[:number.value]]))
        return found
    finally:
        vk.vkDestroyInstance(instance, None)


def dxvk_unsupported():
    """Why no card here can run DXVK; None when one can, and when that cannot be told."""
    try:
        reasons = [lacking(*card) for card in cards()]
    except (OSError, AttributeError, UnicodeError):
        return None
    return reasons[0] if reasons and all(reasons) else None
