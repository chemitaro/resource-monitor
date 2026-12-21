"""Optional Darwin measurements. Never elevate or change hardware settings."""

import ctypes as c
import jobcpu
import re
import subprocess
import sys

lib = c.CDLL(None)


def pressure():
    value = c.c_int()
    size = c.c_size_t(c.sizeof(value))
    if sys.platform == "darwin" and not lib.sysctlbyname(
        b"kern.memorystatus_vm_pressure_level", c.byref(value), c.byref(size), None, 0
    ):
        return int(value.value > 1)


def slow():
    values = dict(gpu=None, cpu_temp=None, temp=None, watts=None)
    if sys.platform != "darwin":
        return values
    from pathlib import Path
    import math

    path = Path(__file__).with_name("smc.dylib")
    if path.exists():
        temp, power = c.c_float(float("nan")), c.c_float(float("nan"))
        dylib = c.CDLL(str(path))
        if hasattr(dylib, "sensors_v2"):
            mean = c.c_float(float("nan"))
            dylib.sensors_v2(c.byref(temp), c.byref(power), c.byref(mean))
            if math.isfinite(mean.value):
                values["cpu_temp"] = round(mean.value, 1)
        else:
            dylib.sensors(c.byref(temp), c.byref(power))
        gpu = dylib.gpu_usage() if hasattr(dylib, "gpu_usage") else -1
        if gpu >= 0:
            values["gpu"] = gpu
        if math.isfinite(temp.value):
            values["temp"] = round(temp.value, 1)
        if math.isfinite(power.value) and power.value >= 0:
            values["watts"] = round(power.value, 1)
    if values["gpu"] is None:
        raw = jobcpu.check_output(
            ["/usr/sbin/ioreg", "-r", "-c", "AGXAccelerator", "-d", "1"], timeout=3
        )
        match = re.search(rb'"Device Utilization %"=(\d+)', raw)
        if match:
            values["gpu"] = int(match[1])
    return values
