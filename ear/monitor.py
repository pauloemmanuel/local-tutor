"""How this Mac is doing: numbers for the status bar, and which apps use the memory."""

import ctypes
import os
import re
import subprocess
import time

import psutil

GB = 1024 ** 3
_apps = (0.0, [])
_disk = None
_usable = (0.0, 0.0)
SYSTEM = {"Local Tutor", "WindowServer", "kernel_task", "launchd", "mds", "mds_stores", "mediaanalysisd", "Finder", "Dock"}
psutil.cpu_percent()


def _without_swap(text):
    """GB in the text of `vm_stat` that a new model can take without swap: free, purgeable and file-backed pages.

    psutil also counts the inactive pages, but most of them are memory of other apps: macOS has to compress it or write it
    to the SSD first. Speculative pages are part of the file-backed ones, and `vm_stat` already leaves them out of "free".
    """
    page = int(re.search(r"page size of (\d+) bytes", text)[1])
    return sum(int(re.search(rf"^{name}:\s+(\d+)", text, re.M)[1]) for name in ("Pages free", "Pages purgeable", "File-backed pages")) * page / GB


def available():
    """GB that can be used without swap. Kept for a tenth of a second: loops ask for it."""
    global _usable
    if time.monotonic() - _usable[0] > 0.1:
        try:
            free = _without_swap(subprocess.run(["/usr/bin/vm_stat"], capture_output=True, text=True, timeout=2).stdout)
        except (OSError, subprocess.SubprocessError, TypeError):  # TypeError: a line is missing
            free = psutil.virtual_memory().available / GB
        _usable = (time.monotonic(), free)
    return _usable[1]


def footprint():
    """GB that macOS counts for this process, with the memory of the GPU. It takes microseconds."""
    try:
        usage = (ctypes.c_uint64 * 64)()  # rusage_info_v2: a uuid of two words, then seven other numbers
        if ctypes.CDLL("/usr/lib/libproc.dylib").proc_pid_rusage(os.getpid(), 2, ctypes.byref(usage)) == 0:
            return usage[9] / GB
    except (OSError, AttributeError):
        pass
    return psutil.Process().memory_info().rss / GB


def swap():
    return psutil.swap_memory().used / GB


def _pressure():
    """macOS's own verdict: 1 normal, 2 warning, 4 critical."""
    run = subprocess.run(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"], capture_output=True, text=True)
    return {"2": "warning", "4": "critical"}.get(run.stdout.strip(), "normal")


def snapshot():
    global _disk
    memory, swap, disk = psutil.virtual_memory(), psutil.swap_memory(), psutil.disk_usage("/System/Volumes/Data")
    total, free = memory.total / GB, available()
    now, written = time.monotonic(), psutil.disk_io_counters().write_bytes
    rate = (written - _disk[1]) / max(now - _disk[0], 0.1) if _disk else 0
    _disk = (now, written)
    return {
        "memory": {"total": total, "used": total - free, "available": free, "percent": (total - free) / total * 100, "pressure": _pressure()},
        "swap": {"used": swap.used / GB},
        "cpu": psutil.cpu_percent(),
        "disk": {"free": disk.free / GB, "writing": max(rate, 0) / 1024 ** 2},
    }


def _megabytes(text):
    match = re.match(r"([\d.]+)([BKMG])", text)
    return float(match[1]) * {"B": 1 / 1024 ** 2, "K": 1 / 1024, "M": 1, "G": 1024}[match[2]] if match else 0


def _app_name(pid):
    if pid == os.getpid():
        return "Local Tutor"
    try:
        process = psutil.Process(pid)
        path = process.exe()
        if "Virtualization.VirtualMachine" in path:
            return "Virtual machine (Docker or similar)"
        bundle = re.search(r"/([^/]+)\.app/", path)
        if bundle:
            return bundle[1]
        # Many programs run inside node or python: "node" does not say what to close.
        inside = re.match(r"node|python", process.name(), re.I) and next((name for name in re.findall(
            r"/([\w.@-]+)(?=\s|$)", " ".join(process.cmdline()).replace("Application Support", "")) if not re.match(r"(node|python[\d.]*)$", name, re.I)), None)
        return f"{inside} ({process.name()})" if inside else process.name()
    except (psutil.Error, OSError):
        return None


def biggest():
    """The app of the user that uses the most memory, or None. The parts of macOS cannot be closed."""
    return next((a for a in apps(30) if a["name"] not in SYSTEM), None)


def apps(seconds=5):
    """The eight biggest memory users, helpers counted with their app. Cached: `top` takes a moment."""
    global _apps
    if time.monotonic() - _apps[0] < seconds:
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
