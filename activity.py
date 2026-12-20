"""Read-only observations of open turns, slots and relay envelopes."""

import json, sqlite3, subprocess, shutil, time
import psutil
from usage import HOME, ORCA, project


def requests_by_state(rows):
    states = {}
    for row in rows:
        key = row.get("original")
        lines = row.get("lines", [])
        if not key or not lines:
            continue
        if row.get("local"):
            if lines[0].startswith("Orca｜依頼｜"):
                states[key] = "受付"
        elif len(lines) > 1 and key in states:
            for kind, status in [
                ("最終", "完了"),
                ("質問", "質問"),
                ("進み具合", "進行中"),
            ]:
                if lines[1].startswith("Dot｜" + kind + "｜"):
                    states[key] = status
    return states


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
        active = []
        if (root / "requests").is_dir():
            for f in (root / "requests").glob("*/meta.json"):
                d = json.loads(f.read_text())
                a = d.get("active")
                if a and psutil.pid_exists(a["pid"]):
                    active.append(
                        dict(
                            id=f.parent.name[:8],
                            kind=d.get("kind"),
                            started=a.get("started_at"),
                        )
                    )
            result.update(busy=len(active), runs=active)
    except (ValueError, KeyError, OSError, TypeError):
        pass
    try:
        with (HOME / ".orca-relay/daily4/mini.jsonl").open() as stream:
            states = requests_by_state(
                json.loads(line) for line in stream if line.endswith("\n")
            )
        result.update(
            running=sum(s != "完了" for s in states.values()),
            dot=[[k[:8], s] for k, s in list(states.items())[-30:][::-1]],
        )
    except (ValueError, OSError):
        pass
    try:
        result["docker"] = len(
            subprocess.check_output(
                ["docker", "ps", "-q"], stderr=subprocess.DEVNULL, timeout=6
            ).splitlines()
        )
    except (OSError, subprocess.SubprocessError):
        pass
    return result
