"""Reduce todo and merged PR metadata without retaining task or PR bodies."""

import json, os, re, subprocess, time
import jobcpu
from pathlib import Path
from usage import stamp


def classify(items, now):
    counts = dict(
        total=len(items), overdue=0, soon=0, later=0, undated=0, oldest_seconds=None
    )
    for item in items:
        age = max(0, now - stamp(item["created_at"]))
        counts["oldest_seconds"] = max(counts["oldest_seconds"] or 0, age)
        due = item.get("due")
        if not due:
            counts["undated"] += 1
        else:
            delta = stamp(due) - now
            counts[
                "overdue" if delta < 0 else "soon" if delta <= 86400 else "later"
            ] += 1
    return counts


def query(*args):
    return json.loads(
        jobcpu.check_output(
            args,
            timeout=20,
            stderr=subprocess.DEVNULL,
            cwd=os.getenv("MONITOR_PROJECT", str(Path.cwd())),
        )
    )


def collect():
    now = int(time.time())
    data = query(
        "spec-dock", "todo", "list", "--all-repositories", "--status", "open", "--json"
    )["data"]["result"]
    human = classify([x["todo"] for x in data["items"]], now)
    repos = {
        x["repository"].removeprefix("github.com/")
        for x in data["repositories"]
        if not x.get("hidden")
    }
    human["partial"] = sum(x["status"] != "ok" for x in data["repositories"])
    failed = []
    prs = {}
    for repo in sorted(repos):
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
            failed.append(repo)
            continue
        try:
            for item in query(
                "gh",
                "pr",
                "list",
                "--state",
                "merged",
                "--repo",
                repo,
                "--limit",
                "8",
                "--json",
                "number,mergedAt,headRefName,closingIssuesReferences",
            ):
                number = item["number"]
                match = re.search(r"iss-(\d+)", item["headRefName"])
                issues = {
                    v["number"]
                    for v in item["closingIssuesReferences"]
                    if v.get("repository", {}).get("nameWithOwner", repo) == repo
                }
                if match:
                    issues.add(int(match[1]))
                prs[repo, number] = dict(
                    repo=repo,
                    number=number,
                    merged=stamp(item["mergedAt"]),
                    issues=sorted(issues),
                )
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
            failed.append(repo)
    return dict(
        at=now,
        human=human,
        prs=sorted(prs.values(), key=lambda x: -x["merged"])[:30],
        failed=failed,
        repositories=len(repos),
    )
