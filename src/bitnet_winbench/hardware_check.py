"""Windows hardware capability detection for BitNet-WinBench."""

from __future__ import annotations

import ctypes
import os
import platform
from dataclasses import dataclass

import psutil

try:
    import winreg
except ImportError:  # pragma: no cover - non-Windows platforms
    winreg = None  # type: ignore[assignment]

# Windows IsProcessorFeaturePresent feature IDs (winnt.h)
PF_AVX2_INSTRUCTIONS_AVAILABLE = 40
PF_AVX512F_INSTRUCTIONS_AVAILABLE = 41


class _MemoryStatusEx(ctypes.Structure):
    """Win32 MEMORYSTATUSEX structure for GlobalMemoryStatusEx."""

    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


@dataclass(frozen=True)
class HardwareInfo:
    """Snapshot of Windows host CPU and memory capabilities."""

    cpu_name: str
    logical_cores: int
    total_ram_gb: float
    avx2_supported: bool
    avx512_supported: bool
    physical_cores: int = 1


def _get_cpu_name() -> str:
    """Return the CPU marketing name from the Windows Registry."""
    if winreg is not None:
        key_path = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
                name, _ = winreg.QueryValueEx(key, "ProcessorNameString")
                if isinstance(name, str) and name.strip():
                    return name.strip()
        except OSError:
            pass
    return platform.processor() or "Unknown CPU"


def _get_total_ram_gb() -> float:
    """Return total physical RAM in gigabytes via Win32 GlobalMemoryStatusEx."""
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        raise RuntimeError("Windows kernel32 API is required to query RAM.")
    status = _MemoryStatusEx()
    status.dwLength = ctypes.sizeof(_MemoryStatusEx)
    if not windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise ctypes.WinError()  # type: ignore[attr-defined]
    return round(status.ullTotalPhys / (1024**3), 2)


def _has_processor_feature(feature_id: int) -> bool:
    """Check a Windows processor feature flag via IsProcessorFeaturePresent."""
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        raise RuntimeError("Windows kernel32 API is required to check CPU flags.")
    return bool(windll.kernel32.IsProcessorFeaturePresent(feature_id))


def detect_hardware() -> HardwareInfo:
    """Detect Windows CPU model, physical/logical cores, RAM, and AVX flags."""
    logical = os.cpu_count() or 1
    physical = psutil.cpu_count(logical=False) or logical
    return HardwareInfo(
        cpu_name=_get_cpu_name(),
        logical_cores=logical,
        total_ram_gb=_get_total_ram_gb(),
        avx2_supported=_has_processor_feature(PF_AVX2_INSTRUCTIONS_AVAILABLE),
        avx512_supported=_has_processor_feature(PF_AVX512F_INSTRUCTIONS_AVAILABLE),
        physical_cores=physical,
    )
