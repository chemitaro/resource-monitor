"""Read-only observations of open turns, slots and relay envelopes."""

from contextlib import closing
import jobcpu
from monitor import DB
from datetime import datetime
from http.client import HTTPConnection, HTTPException
import hashlib, json, sqlite3, subprocess, shutil, time
import events, attribution
from usage import HOME, ORCA, project


def relay_projects(handles):
    registry = attribution.members()
    db = sqlite3.connect(
        (ORCA / "agent-session-domain.db").as_uri() + "?mode=ro", uri=True, timeout=2
    )
    try:
        rows = db.execute(
            """select session_id,json_extract(record_json,'$.location.workspaceId'),
            json_extract(record_json,'$.launchDirectory') from agent_session_records where session_id in (select value from json_each(?))""",
            (json.dumps(list(handles)),),
        )
        projects = {}
        for sid, location, directory in rows:
            path = (location or "").split("::")[-1]
            if not path.startswith("/"):
                path = directory or ""
            ctx = {}
            attribution.classify({"cwd": path}, ctx, registry)
            projects[sid] = ctx.get("project") or (project(path) if path else "unknown")
        return projects
    finally:
        db.close()


def native_ids(chain):
    ids = []
    for h in json.loads(chain or "[]"):
        handle = h.get("handle") or {}
        sid = (
            handle.get("nativeId") or handle.get("sessionId") or handle.get("threadId")
        )
        if sid and sid not in ids:
            ids.append(sid)
    return ids


# Stream C replaces its windows object on each completed collection. Keep only
# one set of session aggregates, never the display titles or the response.
_cost_cache = None


def session_costs(keys, windows, now):
    global _cost_cache
    cached = _cost_cache
    if cached:
        previous, generation, start, until, result = cached
        if keys == previous and windows is generation and start <= now < until:
            return result
    until = now + 60
    prefix = "chat:agent-session:"
    sessions = {k.removeprefix(prefix) for k in keys if k and k.startswith(prefix)}
    if not sessions:
        return {}, {}
    with closing(
        sqlite3.connect(
            (ORCA / "agent-session-domain.db").as_uri() + "?mode=ro",
            uri=True,
            timeout=1,
        )
    ) as db:
        handles = {
            prefix + sid: native_ids(chain)
            for sid, chain in db.execute(
                """select session_id,json_extract(record_json,'$.providerHandleChain')
            from agent_session_records where session_id in (select value from json_each(?))""",
                (json.dumps(list(sessions)),),
            )
        }
    ids = {sid for chain in handles.values() for sid in chain}
    facts = {}
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        for (
            sid,
            contract,
            recent,
            tokens,
            normal,
            cache,
            output,
            amount,
            missing,
            issue,
            role,
            repo,
            observed,
            oldest,
        ) in db.execute(
            """select sid,vendor,t>=?,sum(tokens),sum(normal),sum(cache+short+long),sum(output),
            sum(a),count(*)-count(a),nullif(issue,'-'),nullif(role,'unknown'),nullif(project,'unknown'),max(t),min(t)
            from events where sid in (select value from json_each(?)) and t>=? and t<=?
            group by 1,2,3,issue,role,project""",
            (now - 3600, json.dumps(list(ids)), now - 90 * 86400, now),
        ):
            # Recompute as soon as the oldest event leaves either inclusive window.
            until = min(until, oldest + (3600 if recent else 90 * 86400) + 1)
            factor = windows.get(contract, {}).get("L")
            facts.setdefault(sid, []).append(
                dict(
                    observed=observed,
                    recent=recent,
                    tokens=tokens,
                    normal=normal,
                    cache=cache,
                    output=output,
                    e=amount / factor if factor and not missing else None,
                    issue=issue,
                    role=role,
                    project=repo,
                )
            )
    _cost_cache = (keys, windows, now, until, (handles, facts))
    return handles, facts


def totals(parts, recent=False):
    if not parts:
        return None
    selected = [p for p in parts if not recent or p["recent"]]
    cost = {
        k: sum(p[k] for p in selected) for k in ("tokens", "normal", "cache", "output")
    }
    cost["e"] = (
        sum(p["e"] for p in selected)
        if all(p["e"] is not None for p in selected or parts)
        else None
    )
    return cost


def timestamp(value):
    return int(datetime.fromisoformat(value).timestamp()) if value else None


def agent_card(page, windows=None, now=None):
    if page["schema"] != "orca-web.monitor/v1":
        raise ValueError("unsupported snapshot")
    at = timestamp(page["at"])
    if page["stale"] or at is None:
        return dict(stale=True, at=at, running=None, rows=[])
    items = page["items"]
    keys = set()
    for item in items:
        keys.add(item["id"])
        keys.update(item.get("memberIds", []))
        keys.update(n["id"] for n in item["team"])
    try:
        handles, facts = session_costs(
            keys, windows or {}, now if now is not None else int(time.time())
        )
    except (sqlite3.Error, ValueError, OSError):
        handles, facts = {}, {}

    def parts_for(ids):
        return [
            p
            for sid in dict.fromkeys(s for key in ids for s in handles.get(key, []))
            for p in facts.get(sid, [])
        ]

    rows = []
    running = 0
    for root in items:
        running += int(
            root["group"] in ("working", "needs_action") and root["status"] != "unknown"
        )
        for node in [root, *root["team"]]:
            parts = parts_for([node["id"]])
            row = {
                k: node.get(k)
                for k in (
                    "name",
                    "subtitle",
                    "status",
                    "vendor",
                    "model",
                    "effort",
                    "bot",
                    "working",
                    "total",
                )
            }
            row.update(
                key=hashlib.sha256(
                    (node.get("key") or node["id"]).encode()
                ).hexdigest()[:24],
                since=timestamp(node.get("since")),
                depth=node.get("depth", 0),
                dim=node.get("dim", False),
                urgent=node.get("urgent") is True,
                cost=totals(parts),
                hour=totals(parts, True),
                reason={"blocked": "許可待ち", "waiting": "入力待ち"}.get(
                    node["status"]
                ),
            )
            parts.sort(key=lambda p: p["observed"])
            for field in ("issue", "role", "project"):
                row[field] = node.get(field) or next(
                    (p[field] for p in reversed(parts) if p[field]), None
                )
            if node is root:
                group = parts_for([root["id"], *root.get("memberIds", [])])
                row.update(groupCost=totals(group), groupHour=totals(group, True))
            rows.append(row)
        rows[-1]["more"] = root["more"]
    return dict(stale=False, at=at, running=running, rows=rows)


def read_activity(windows=None):
    try:
        with closing(HTTPConnection("127.0.0.1", 8791, timeout=3)) as connection:
            connection.request("GET", "/api/monitor")
            response = connection.getresponse()
            if response.status != 200:
                raise ValueError("Orca unavailable")
            return agent_card(json.load(response), windows)
    except (
        OSError,
        HTTPException,
        KeyError,
        ValueError,
        TypeError,
        AttributeError,
        OverflowError,
    ):
        return dict(stale=True, at=None, running=None, rows=[])


def agents(now):
    db = sqlite3.connect(
        (ORCA / "agent-session-domain.db").as_uri() + "?mode=ro", uri=True, timeout=2
    )
    rows = db.execute("""select json_extract(record_json,'$.provider'),
        json_extract(record_json,'$.location.workspaceId'),json_extract(record_json,'$.lastTurn.at'),
        json_extract(record_json,'$.providerHandleChain'),max(last_activity_at)
        from agent_session_records left join journal_provider_activity using(session_id)
        where json_extract(record_json,'$.lastTurn.state')='open' group by session_id""").fetchall()
    db.close()
    live = []
    for vendor, location, started, chain, last in rows:
        if not last or not started or last < started or now - last / 1000 > 120:
            continue
        ids = native_ids(chain)
        live.append(
            dict(
                vendor=vendor,
                project=project((location or "").split("::")[-1]),
                ids=ids,
                started=started // 1000,
            )
        )
    return live, len(rows) - len(live)


def collect():
    now = int(time.time())
    result = dict(
        at=now,
        agents=None,
        busy=None,
        capacity=None,
        running=None,
        completed=None,
        docker=None,
        disk=round(shutil.disk_usage(HOME).free / 2**30, 1),
    )
    try:
        result["agents"], result["unconfirmed"] = agents(now)
    except (sqlite3.Error, ValueError, OSError):
        pass
    root = HOME / ".gemini-web-cli"
    try:
        result["capacity"] = events.cached(root / "queue-limits.json", json.loads)[
            "slots"
        ]
    except (ValueError, KeyError, OSError, TypeError):
        pass
    try:
        g = result["gemini"] = events.gemini(root, now, result["capacity"])
        if g:
            result["busy"] = g["busy"]
    except (ValueError, KeyError, OSError, TypeError, AttributeError):
        result["gemini"] = None
    try:
        path = HOME / ".orca-relay/daily4/mini.jsonl"
        rows = events.cached(path, lambda raw: list(events.envelopes(raw)))
        try:
            projects = relay_projects(
                {
                    (r.get("reply_to") or "").removeprefix("orca_session_id:")
                    for r in rows
                    if r["local"]
                }
            )
        except (OSError, sqlite3.Error, ValueError):
            projects = {}
        with closing(sqlite3.connect(DB)) as db:
            relay = result["relay"] = events.relay_stats(
                rows, projects, db, int(time.time())
            )
            result.update(running=relay["open"], completed=relay["completed"])
    except (ValueError, OSError, TypeError, AttributeError, sqlite3.Error):
        result["relay"] = None
    try:
        result["docker"] = len(
            jobcpu.check_output(
                ["docker", "ps", "-q"], stderr=subprocess.DEVNULL, timeout=6
            ).splitlines()
        )
    except (OSError, subprocess.SubprocessError):
        pass
    return result
