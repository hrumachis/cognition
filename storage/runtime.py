"""Process runtime: CPU affinity. Not part of scientific identity."""

from __future__ import annotations

import ctypes
import os
from ctypes import wintypes


def available_cpu_count() -> int:
    return os.cpu_count() or 1


def affinity_mask(core: int) -> int:
    return 1 << core


def set_cpu_affinity(core: int | None) -> tuple[int, ...]:
    if core is None:
        return ()
    count = available_cpu_count()
    if core < 0 or core >= count:
        raise ValueError(f"cpu core {core} outside valid logical CPU range 0..{count - 1}")
    if os.name == "nt":
        return _set_windows_affinity(core)
    if hasattr(os, "sched_setaffinity"):
        return _set_linux_affinity(core)
    raise RuntimeError("CPU affinity is not supported on this platform")


def _set_windows_affinity(core: int) -> tuple[int, ...]:
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.SetProcessAffinityMask.argtypes = [wintypes.HANDLE, ctypes.c_size_t]
    kernel32.SetProcessAffinityMask.restype = wintypes.BOOL
    process = kernel32.GetCurrentProcess()
    mask = ctypes.c_size_t(affinity_mask(core))
    ok = kernel32.SetProcessAffinityMask(process, mask)
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())
    return (core,)


def _set_linux_affinity(core: int) -> tuple[int, ...]:
    os.sched_setaffinity(0, {core})
    return tuple(sorted(os.sched_getaffinity(0)))
