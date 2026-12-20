"""Read-only observations of open turns, slots and relay envelopes."""

import json, sqlite3, subprocess, shutil, time
import events, attribution
from usage import HOME, ORCA, project


def relay_projects():
    registry = attribution.members()
    db = sqlite3.connect(
        (ORCA / "agent-session-domain.db").as_uri() + "?mode=ro", uri=True, timeout=2
    )
    try:
        rows = db.execute("""select session_id,json_extract(record_json,'$.location.workspaceId'),
            json_extract(record_json,'$.launchDirectory') from agent_session_records""")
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
        ids = []
        for h in json.loads(chain or "[]"):
            handle = h.get("handle") or {}
            sid = (
                handle.get("nativeId")
                or handle.get("sessionId")
                or handle.get("threadId")
            )
            if sid and sid not in ids:
                ids.append(sid)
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
        result["capacity"] = json.loads((root / "queue-limits.json").read_text())[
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
        projects = relay_projects()
    except (OSError, sqlite3.Error, ValueError):
        projects = {}
    try:
        with (HOME / ".orca-relay/daily4/mini.jsonl").open() as stream:
            relay = result["relay"] = events.relay_stats(
                (json.loads(line) for line in stream if line.endswith("\n")), projects
            )
            result.update(running=relay["open"], completed=relay["completed"])
    except (ValueError, OSError, TypeError, AttributeError):
        result["relay"] = None
    try:
        result["docker"] = len(
            subprocess.check_output(
                ["docker", "ps", "-q"], stderr=subprocess.DEVNULL, timeout=6
            ).splitlines()
        )
    except (OSError, subprocess.SubprocessError):
        pass
    return result
