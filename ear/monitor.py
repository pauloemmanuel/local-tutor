"""How this Mac is doing: numbers for the status bar, and which apps use the memory."""

import re
import subprocess
import time

import psutil

GB = 1024 ** 3
_apps = (0.0, [])
_disk = None
psutil.cpu_percent()


def available():
    return psutil.virtual_memory().available / GB


def _pressure():
    """macOS's own verdict: 1 normal, 2 warning, 4 critical."""
    run = subprocess.run(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"], capture_output=True, text=True)
    return {"2": "warning", "4": "critical"}.get(run.stdout.strip(), "normal")


def snapshot():
    global _disk
    memory, swap, disk = psutil.virtual_memory(), psutil.swap_memory(), psutil.disk_usage("/System/Volumes/Data")
    now, written = time.monotonic(), psutil.disk_io_counters().write_bytes
    rate = (written - _disk[1]) / max(now - _disk[0], 0.1) if _disk else 0
    _disk = (now, written)
    return {
        "memory": {"total": memory.total / GB, "used": (memory.total - memory.available) / GB,
                   "available": memory.available / GB, "percent": memory.percent, "pressure": _pressure()},
        "swap": {"used": swap.used / GB},
        "cpu": psutil.cpu_percent(),
        "disk": {"free": disk.free / GB, "writing": max(rate, 0) / 1024 ** 2},
    }


def _megabytes(text):
    match = re.match(r"([\d.]+)([BKMG])", text)
    return float(match[1]) * {"B": 1 / 1024 ** 2, "K": 1 / 1024, "M": 1, "G": 1024}[match[2]] if match else 0


def _app_name(pid):
    import os

    if pid == os.getpid():
        return "Local Tutor"
    try:
        process = psutil.Process(pid)
        path = process.exe()
        if "Virtualization.VirtualMachine" in path:
            return "Virtual machine (Docker or similar)"
        bundle = re.search(r"/([^/]+)\.app/", path)
        return bundle[1] if bundle else process.name()
    except (psutil.Error, OSError):
        return None


def apps():
    """The eight biggest memory users, helpers counted with their app. Cached: `top` takes a moment."""
    global _apps
    if time.monotonic() - _apps[0] < 5:
        return _apps[1]
    run = subprocess.run(["top", "-l", "1", "-o", "mem", "-n", "80", "-stats", "pid,mem"], capture_output=True, text=True)
    total = {}
    for line in run.stdout.splitlines():
        match = re.match(r"^(\d+)\*?\s+(\S+)", line.strip())
        name = _app_name(int(match[1])) if match else None
        if name:
            total[name] = total.get(name, 0) + _megabytes(match[2])
    biggest = sorted(total.items(), key=lambda item: -item[1])[:8]
    _apps = (time.monotonic(), [{"name": n, "gb": round(m / 1024, 2)} for n, m in biggest])
    return _apps[1]
