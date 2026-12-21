"""Use explicit command metadata. Never infer an implementation role from an issue alone."""

from pathlib import Path
import json, os, re

ROLES = {
    "coordinate",
    "specify",
    "implement",
    "code-review",
    "spec-review",
    "final-quality-gate",
    "coding-task",
    "orchestration",
}


def members():
    from events import cached

    base = os.getenv("MONITOR_PROJECT")
    if not base:
        return {}
    try:
        return cached(Path(base) / "content/knowledge/core-members.md", parse_members)
    except (OSError, UnicodeError):
        return {}


def parse_members(raw):
    result = {}
    for line in raw.decode().splitlines():
        fields = [value.strip() for value in line.split("|")]
        if (
            len(fields) >= 6
            and re.fullmatch(r"`[a-z0-9_-]+`", fields[1])
            and re.fullmatch(r"`[a-z0-9_-]+`", fields[4])
        ):
            result[fields[1][1:-1]] = fields[4][1:-1]
    return result


def classify(record, ctx, registry):
    path = Path(record.get("cwd") or (record.get("payload") or {}).get("cwd") or "/")
    if path.parent.name == "bots" and path.parent.parent.name == ".orca":
        ctx["fallback"] = "bot"
        if path.name in registry:
            ctx["project"] = registry[path.name]
    if record.get("isSidechain"):
        ctx["fallback"] = "subagent"
    if record.get("type") == "session_meta":
        src = record.get("payload", {}).get("source")
        if isinstance(src, dict) and "subagent" in src:
            ctx["fallback"] = "subagent"
        elif src == "exec":
            ctx["fallback"] = "exec"
    if record.get("type") != "assistant":
        return
    for block in record.get("message", {}).get("content", []):
        if not isinstance(block, dict) or block.get("type") != "tool_use":
            continue
        args = block.get("input") or {}
        if not isinstance(args, dict):
            continue
        role = None
        if block.get("name") == "Skill":
            role = args.get("skill")
        if block.get("name") == "Read":
            p = Path(args.get("file_path") or "")
            if p.name == "SKILL.md":
                role = p.parent.name
        if isinstance(role, str) and role in ROLES:
            ctx["role"] = role


def backfill(db, path, vendor, ctx, registry):
    """Read bounded metadata once per existing cursor without replaying token events."""
    if vendor not in ("codex", "claude") or not ctx.get("sid"):
        return
    facts = {}
    with path.open("rb") as f:
        size = path.stat().st_size
        limit = 256 * 1024
        head = f.read(limit)
        lines = head.splitlines()
        if vendor == "claude" and size > limit:
            f.seek(max(limit, size - limit))
            lines.extend(f.read(limit).splitlines())
        for line in lines:
            if not any(
                k in line for k in (b'"session_meta"', b'"assistant"', b'"cwd"')
            ):
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if not isinstance(d, dict) or d.get("type") not in (
                "session_meta",
                "assistant",
                "user",
            ):
                continue
            # Do not carry a role across the unread middle of an old log.
            facts.pop("role", None)
            try:
                classify(d, facts, registry)
            except (AttributeError, TypeError):
                continue
            if (
                facts.get("role")
                and d.get("type") == "assistant"
                and isinstance(d.get("message", {}).get("id"), str)
            ):
                db.execute(
                    "update events set role=? where id=? and sid=? and role='unknown'",
                    (facts["role"], "claude:" + d["message"]["id"], ctx["sid"]),
                )
            if vendor == "codex":
                break
    # A session-level fallback may fill unknowns only; preserve all existing skill evidence.
    role = facts.get("fallback")
    if role or facts.get("project"):
        db.execute(
            """update events set
            role=case when role='unknown' then coalesce(?,role) else role end,
            project=case when project='unknown' then coalesce(?,project) else project end
            where sid=? and (role='unknown' or project='unknown')""",
            (role, facts.get("project"), ctx["sid"]),
        )
    for key, value in facts.items():
        if key != "role" and ctx.get(key, "unknown") == "unknown":
            ctx[key] = value
