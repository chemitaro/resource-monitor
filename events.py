"""Read-only counters. Never retain prompts, arguments, answers or request IDs."""

from collections import Counter, defaultdict
from datetime import datetime
import hashlib, json, re

DAY = 86400


def stamp(value):
    return datetime.fromisoformat(value).timestamp()


def queue_stats(rows, now, capacity, limits=()):
    stages = defaultdict(dict)
    intervals = []
    samples = defaultdict(list)
    boundary = now - DAY
    partial = False
    for t, event, key in sorted(rows, key=lambda row: row[0]):
        if t > now:
            continue
        stage = stages[key]
        if event == "acquired" and "released" in stage:
            stage.clear()
        if event in stage:
            continue
        stage[event] = t
        if t >= boundary:
            for start, end, metric in (
                ("browser_wait", "acquired", "wait"),
                ("acquired", "browser_done", "work"),
                ("browser_done", "released", "release"),
            ):
                if event == end and start in stage:
                    samples[metric].append(t - stage[start])
        if event == "released" and t > boundary:
            if "acquired" in stage:
                intervals.append([max(boundary, stage["acquired"]), t])
            else:
                partial = True
    busy = 0
    for stage in stages.values():
        if "acquired" in stage and "released" not in stage:
            busy += 1
            # Keep the interval open for the chart between collector ticks.
            intervals.append([max(boundary, stage["acquired"]), None])
    changes = Counter()
    for a, b in intervals:
        changes[a] += 1
        changes[now if b is None else b] -= 1
    changes_at = {max(boundary, t): v for t, v in sorted(limits) if t <= now}
    for t in changes_at:
        changes[t] += 0
    limit = capacity
    count = peak = 0
    full = 0
    last = boundary
    for t, delta in sorted(changes.items()):
        if limit and count >= limit:
            full += t - last
        limit = changes_at.get(t, limit)
        last = t
        count += delta
        peak = max(peak, count)
    return dict(
        intervals=intervals,
        peak=max(busy, peak),
        busy=busy,
        limit_seconds=round(full, 3) if capacity else None,
        partial=partial,
        **{
            k: round(sum(samples[k]) / len(samples[k]), 3) if samples[k] else None
            for k in ("wait", "work", "release")
        },
    )


_files = {}


def cached(path, parse):
    stat = path.stat()
    version = (stat.st_ino, stat.st_mtime_ns, stat.st_size)
    if path not in _files or _files[path][0] != version:
        _files[path] = (version, parse(path.read_bytes()))
    return _files[path][1]


def metadata(raw):
    meta = json.loads(raw)
    return dict(
        submission={"armed_at": (meta.get("submission") or {}).get("armed_at")},
        runs=[
            {k: r.get(k) for k in ("mode", "started_at", "error_code", "run")}
            for r in meta["runs"]
        ],
    )


def envelopes(raw):
    for line in raw.splitlines(keepends=True):
        if not line.endswith(b"\n"):
            continue
        row = json.loads(line)
        safe = {k: row.get(k) for k in ("local", "id", "original", "reply_to")}
        safe["lines"] = [
            "｜".join(x.split("｜")[:2]) + "｜"
            if x.startswith(("Orca｜", "Dot｜"))
            else ""
            for x in (row.get("lines") or [])[:2]
        ]
        yield safe


def run_stats(root, now):
    counts = dict(requests=0, sent=0, not_sent=0, unknown=0, attempts=0, human=0)
    failures = Counter()
    partial = False
    if not (root / "requests").is_dir():
        return dict.fromkeys((*counts, "failures")) | {"partial": True}
    for f in (root / "requests").glob("*/meta.json"):
        try:
            if f.stat().st_mtime < now - 7 * DAY:
                continue
            meta = cached(f, metadata)
            runs = [
                r
                for r in meta["runs"]
                if r["mode"] == "run" and now - 7 * DAY <= stamp(r["started_at"]) <= now
            ]
            if not runs:
                continue
            counts["requests"] += 1
            armed = (meta.get("submission") or {}).get("armed_at")
            if armed and now - 7 * DAY <= stamp(armed) <= now:
                counts["attempts"] += 1
            for run in runs:
                code = run.get("error_code")
                if code and re.fullmatch("[A-Z_0-9]{1,80}", code):
                    failures[code] += 1
                    counts["human"] += int(code == "HUMAN_VERIFICATION_REQUIRED")
                verdict = "unknown"
                if re.fullmatch("[a-zA-Z0-9_-]+", run["run"]):
                    result = f.parent / "runs" / run["run"] / "result.json"
                    if result.is_file():
                        verdict = cached(
                            result, lambda raw: json.loads(raw).get("sent")
                        )
                counts[verdict if verdict in ("sent", "not_sent") else "unknown"] += 1
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            partial = True
    return dict(counts, failures=dict(failures), partial=partial)


def gemini(root, now, capacity):
    def parse(raw, limit=False):
        rows = []
        partial = False
        for line in raw.splitlines():
            try:
                row = json.loads(line)
                if limit:
                    slots = (row.get("to") or {}).get("slots")
                    if isinstance(slots, int) and slots > 0:
                        rows.append((stamp(row["at"]), slots))
                else:
                    rows.append((stamp(row["time"]), row["event"], row["id"]))
            except (ValueError, KeyError, TypeError, AttributeError):
                partial = True
        return rows, partial

    rows, partial = cached(root / "review-queue.jsonl", parse)
    if not rows:
        return None
    history = root / "limits-history.jsonl"
    limits = []
    if history.exists():
        limits, bad = cached(history, lambda raw: parse(raw, True))
        partial |= bad
    if len(_files) > 4096:
        _files.clear()
    stats = queue_stats(rows, now, capacity, limits)
    runs = run_stats(root, now)
    return stats | runs | dict(partial=partial or stats["partial"] or runs["partial"])


def traffic(db, messages, now):
    # Seed existing envelopes without assigning them fabricated send times.
    with db:
        db.execute(
            "create table if not exists dot_seen(id blob primary key,t integer,d integer)"
        )
        db.execute("create table if not exists dot_ticks(t integer primary key)")
        last = db.execute("select max(t) from dot_ticks").fetchone()[0]
        seen = last is not None and 0 <= now - last <= 120
        known = {r[0] for r in db.execute("select id from dot_seen")}
        db.executemany(
            "insert or ignore into dot_seen values(?,?,?)",
            (
                (k, now if seen else None, d)
                for k, d in messages.items()
                if k not in known
            ),
        )
        db.execute("insert or ignore into dot_ticks values(?)", (now,))
        db.execute("delete from dot_ticks where t<?", (now - 7 * DAY,))
    coverage = []
    for (t,) in db.execute("select t from dot_ticks order by t"):
        if not coverage or t - coverage[-1][1] > 120:
            coverage.append([t, t])
        else:
            coverage[-1][1] = t
    counts = db.execute(
        "select t,sum(d=1),sum(d=-1) from dot_seen where t>? group by t order by t",
        (now - 7 * DAY,),
    )
    return dict(at=now, coverage=coverage, events=[list(r) for r in counts])


def relay_stats(rows, projects, db=None, now=None):
    messages = {}
    cancelled = set()
    requests = {}
    done = set()
    partial = False
    for row in rows:
        lines = row.get("lines") or []
        key = row.get("original")
        if not lines:
            continue
        if row.get("local") and lines[0].startswith("Orca｜取消｜"):
            cancelled.add(key)
            continue
        outgoing = row.get("local") and lines[0].startswith(
            ("Orca｜依頼｜", "Orca｜補足｜", "Orca｜回答｜")
        )
        incoming = row.get("local") is False and any(
            line.startswith(("Dot｜進み具合｜", "Dot｜質問｜", "Dot｜最終｜"))
            for line in lines[:2]
        )
        if row.get("id") and (incoming or outgoing):
            messages[hashlib.sha256(row["id"].encode()).digest()] = (
                1 if outgoing else -1
            )
        if not key:
            partial = True
            continue
        if row.get("local") and lines[0].startswith("Orca｜依頼｜"):
            handle = (row.get("reply_to") or "").removeprefix("orca_session_id:")
            requests.setdefault(key, projects.get(handle, "unknown"))
        elif (
            row.get("local") is False
            and key in requests
            and any(line.startswith("Dot｜最終｜") for line in lines[:2])
        ):
            done.add(key)
    for key in cancelled:
        requests.pop(key, None)
        done.discard(key)
    products = Counter(requests.values())
    completed = Counter(requests[key] for key in done)
    return dict(
        requests=len(requests),
        completed=len(done),
        open=len(requests) - len(done),
        week=False,
        traffic=traffic(db, messages, now) if db is not None else None,
        products=[
            dict(project=p, requests=n, completed=completed[p])
            for p, n in products.most_common()
        ],
        partial=partial,
    )
