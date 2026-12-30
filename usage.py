"""Read only usage events. Cursors and events commit together per file."""

import math
import os, json, re, time, sqlite3, hashlib
from datetime import datetime
from pathlib import Path
from monitor import DB
import attribution
from plans import cached_label, prices, resolve

HOME = Path.home()
ORCA = HOME / "Library/Application Support/orca"
WEEK = 604800
RESET_TOLERANCE = 120  # seconds from the first reset in a window
RATES = {
    "gemini-4-neon": (3, 0.15, None, None, 15),
    "claude-haiku-5-5": (0.1, 0.01, 0.125, 0.2, 0.5),
    "gpt-6.3-astra": (8, 0.4, None, None, 40),
    "gpt-6.2-astra": (8, 0.4, None, None, 40),
    "gpt-6.2-sol": (2, 0.1, None, None, 10),
    "gpt-6-luna": (0.1, None, None, None, 0.5),
    # USD per MTok: https://platform.claude.com/docs/en/about-claude/pricing
    "claude-opus-5-6": (4, 0.2, 5, 8, 20),
    "claude-sonnet-5-6": (2, 0.1, 2.5, 4, 10),
    "claude-opus-5-5": (4, 0.2, 5, 8, 20),
    "claude-sonnet-5-5": (2, 0.1, 2.5, 4, 10),
    "claude-fable-5-2": (8, 0.2, 10, 16, 40),
}


def price(model, normal, read, short, long, out):
    if model and model.startswith("gemini-4-neon-"):
        model = "gemini-4-neon"
    rates = RATES.get(model)
    if model == "gpt-6.3-astra" and normal + read > 272000:
        rates = (16, 0.8, None, None, 60)
    if not rates:
        return None
    values = list(zip((normal, read, short, long, out), rates))
    if any(n and rate is None for n, rate in values):
        return None
    return sum(n * rate for n, rate in values if n) / 1e6


def leverage(api, monthly):
    return api / (monthly * 12 / 52) if api and monthly else None


def window(points, now, vendor=None, *, window_minutes=None):
    valid = []
    anchor = expired_reset = None
    confirmed_start = None
    for t, v, r in points:
        if not all(type(x) in (int, float) and math.isfinite(x) for x in (t, v, r)):
            valid = []
            continue
        if t > now:
            continue
        if not r or not 0 <= v <= 100 or t >= r:
            valid = []
            continue
        if valid and t <= valid[-1][0]:
            if (t, v, r) != valid[-1]:
                valid = []
            continue
        # Keep the first reset across gaps only to reject old-week reposts.
        # It cannot confirm the next week or supply a calibration boundary.
        if anchor is not None and t >= anchor:
            expired_reset = anchor
        if expired_reset is not None and t >= expired_reset and abs(r - expired_reset) <= RESET_TOLERANCE:
            valid = []
            continue
        if anchor is None or abs(r - anchor) > RESET_TOLERANCE:
            anchor = r
        if not valid:
            confirmed_start = None
        elif abs(valid[0][2] - r) > RESET_TOLERANCE or t >= valid[0][2]:
            # A weekly duration alone cannot prove when this account reset.
            previous_reset = valid[0][2]
            confirmed_start = (
                previous_reset
                if window_minutes == 10080 and previous_reset == r - WEEK and t >= previous_reset
                else None
            )
            valid = []
        valid.append((t, v, r))
    if valid and now >= valid[0][2]:
        valid = []
    reset = valid[0][2] if valid else None
    curve = [
        [t, 100 - v] for t, v, r in valid if abs(r - reset) <= RESET_TOLERANCE and t >= reset - WEEK
    ]
    speed = left = allowed = None
    reason = "waiting"
    provisional = False
    rates = []
    if curve:
        end, left = curve[-1]
        allowed = round(left * 86400 / (reset - now), 3)
        # Orca can report a return to full quota before reset metadata changes.
        # Never include consumption before that observation in the slope.
        # The boundary is a baseline for consumption, never an observed chart point.
        start = rate_start = curve[0][0]
        for (t0, before), (t, after) in zip(curve, curve[1:]):
            if before < after:
                rate_start = t
                if after == 100:
                    start = t

        def interval(hours, start):
            cutoff = end - hours * 3600
            if (start == curve[0][0] and confirmed_start is not None
                    and cutoff <= confirmed_start < start):
                return confirmed_start, 100
            base = max(start, cutoff)
            return base, next(v for t, v in reversed(curve) if t <= base)

        # Weight each interval rate by its duration. The integral telescopes
        # to the observed endpoint difference, including unchanged intervals.
        for hours in (1, 3, 6, 12, 24):
            if now - end >= hours * 3600:
                continue
            base, first = interval(hours, rate_start)
            elapsed = end - base
            # Carry between readings, but never infer a rate from a lone point.
            if elapsed > 0 and first > 0:
                rates.append(
                    dict(
                        hours=hours,
                        speed=round((first - left) * WEEK / (100 * elapsed), 3),
                        provisional=elapsed < hours * 3600,
                        seconds=elapsed,
                    )
                )
        baseline, level = interval(24, start)
        span = end - baseline
        values = [level] + [v for t, v in curve if t > baseline]
        if span < 3600 and (level == 100 or now - (reset - WEEK) < 3600):
            reason = "reset"
        elif (
            now - end < 86400
            and span >= 3600
            and level > 0
            and all(a >= b for a, b in zip(values, values[1:]))
        ):
            speed = round((level - left) * WEEK / (100 * span), 2)
            provisional = span < 21600
            reason = None
    return dict(
        carry=True,
        provisional=provisional,
        speed_reason=reason,
        reset=reset,
        remaining=left,
        speed=speed,
        allowed_pct_day=allowed,
        asof=curve[-1][0] if curve else None,
        source="orca-usage-readings",
        points=curve,
        rates=rates,
    )


def project(path):
    parts = Path(path).parts
    if "orca" in parts and "worktrees" in parts:
        i = parts.index("orca") + 1
        if i < len(parts):
            return parts[i]
    for p in (Path(path), *Path(path).parents):
        if (p / ".git").exists():
            return p.name
    return "unknown"


def stamp(s):
    return int(datetime.fromisoformat(s).timestamp())


def init(db):
    db.executescript("""
    create table if not exists cursor(id text primary key,pos integer,ctx text);
    create table if not exists events(id text primary key,t integer,vendor text,sid text,project text,role text,issue text,model text,tokens integer,cache integer,a real,normal integer,short integer,long integer,output integer);
    create index if not exists by_session on events(sid);
    create index if not exists by_time on events(t);
    create index if not exists by_contract_time on events(vendor,t);
    create table if not exists hour_cache(vendor text,h integer,rows text,primary key(vendor,h));
    create trigger if not exists hourly_insert after insert on events begin
      delete from hour_cache where vendor=new.vendor and h=new.t/3600*3600;
    end;
    create trigger if not exists hourly_update after update on events begin
      delete from hour_cache where vendor=old.vendor and h=old.t/3600*3600;
      delete from hour_cache where vendor=new.vendor and h=new.t/3600*3600;
    end;
    create trigger if not exists hourly_delete after delete on events begin
      delete from hour_cache where vendor=old.vendor and h=old.t/3600*3600;
    end;
    """)


def hourly(db, contract, cutoff):
    """Persist complete hours only. Event mutations invalidate the affected hours."""
    start = cutoff // 3600 * 3600
    end = (cutoff + WEEK) // 3600 * 3600
    db.execute("delete from hour_cache where vendor=? and h<=?", (contract, start))
    cached = dict(
        db.execute(
            "select h,rows from hour_cache where vendor=? and h<?", (contract, end)
        )
    )
    for h in range(start, end + 1, 3600):
        if h in cached:
            yield from json.loads(cached[h])
            continue
        rows = list(
            db.execute(
                """select sid,project,role,issue,?,sum(tokens),sum(cache),sum(a),count(*)-count(a)
              from events where vendor=? and t>=? and t<? group by sid,project,role,issue""",
                # Both ends are inclusive: usage logged while collecting waits for the next run.
                (h, contract, max(h, cutoff), min(h + 3600, cutoff + WEEK + 1)),
            )
        )
        if start < h < end:
            db.execute(
                "insert into hour_cache values(?,?,?)", (contract, h, json.dumps(rows))
            )
        yield from rows


def recent_usage(db, contract, now, hours, L):
    """Exact rolling window, both ends inclusive. Unpriced events keep their own row, so a and e stay null."""
    return [
        dict(
            project=repo,
            role=role,
            issue=issue,
            tokens=tokens,
            cache=cache,
            a=a,
            e=a / L if a is not None and L else None,
        )
        for repo, role, issue, tokens, cache, a in db.execute(
            """select project,role,issue,sum(tokens),sum(cache),sum(a)
            from events where vendor=? and t>=? and t<=?
            group by project,role,issue,a is null""",
            (contract, now - hours * 3600, now),
        )
    ]


def ingest(db, path, vendor, contract=None, members=None):
    members = members or {}
    contract = contract or vendor
    ident = hashlib.sha256(
        (str(path) + ":" + str(path.stat().st_ino)).encode()
    ).hexdigest()
    pos, ctx = db.execute(
        "select pos,ctx from cursor where id=?", (ident,)
    ).fetchone() or (0, "{}")
    size = path.stat().st_size
    if size < pos:
        pos, ctx = 0, "{}"
    if pos and '"classified"' not in ctx:
        c = json.loads(ctx)
        attribution.backfill(db, path, vendor, c, members)
        c["classified"] = True
        ctx = json.dumps(c)
        db.execute("update cursor set ctx=? where id=?", (ctx, ident))
    if size == pos:
        return
    c = json.loads(ctx)
    with path.open("rb") as f, db:
        f.seek(pos)
        while line := f.readline():
            if not line.endswith(b"\n"):
                break
            pos = f.tell()
            if db.in_transaction and pos // 4194304 != (pos - len(line)) // 4194304:
                snapshot = {k: v for k, v in c.items() if k != "branch"}
                snapshot["branch"] = (
                    re.search(r"iss-\d+", c.get("branch") or "") or [""]
                )[0]
                db.execute(
                    "insert or replace into cursor values(?,?,?)",
                    (ident, pos - len(line), json.dumps(snapshot)),
                )
                db.commit()
            if (
                vendor == "codex"
                and not any(
                    x in line[:200]
                    for x in [b"session_meta", b"turn_context", b"token_count"]
                )
                and b"SKILL.md" not in line
            ):
                continue
            try:
                d = json.loads(line)
                p = d.get("payload") or {}
                typ = d.get("type")
                if typ == "session_meta" and p.get("cwd"):
                    c = dict(
                        fork=bool(p.get("forked_from_id") or p.get("forked_from")),
                        sid=p["id"],
                        project=project(p["cwd"]),
                        branch=(p.get("git") or {}).get("branch", ""),
                    )
                    attribution.classify(d, c, members)
                    continue
                if typ == "turn_context":
                    c["model"] = p.get("model")
                    continue
                if b"SKILL.md" in line:
                    commands = [
                        p.get("arguments", "")
                        if p.get("type") == "function_call"
                        else p.get("input", "")
                        if p.get("type") == "custom_tool_call"
                        else ""
                    ]
                    commands.extend(
                        str(x.get("input", {}))
                        for x in d.get("message", {}).get("content", [])
                        if isinstance(x, dict) and x.get("type") == "tool_use"
                    )
                    for command in commands:
                        if not re.search(r"\b(cat|head|sed|read_file|Read)\b", command):
                            continue
                        match = re.search(
                            r"/(coordinate|specify|implement|final-quality-gate|code-review|spec-review)/SKILL.md",
                            command,
                        )
                        if match:
                            c["role"] = match[1]
                if vendor == "codex":
                    if p.get("type") != "token_count" or not p.get("info"):
                        continue
                    info = p["info"]
                    total = info["total_token_usage"]["total_tokens"]
                    if total <= c.get("total", 0):
                        continue
                    first = "total" not in c
                    c["total"] = total
                    if first and c.get("fork"):
                        continue
                    u = info["last_token_usage"]
                    read = u.get("cached_input_tokens", 0)
                    counts = (
                        u["input_tokens"] - read,
                        read,
                        u.get("cache_write_input_tokens", 0),
                        0,
                        u["output_tokens"],
                    )
                    key = c["sid"] + ":" + str(total)
                elif vendor == "claude":
                    if typ != "assistant":
                        continue
                    attribution.classify(d, c, members)
                    msg = d["message"]
                    u = msg["usage"]
                    if "project" not in c:
                        c["project"] = project(d.get("cwd", ""))
                    c.update(
                        model=msg["model"], sid=path.stem, branch=d.get("gitBranch", "")
                    )
                    long = (u.get("cache_creation") or {}).get(
                        "ephemeral_1h_input_tokens", 0
                    )
                    counts = (
                        u["input_tokens"],
                        u.get("cache_read_input_tokens", 0),
                        u.get("cache_creation_input_tokens", 0) - long,
                        long,
                        u["output_tokens"],
                    )
                    key = msg["id"]
                    if c.get("model") == "<synthetic>":
                        continue
                else:
                    if typ != "PLANNER_RESPONSE" or "input_tokens" not in d:
                        continue
                    c.update(model=d.get("model"), sid=path.parents[2].name)
                    counts = (
                        d["input_tokens"],
                        d.get("cache_read_tokens", 0),
                        0,
                        0,
                        d["output_tokens"],
                    )
                    key = c["sid"] + ":" + str(d["step_index"])
                t = stamp(d.get("timestamp") or d["created_at"])
                issue = re.search(r"iss-\d+", c.get("branch") or "")
                if min(counts) < 0:
                    continue
                db.execute(
                    "insert or ignore into events values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        vendor + ":" + key,
                        t,
                        contract,
                        c["sid"],
                        c.get("project", "unknown"),
                        c.get("role") or c.get("fallback", "unknown"),
                        issue[0] if issue else "-",
                        c.get("model"),
                        sum(counts),
                        counts[1],
                        price(c.get("model"), *counts),
                        counts[0],
                        *counts[2:],
                    ),
                )
            except (KeyError, ValueError, TypeError, AttributeError):
                continue
        c["classified"] = True
        c["branch"] = (re.search(r"iss-\d+", c.get("branch") or "") or [""])[0]
        db.execute(
            "insert or replace into cursor values(?,?,?)", (ident, pos, json.dumps(c))
        )


def recent(folder, cutoff):
    # DirEntry avoids constructing Paths for old files and does not follow links.
    with os.scandir(folder) as entries:
        for entry in entries:
            try:
                if entry.is_dir(follow_symlinks=False):
                    yield from recent(entry.path, cutoff)
                elif entry.name.endswith(".jsonl") and entry.is_file(
                    follow_symlinks=False
                ):
                    stat = entry.stat(follow_symlinks=False)
                    if stat.st_mtime >= cutoff:
                        yield Path(entry.path)
            except FileNotFoundError:
                continue


def collect():
    now = int(time.time())
    db = sqlite3.connect(DB, timeout=20)
    init(db)
    db.execute("pragma cache_size=-2048")
    errors = []
    fees = HOME / ".config/resource-monitor/subscriptions.json"
    plans = json.loads(fees.read_text()) if fees.exists() else {}
    contracts = {}
    labels = {}
    registry = attribution.members()
    for vendor, base, pattern in [
        ("codex", ".codex/sessions", "*/*/*/*.jsonl"),
        ("claude", ".claude/projects", "*/**/*.jsonl"),
        (
            "antigravity",
            ".gemini/antigravity-cli/brain",
            "*/.system_generated/logs/transcript_full.jsonl",
        ),
    ]:
        sources = {
            k: v for k, v in plans.items() if v.get("provider", k) == vendor
        } or {vendor: {}}
        for contract, fee in sources.items():
            contracts[contract] = vendor
            folder = Path(fee.get("root", HOME / base)).expanduser()
            labels[contract] = (
                cached_label(vendor, folder, now)
                if fee.get("account", "default") == "default"
                else None
            )
            if not folder.is_dir():
                errors.append(contract)
                continue
            files = (
                folder.glob(pattern)
                if vendor == "antigravity"
                else recent(folder, now - 2 * WEEK)
            )
            for index, path in enumerate(files):
                if index % 50 == 0:
                    db.commit()
                try:
                    if (
                        vendor != "antigravity"
                        or path.stat().st_mtime >= now - 2 * WEEK
                    ):
                        ingest(db, path, vendor, contract, registry)
                except OSError:
                    if contract not in errors:
                        errors.append(contract)
    db.commit()
    try:
        data = json.loads((ORCA / "orca-usage-readings.json").read_text())["series"]
    except (OSError, ValueError, KeyError):
        data = {}
        errors.append("quota")
    windows = {}
    rows = []
    short = {hours: [] for hours in (1, 6, 24)}
    for contract, vendor in contracts.items():
        fee = plans.get(contract, {})
        account = fee.get("account", "default")
        name = "gemini-weekly" if vendor == "antigravity" else "weekly"
        series = data.get(f"local|{vendor}|{account}|{name}", {})
        w = windows[contract] = window(
            series.get("points", []), now, vendor, window_minutes=series.get("windowMinutes"),
        )
        start = w["reset"] - WEEK if w["reset"] else now - WEEK

        plan = labels.get(contract)
        w["plan"], monthly, w["mismatch"] = resolve(
            vendor, plan, fee, prices(vendor, plan)
        )
        a, missing = db.execute(
            "select sum(a),count(*)-count(a) from events where vendor=? and t>=? and t<?",
            (contract, start - WEEK, start),
        ).fetchone()
        L = w["L"] = leverage(a, monthly)
        w["partial"] = bool(missing or contract in errors)
        for hours, found in short.items():
            found.extend(recent_usage(db, contract, now, hours, L))
        for r in hourly(db, contract, now - WEEK):
            sid, repo, role, issue, t, tokens, cache, a, missing = r
            rows.append(
                dict(
                    sid=sid,
                    project=repo,
                    role=role,
                    issue=issue,
                    t=t,
                    tokens=tokens,
                    cache=cache,
                    a=a,
                    e=a / L if a != None and L else None,
                    missing=missing,
                    vendor=vendor,
                    contract=contract,
                )
            )
    with db:
        db.execute("delete from events where t<?", (now - 90 * 86400,))
    db.close()
    return dict(
        windows=windows, rows=rows, short=short, at=now, errors=errors,
        contract_vendors=contracts,
    )
