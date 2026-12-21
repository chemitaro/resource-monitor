"""Read-only counters. Never retain prompts, arguments, answers or request IDs."""

from collections import Counter, defaultdict
from datetime import datetime
import json, re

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
            meta = json.loads(f.read_bytes())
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
                        verdict = json.loads(result.read_bytes()).get("sent")
                counts[verdict if verdict in ("sent", "not_sent") else "unknown"] += 1
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            partial = True
    return dict(counts, failures=dict(failures), partial=partial)


def gemini(root, now, capacity):
    rows = []
    partial = False
    with (root / "review-queue.jsonl").open() as stream:
        for line in stream:
            try:
                row = json.loads(line)
                rows.append((stamp(row["time"]), row["event"], row["id"]))
            except (ValueError, KeyError, TypeError):
                partial = True
    if not rows:
        return None
    limits = []
    history = root / "limits-history.jsonl"
    if history.exists():
        with history.open() as stream:
            for line in stream:
                try:
                    record = json.loads(line)
                    slots = (record.get("to") or {}).get("slots")
                    if isinstance(slots, int) and slots > 0:
                        limits.append((stamp(record["at"]), slots))
                except (ValueError, TypeError, AttributeError, KeyError):
                    partial = True
    stats = queue_stats(rows, now, capacity, limits)
    runs = run_stats(root, now)
    return stats | runs | dict(partial=partial or stats["partial"] or runs["partial"])


def relay_stats(rows, projects):
    requests = {}
    done = set()
    partial = False
    for row in rows:
        lines = row.get("lines") or []
        key = row.get("original")
        if not lines:
            continue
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
    products = Counter(requests.values())
    completed = Counter(requests[key] for key in done)
    return dict(
        requests=len(requests),
        completed=len(done),
        open=len(requests) - len(done),
        week=False,
        products=[
            dict(project=p, requests=n, completed=completed[p])
            for p, n in products.most_common()
        ],
        partial=partial,
    )
