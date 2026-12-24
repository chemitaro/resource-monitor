import json
import os
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

import reservations as r

BUDGETS = dict(
    cores=dict(used=4.0, total=6),
    mem=dict(used=5.0, total=8.0),
    docker_mem=dict(used=0.0, total=7.0),
)


def job(field, **o):
    return {
        "pid": 1, "name": None, "class": "gate", "cores": 4, "requested_cores": 4, "arrival": 1, "mem": 5.0,
        "docker_mem": 0, "shared": False, "repository": "sample-app", "worktree": "fix-login", field: 60.5, **o,
    }


class FakeCommand(unittest.TestCase):
    """A fake mac-reserve first in PATH. The real command and its state are never used."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        patch = mock.patch.dict(os.environ, PATH=f"{self.root}:/usr/bin:/bin", DOCKERLOCK_STATE_DIR=str(self.root / "state"))
        patch.start()
        self.addCleanup(patch.stop)
        quiet = mock.patch("sys.stderr")
        quiet.start()
        self.addCleanup(quiet.stop)
        r._cache = (None, None)

    def command(self, script):
        path = self.root / "mac-reserve"
        path.write_text("#!/bin/sh\n" + script)
        path.chmod(0o755)
        r._cache = (None, None)

    def status(self, holders=(), queue=(), **o):
        data = dict(name="docker", busy=False, holder=None, holders=list(holders), queue=list(queue), budgets=BUDGETS)
        data.update(o)
        (self.root / "status.json").write_text(json.dumps(data))
        self.command(f'[ "$*" = "status --json" ] || exit 9\necho x >> "{self.root}/calls"\ncat "{self.root}/status.json"\n')
        return r.read()

    def test_nothing_running(self):
        d = self.status()
        self.assertEqual((d["running"], d["waiting"]), ([], []))
        self.assertEqual(d["budgets"]["docker_mem"], dict(used=0, total=7))

    def test_two_running_three_waiting_in_queue_order(self):
        d = self.status(
            [job("held_seconds"), job("held_seconds", docker_mem=3)],
            [job("wait_seconds", worktree=f"task-{i}") for i in range(3)],
        )
        self.assertEqual([x["docker"] for x in d["running"]], [False, True])
        self.assertEqual([x["worktree"] for x in d["waiting"]], ["task-0", "task-1", "task-2"])
        self.assertEqual(d["waiting"][0], dict(repository="sample-app", worktree="task-0", kind="gate", cores=4, mem=5.0, docker=False, seconds=60.5, command=None, short=None))

    def test_more_than_five_rows_are_all_returned(self):
        self.assertEqual(len(self.status([], [job("wait_seconds") for _ in range(9)])["waiting"]), 9)

    def test_old_calls_and_missing_fields_are_unknown(self):
        old = {"pid": 2, "name": "docker", "class": "full", "cores": 2, "arrival": 1, "held_seconds": 3}
        bare = {"name": "other", "class": "full", "cores": 2, "pid": None, "held_seconds": None}  # lock without a ticket
        omitted = job("wait_seconds", requested_cores=None, cores=2, mem=None)
        d = self.status([old, bare, {}, "bad"], [omitted])
        a, b, c = d["running"]
        self.assertEqual((a["repository"], a["cores"], a["mem"], a["docker"]), (None, 2, None, True))
        self.assertEqual([b[k] for k in ("cores", "mem", "docker", "seconds")], [None] * 4)
        self.assertEqual(set(c.values()), {None})
        self.assertEqual([d["waiting"][0][k] for k in ("cores", "mem")], [None, None])

    def test_command_path_and_pid_are_not_passed_on(self):
        holder = dict(pid=77123, cwd="/private/place", command="secret-command")
        d = self.status([job("held_seconds", folder="/private/place", repository="/private/place")], holder=holder)
        for text in ("private", "secret-command", "77123", "pid"):
            self.assertNotIn(text, json.dumps(d))

    def test_masked_command_of_each_job(self):
        text = "env A_TOKEN=*** /opt/tools/.venv/bin/python -m pytest '/作業/日本語 名'"
        d = self.status([job("held_seconds", command=text)], [job("wait_seconds"), job("wait_seconds", command=7)])
        self.assertEqual((d["running"][0]["command"], d["running"][0]["short"]), (text, "python -m pytest '/作業/日本語 名'"))
        self.assertEqual([(x["command"], x["short"]) for x in d["waiting"]], [(None, None)] * 2)
        self.assertEqual(r.ended({"command": text})["command"], text)
        self.assertIsNone(r.ended({})["command"])
        self.assertEqual(len(r.command("x" * 5000)["command"]), 1000)

    def test_short_form_starts_with_the_program(self):
        for text, want in (
            ("make test SCOPE=***", "make test SCOPE=***"),
            ("/usr/bin/env -i -u X A=*** 'B=*** c' --chdir /x uv run pytest", "uv run pytest"),
            ("A=*** B=*** ./run.sh /long/argument", "./run.sh /long/argument"),
            ("'/作業 場/bin/python3' x.py", "python3 x.py"),
            ("sh -c 'cd x\n  make'", "sh -c 'cd x make'"),
            ("env A=***", "env A=***"),
            ("env", "env"),
            ("/", "/"),
            ("env A=*** sh -c 'cut in the mid…", "sh -c 'cut in the mid…"),
        ):
            self.assertEqual(r.short(text), want)

    def test_failures(self):
        self.assertIsNone(r.read())  # not installed
        for script in ("exit 70\n", "echo not-json\n", "echo []\n", "echo '{}'\n"):
            self.command(script)
            self.assertIsNone(r.read(), script)

    def test_timeout(self):
        self.command("exec sleep 20\n")
        start = time.monotonic()
        with mock.patch.object(r, "TIMEOUT", 0.2):
            self.assertIsNone(r.read())
        self.assertLess(time.monotonic() - start, 5)

    def test_open_pages_share_one_reading(self):
        self.status()
        threads = [threading.Thread(target=r.read) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len((self.root / "calls").read_text().split()), 1)
        with mock.patch.object(r, "TTL", 0):
            r.read()
        self.assertEqual(len((self.root / "calls").read_text().split()), 2)

    def test_does_not_wait_for_the_collectors(self):
        import jobcpu

        with jobcpu._lock:
            self.assertIsNotNone(self.status())

    def test_finished_skips_not_started_before_counting(self):
        state = self.root / "state"
        state.mkdir()
        rows = [
            {"repository": "older"},
            {"repository": "legacy", "exit_code": 0},
            {"repository": "failed", "outcome": "finished", "exit_code": 1},
            {"repository": "timeout", "outcome": "not_started", "exit_code": 75},
        ]
        (state / "runs.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
        self.assertEqual([job["repository"] for job in r.finished(limit=2)], ["failed", "legacy"])

    def test_finished(self):
        self.assertIsNone(r.finished())
        state = self.root / "state"
        state.mkdir()
        self.assertEqual(r.finished(), [])
        new = {"class": "full", "cores": 2, "wait_seconds": 1, "run_seconds": 10, "cpu_seconds": 26, "exit_code": 1,
               "repository": "fix-login", "reserved_mem_gb": 3, "peak_mem_gb": 3.4, "memory_reason": None, "reserved_cores": 2}
        old = {"class": "full", "cores": 2, "wait_seconds": 0, "run_seconds": 0.01, "cpu_seconds": 1, "exit_code": 0, "repository": "old"}
        padding = [dict(old, pad="x" * 30000)] * 12  # longer than the part that is read
        rows = [*padding, dict(new, repository="last-but-one"), old, new]
        (state / "runs.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows) + '{"half')
        d = r.finished()
        self.assertEqual([x["repository"] for x in d[:4]], ["fix-login", "old", "last-but-one", "old"])
        self.assertLessEqual(len(d), 10)
        self.assertEqual((d[0]["cpu"], d[0]["peak"], d[0]["ok"], d[0]["over"]), (2.6, 3.4, False, ["cpu", "mem"]))
        self.assertEqual((d[1]["mem"], d[1]["peak"], d[1]["over"]), (None, None, []))
        (state / "runs.jsonl").write_text("".join(json.dumps(new) + "\n" for _ in range(15)))
        self.assertEqual(len(r.finished()), 10)

    def test_http_routes(self):
        import monitor
        import socket

        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        with mock.patch.dict(os.environ, MONITOR_PORT=str(port)):
            threading.Thread(target=monitor.serve, args=("127.0.0.1",), daemon=True).start()
            time.sleep(0.3)
        base = f"http://127.0.0.1:{port}"
        for path in ("/reservations", "/reservations/finished"):
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(base + path, timeout=5)
            self.assertEqual(e.exception.code, 503)
            e.exception.close()
        with urllib.request.urlopen(base + "/live", timeout=5) as reply:  # the rest still answers
            self.assertEqual(reply.status, 200)
        self.status([job("held_seconds")])
        with urllib.request.urlopen(base + "/reservations", timeout=5) as reply:
            self.assertEqual(len(json.load(reply)["running"]), 1)
