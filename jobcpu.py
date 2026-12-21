"""CPU time for collector threads and their short-lived commands."""

import resource
import subprocess
import threading
import time
from collections import deque

pending = deque()
_local = threading.local()
_lock = threading.Lock()


def children():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


def check_output(*args, **kwargs):
    # RUSAGE_CHILDREN is process-wide. Serialize collector commands only.
    with _lock:
        start = children()
        try:
            return subprocess.check_output(*args, **kwargs)
        finally:
            _local.child = getattr(_local, "child", 0) + children() - start


def measure(key, fn, *args):
    start = time.thread_time()
    _local.child = 0
    try:
        return fn(*args)
    finally:
        pending.append(
            (int(time.time()), key, time.thread_time() - start, _local.child)
        )
