"""Read-only observations of open turns, slots and relay envelopes."""

from collections import Counter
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


def command_order(command):
    """Use the server's depth-first team order, even across worktrees."""
    for apex in command["items"]:
        yield apex["id"], None, apex, apex.get("group")
        keys = {n["key"]: n["agentId"] for n in apex["team"] if n["kind"] == "agent"}
        for node in apex["team"]:
            if node["kind"] == "agent":
                key = node["parentKey"]
                yield (
                    node["agentId"],
                    apex["id"] if key is None else keys.get(key, ""),
                    node,
                    None,
                )
    for node in command["unlinked"]:
        if node.get("kind") != "bundle":
            yield node["id"], None, node, None


def activity_statuses(page, command):
    for data, schema in (
        (page, "orca-web.worktree-summary/v1"),
        (command, "orca-web.apexes/v1"),
    ):
        if (
            data["schema"] != schema
            or data["stale"]
            or data["connection"]["state"] != "connected"
        ):
            raise ValueError("Orca unavailable")
    registry = attribution.members()
    entries = {}
    for tree in page["worktrees"]:
        ctx = {}
        path = tree.get("path")
        attribution.classify({"cwd": path}, ctx, registry)
        repo = (
            ctx.get("project")
            or (tree.get("project") or {}).get("name")
            or (project(path) if path else "unknown")
        )
        for agent in tree["agents"]:
            entries[agent["id"]] = agent, repo

    rows, parents, lookup = {}, {}, {}
    partial = False
    for key, parent, node, group in command_order(command):
        if key not in entries or key in rows:
            partial = True
            continue
        agent, repo = entries[key]
        mark = agent.get("mark")
        if mark not in ("working", "blocked", "waiting", "done", "sleeping", "unknown"):
            mark = "unknown"
        status = (
            "monitoring"
            if mark == "working" and agent.get("workingMode") == "monitoring"
            else mark
        )
        # A coordinator can be done itself while its team is still working.
        if group == "working" and status != "monitoring":
            status = "working"
        elif group == "sleeping":
            status = "sleeping"
        if parent is not None and parent not in rows:
            parent = None
            partial = True
        parents[key] = parent
        try:
            since = int(
                datetime.fromisoformat(
                    agent.get("since") or node.get("stateStartedAt")
                ).timestamp()
            )
        except (TypeError, ValueError, OverflowError):
            since = None
        rows[key] = dict(
            project=repo,
            vendor=agent.get("agentType"),
            mark=mark,
            status=status,
            group=group,
            depth=rows[parent]["depth"] + 1 if parent else 0,
            dim=status in ("done", "sleeping"),
            name=(node.get("bot") or {}).get("name")
            or node.get("botName")
            or node.get("title"),
            model=(node.get("model") or {}).get("model"),
            since=since,
        )
        if key.startswith("chat:agent-session:"):
            lookup[key.removeprefix("chat:agent-session:")] = dict(
                status=status, project=repo
            )
    counts = Counter()
    visible = set()
    for key, row in rows.items():
        if row["dim"]:
            continue
        counts[row["status"]] += 1
        while key is not None and key not in visible:
            visible.add(key)
            key = parents[key]
    return dict(
        counts=dict(counts),
        running=counts["working"] + counts["monitoring"],
        rows=[row for key, row in rows.items() if key in visible],
        partial=partial or len(rows) != len(entries),
    ), lookup


def read_activity():
    def get(path):
        connection = HTTPConnection("127.0.0.1", 8791, timeout=3)
        try:
            connection.request("GET", path)
            response = connection.getresponse()
            if response.status != 200:
                raise ValueError("Orca unavailable")
            return json.load(response)
        finally:
            connection.close()

    return activity_statuses(get("/api/worktrees/summary"), get("/api/apexes"))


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
