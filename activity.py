"""Read-only observations of open turns, slots and relay envelopes."""

from collections import Counter, defaultdict
from datetime import datetime
from http.client import HTTPConnection, HTTPException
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


def ordered_agents(entries):
    """Apply orca-web orderAgents to the complete list, including cross-tree edges."""
    first = {}
    for i, (a, _) in enumerate(entries):
        if a.get("id"):
            first.setdefault(a["id"], i)
    children = defaultdict(list)
    linked = set()
    for key, i in first.items():
        parent = first.get((entries[i][0].get("parent") or {}).get("id"))
        if parent is not None and parent != i:
            children[parent].append(i)
            linked.add(i)

    def newest(i):
        try:
            return -datetime.fromisoformat(entries[i][0]["startedAt"]).timestamp()
        except (ValueError, KeyError, TypeError):
            return float("inf")

    order = sorted(range(len(entries)), key=newest)
    for i in order:
        if i not in linked and i not in children:
            yield i, 0
    seen = set()
    for root in order:
        if root in linked or root not in children:
            continue
        stack = [(root, 0)]
        while stack:
            i, depth = stack.pop()
            seen.add(i)
            yield i, depth
            stack.extend(
                (child, depth + 1)
                for child in reversed(sorted(children.get(i, []), key=newest))
            )
    for i in order:
        if i in linked and i not in seen:
            yield i, 0


def activity_statuses(page):
    if (
        page["schema"] != "orca-web.worktree-summary/v1"
        or page["stale"]
        or page["connection"]["state"] != "connected"
    ):
        raise ValueError("Orca summary unavailable")
    registry = attribution.members()
    entries = []
    for tree in page["worktrees"]:
        ctx = {}
        path = tree.get("path")
        attribution.classify({"cwd": path}, ctx, registry)
        repo = (
            ctx.get("project")
            or (tree.get("project") or {}).get("name")
            or (project(path) if path else "unknown")
        )
        entries.extend((a, repo) for a in tree["agents"])
    rows = []
    lookup = {}
    counts = Counter()
    running = 0
    for i, depth in ordered_agents(entries):
        agent, repo = entries[i]
        mark = agent.get("mark")
        if mark not in ("working", "blocked", "waiting", "done", "sleeping", "unknown"):
            mark = "unknown"
        running += int(mark == "working")
        status = (
            "monitoring"
            if mark == "working" and agent.get("workingMode") == "monitoring"
            else mark
        )
        counts[status] += 1
        rows.append(
            dict(
                project=repo, vendor=agent.get("agentType"), status=status, depth=depth
            )
        )
        key = agent.get("id") or ""
        if key.startswith("chat:agent-session:"):
            lookup[key.removeprefix("chat:agent-session:")] = dict(
                status=status, project=repo
            )
    return dict(counts=dict(counts), running=running, rows=rows), lookup


def read_activity():
    connection = HTTPConnection("127.0.0.1", 8791, timeout=3)
    try:
        connection.request("GET", "/api/worktrees/summary")
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError("Orca summary unavailable")
        return activity_statuses(json.load(response))
    finally:
        connection.close()


def agents(now, statuses):
    db = sqlite3.connect(
        (ORCA / "agent-session-domain.db").as_uri() + "?mode=ro", uri=True, timeout=2
    )
    rows = db.execute("""select session_id,json_extract(record_json,'$.provider'),
        json_extract(record_json,'$.location.workspaceId'),json_extract(record_json,'$.lastTurn.at'),
        json_extract(record_json,'$.providerHandleChain'),max(last_activity_at)
        from agent_session_records left join journal_provider_activity using(session_id)
        where json_extract(record_json,'$.lastTurn.state')='open' group by session_id""").fetchall()
    db.close()
    live = []
    for session, vendor, location, started, chain, last in rows:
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
                status=statuses.get(session, {}).get("status"),
                vendor=vendor,
                project=statuses.get(session, {}).get("project")
                or project((location or "").split("::")[-1]),
                ids=ids,
                started=started // 1000,
            )
        )
    return live


def collect(visible=True):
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
        result["orca"], statuses = read_activity() if visible else (None, {})
    except (
        OSError,
        HTTPException,
        KeyError,
        ValueError,
        TypeError,
        AttributeError,
    ):
        result["orca"], statuses = None, {}
    try:
        result["agents"] = agents(now, statuses)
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
