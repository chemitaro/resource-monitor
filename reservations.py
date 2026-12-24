"""Current mac-reserve reservations. Read only, and only while a page asks."""

import json
import math
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

TTL = 4  # The page asks every 5 seconds; several open pages share one reading.
TIMEOUT = 3
KINDS = ("owner", "gate", "full", "night")
BUDGETS = ("cores", "mem", "docker_mem")
TAIL = 262144  # Ten lines of runs.jsonl with the longest commands fit in it.
WORD = re.compile(r"""(?:'[^']*'|"[^"]*"|[^\s'"])+""")
_lock = threading.Lock()
_cache = (None, None)


def number(value):
    ok = isinstance(value, (int, float)) and not isinstance(value, bool)
    return value if ok and math.isfinite(value) and value >= 0 else None


def name(value):
    # A folder name only. Never a path, even if the source changes.
    return value[:80] if isinstance(value, str) and value and "/" not in value else None


def command(value):
    """The command that mac-reserve has already masked, and a short form for one line."""
    if not isinstance(value, str) or not value.strip():
        return dict(command=None, short=None)
    value = value[:1000]
    return dict(command=value, short=short(value))


def short(text):
    """Start with the program: drop a leading env and its variables, and the folder of the program."""
    words = list(WORD.finditer(text))
    i, env = 0, False
    while i < len(words):
        word = words[i][0]
        if re.match(r"[A-Za-z_]\w*=", word.lstrip("'\"")):
            i += 1
        elif not env and word.rsplit("/", 1)[-1] == "env":
            env, i = True, i + 1
        elif env and word in ("-u", "--unset", "-C", "--chdir"):
            i += 2
        elif env and word.startswith("-"):
            i += 1
        else:
            break
    if i >= len(words):
        return " ".join(text.split())
    program, rest = words[i][0], text[words[i].end():]
    if program.lstrip("'\"").startswith("/"):
        program = program.strip("'\"").rsplit("/", 1)[-1] or program
    return " ".join((program + rest).split())


def listed(value):
    return [x for x in value if isinstance(x, dict)] if isinstance(value, list) else []


def kind(value):
    return value if value in KINDS else None


def label(job):
    return dict(repository=name(job.get("repository")), worktree=name(job.get("worktree")))


def row(job, seconds):
    # An old call has no memory fields: unknown, not zero. Its Docker lock is known by name.
    docker = number(job.get("docker_mem"))
    if docker is None and job.get("name") != "docker":
        uses = None
    else:
        uses = bool(docker) or job.get("name") == "docker"
    # "cores" is what the tool counts, two when omitted. A holder without a ticket is a guess.
    asked = job.get("requested_cores", job.get("cores") if "arrival" in job else None)
    return dict(
        label(job),
        **command(job.get("command")),
        kind=kind(job.get("class")),
        cores=number(asked),
        mem=number(job.get("mem")),
        docker=uses,
        seconds=number(job.get(seconds)),
    )


def shape(data, at):
    """Keep numbers, folder names and the masked command of each job. PID, folder and lock holder stay out."""
    if not isinstance(data, dict) or not isinstance(data.get("budgets"), dict):
        raise ValueError("unexpected status")
    if not all(isinstance(data.get(k), list) for k in ("holders", "queue")):
        raise ValueError("unexpected status")
    budgets = {}
    for key in BUDGETS:
        value = data["budgets"].get(key)
        value = value if isinstance(value, dict) else {}
        budgets[key] = {k: number(value.get(k)) for k in ("used", "total")}
    return dict(
        at=at,
        budgets=budgets,
        running=[row(j, "held_seconds") for j in listed(data["holders"])],
        waiting=[row(j, "wait_seconds") for j in listed(data["queue"])],
    )


def read():
    """The last reading while it is fresh, else a new one. None when the command cannot be read."""
    global _cache
    # Not jobcpu.check_output: its lock is shared with the collectors and could wait for them.
    with _lock:
        at, body = _cache
        if at is None or time.monotonic() - at >= TTL:
            try:
                raw = subprocess.check_output(
                    ["mac-reserve", "status", "--json"],
                    timeout=TIMEOUT,
                    stderr=subprocess.DEVNULL,
                    stdin=subprocess.DEVNULL,
                )
                body = shape(json.loads(raw), int(time.time()))
            except (OSError, ValueError, subprocess.SubprocessError) as e:
                print("reservations", type(e).__name__, file=sys.stderr, flush=True)
                body = None
            _cache = (time.monotonic(), body)
        return body


def finished(limit=10):
    """The newest finished jobs, from the end of runs.jsonl. None when it cannot be read."""
    root = Path(os.getenv("DOCKERLOCK_STATE_DIR") or Path.home() / ".local/state/dockerlock")
    try:
        with (root / "runs.jsonl").open("rb") as file:
            size = file.seek(0, 2)
            start = max(0, size - TAIL)
            file.seek(start)
            lines = file.read().split(b"\n")
    except FileNotFoundError:
        return [] if root.is_dir() else None
    except OSError:
        return None
    if start:
        lines = lines[1:]
    rows = []
    for line in reversed(lines):
        try:
            job = json.loads(line)
        except ValueError:
            continue
        if isinstance(job, dict) and job.get("outcome") != "not_started":
            rows.append(ended(job))
        if len(rows) == limit:
            break
    return rows


def ended(job):
    run, used = number(job.get("run_seconds")), number(job.get("cpu_seconds"))
    cores = number(job.get("reserved_cores", job.get("cores")))
    mem, peak = number(job.get("reserved_mem_gb")), number(job.get("peak_mem_gb"))
    cpu = used / run if run and used is not None else None
    # Too short to measure: a few milliseconds of CPU give a meaningless average.
    over = []
    if cpu is not None and cores and run >= 5 and cpu > cores:
        over.append("cpu")
    if mem and peak is not None and peak > mem:
        over.append("mem")
    code = job.get("exit_code")
    return dict(
        label(job),
        **command(job.get("command")),
        kind=kind(job.get("class")),
        cores=cores,
        cpu=round(cpu, 2) if cpu is not None else None,
        mem=mem,
        peak=round(peak, 2) if peak is not None else None,
        wait=number(job.get("wait_seconds")),
        run=run,
        ok=code == 0 if isinstance(code, int) else None,
        over=over,
    )
